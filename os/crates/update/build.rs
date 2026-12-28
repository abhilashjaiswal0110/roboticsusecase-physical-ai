//! Every string literal of lamp-update's own source (tests, and the
//! refusal names' table of texts others wrote, left out), with
//! the line it starts on, cut at its `{…}` holes: what `site::of` matches a
//! refusal's text against, to say the line that wrote it (`at=` in
//! `update/status`) and nothing of the text itself.
use std::{env, fs, path::Path};

/// One literal: its file, as `file!()` names it, its line, the fixed parts
/// between its holes, and whether it begins or ends with a hole.
struct Literal {
    file: String,
    line: u32,
    parts: Vec<String>,
    opens: bool,
    closes: bool,
}

fn walk(folder: &Path, found: &mut Vec<std::path::PathBuf>) {
    let Ok(entries) = fs::read_dir(folder) else {
        return;
    };
    for entry in entries.flatten() {
        let path = entry.path();
        let name = entry.file_name().to_string_lossy().into_owned();
        if path.is_dir() {
            if name != "tests" {
                walk(&path, found);
            }
        } else if name.ends_with(".rs")
            && name != "tests.rs"
            && !name.ends_with("_tests.rs")
            // It names texts others wrote; it writes none of them.
            && name != "refusal.rs"
            && name != "site.rs"
        {
            found.push(path);
        }
    }
}

/// The source before its first `#[cfg(test)]` module.
fn before_tests(source: &str) -> &str {
    let mut at = 0;
    let mut lines = source.split_inclusive('\n').peekable();
    while let Some(line) = lines.next() {
        if line.trim() == "#[cfg(test)]"
            && lines
                .peek()
                .is_some_and(|next| next.trim_start().starts_with("mod "))
        {
            return &source[..at];
        }
        at += line.len();
    }
    source
}

/// The string literals of `source`, decoded, with their first lines.
fn literals(source: &str) -> Vec<(u32, String)> {
    let bytes: Vec<char> = source.chars().collect();
    let mut found = Vec::new();
    let mut line = 1u32;
    let mut i = 0;
    let ident = |c: char| c.is_alphanumeric() || c == '_';
    while i < bytes.len() {
        let c = bytes[i];
        let before = if i == 0 { ' ' } else { bytes[i - 1] };
        if c == '\n' {
            line += 1;
            i += 1;
        } else if c == '/' && bytes.get(i + 1) == Some(&'/') {
            while i < bytes.len() && bytes[i] != '\n' {
                i += 1;
            }
        } else if c == '/' && bytes.get(i + 1) == Some(&'*') {
            i += 2;
            while i + 1 < bytes.len() && !(bytes[i] == '*' && bytes[i + 1] == '/') {
                if bytes[i] == '\n' {
                    line += 1;
                }
                i += 1;
            }
            i += 2;
        } else if c == '\'' {
            // A char ('"', '\'', '\\', '\u{..}') or a lifetime.
            if bytes.get(i + 1) == Some(&'\\') {
                let mut j = i + 2;
                while j < bytes.len() && j < i + 12 && bytes[j] != '\'' {
                    j += 1;
                }
                i = j + 1;
            } else if bytes.get(i + 2) == Some(&'\'') {
                i += 3;
            } else {
                i += 1;
            }
        } else if c == 'r' && !ident(before) && matches!(bytes.get(i + 1), Some('"' | '#')) {
            let mut j = i + 1;
            let mut hashes = 0;
            while bytes.get(j) == Some(&'#') {
                hashes += 1;
                j += 1;
            }
            if bytes.get(j) != Some(&'"') {
                i += 1;
                continue;
            }
            let start = line;
            j += 1;
            let mut text = String::new();
            while j < bytes.len() {
                if bytes[j] == '"' && (1..=hashes).all(|k| bytes.get(j + k) == Some(&'#')) {
                    break;
                }
                if bytes[j] == '\n' {
                    line += 1;
                }
                text.push(bytes[j]);
                j += 1;
            }
            found.push((start, text));
            i = j + 1 + hashes;
        } else if c == '"' {
            let start = line;
            let mut j = i + 1;
            let mut text = String::new();
            while j < bytes.len() && bytes[j] != '"' {
                if bytes[j] == '\\' {
                    j += 1;
                    match bytes.get(j) {
                        Some('n') => text.push('\n'),
                        Some('t') => text.push('\t'),
                        Some('r') => text.push('\r'),
                        Some('0') => text.push('\0'),
                        Some('\n') => {
                            line += 1;
                            while bytes.get(j + 1).is_some_and(|c| c.is_whitespace()) {
                                j += 1;
                                if bytes[j] == '\n' {
                                    line += 1;
                                }
                            }
                        }
                        Some('x') => {
                            let hex: String =
                                bytes[j + 1..(j + 3).min(bytes.len())].iter().collect();
                            if let Ok(code) = u8::from_str_radix(&hex, 16) {
                                text.push(char::from(code));
                            }
                            j += 2;
                        }
                        Some('u') => {
                            let mut k = j + 2;
                            let mut hex = String::new();
                            while k < bytes.len() && bytes[k] != '}' {
                                hex.push(bytes[k]);
                                k += 1;
                            }
                            if let Some(code) =
                                u32::from_str_radix(&hex, 16).ok().and_then(char::from_u32)
                            {
                                text.push(code);
                            }
                            j = k;
                        }
                        Some(other) => text.push(*other),
                        None => {}
                    }
                } else {
                    if bytes[j] == '\n' {
                        line += 1;
                    }
                    text.push(bytes[j]);
                }
                j += 1;
            }
            found.push((start, text));
            i = j + 1;
        } else {
            i += 1;
        }
    }
    found
}

/// `text` cut at its `{…}` holes, `{{` and `}}` as braces.
fn cut(text: &str) -> (Vec<String>, bool, bool) {
    let chars: Vec<char> = text.chars().collect();
    let mut parts = vec![String::new()];
    let mut opens = false;
    let mut closes = false;
    let mut i = 0;
    while i < chars.len() {
        match (chars[i], chars.get(i + 1)) {
            ('{', Some('{')) | ('}', Some('}')) => {
                parts.last_mut().unwrap().push(chars[i]);
                i += 2;
            }
            ('{', _) => {
                if i == 0 {
                    opens = true;
                }
                while i < chars.len() && chars[i] != '}' {
                    i += 1;
                }
                i += 1;
                if i >= chars.len() {
                    closes = true;
                }
                parts.push(String::new());
            }
            (c, _) => {
                parts.last_mut().unwrap().push(c);
                i += 1;
            }
        }
    }
    parts.retain(|part| !part.is_empty());
    (parts, opens, closes)
}

fn main() {
    let manifest = env::var("CARGO_MANIFEST_DIR").expect("CARGO_MANIFEST_DIR");
    let src = Path::new(&manifest).join("src");
    println!("cargo::rerun-if-changed={}", src.display());
    let mut files = Vec::new();
    walk(&src, &mut files);
    files.sort();
    let mut all = Vec::new();
    for path in files {
        let Ok(source) = fs::read_to_string(&path) else {
            continue;
        };
        let relative = path
            .strip_prefix(&manifest)
            .expect("under the crate")
            .to_string_lossy()
            .replace('\\', "/");
        for (line, text) in literals(before_tests(&source)) {
            let (parts, opens, closes) = cut(&text);
            let fixed: usize = parts.iter().map(String::len).sum();
            // Words, as a refusal is, and long enough to tell one line from
            // another: not a name, a path or a key, which a refusal may
            // carry as its value.
            if fixed >= 12 && parts.iter().any(|part| part.trim().contains(' ')) {
                all.push(Literal {
                    file: format!("crates/update/{relative}"),
                    line,
                    parts,
                    opens,
                    closes,
                });
            }
        }
    }
    let mut said = String::from(
        "/// lamp-update's own string literals (`build.rs`): file, line, fixed\n\
         /// parts, opens with a hole, closes with one.\n\
         pub(crate) static LITERALS: &[(&str, u32, &[&str], bool, bool)] = &[\n",
    );
    for literal in &all {
        said.push_str(&format!(
            "    ({:?}, {}, &{:?}, {}, {}),\n",
            literal.file, literal.line, literal.parts, literal.opens, literal.closes
        ));
    }
    said.push_str("];\n");
    let out = env::var("OUT_DIR").expect("OUT_DIR");
    fs::write(Path::new(&out).join("literals.rs"), said).expect("literals.rs written");
}
