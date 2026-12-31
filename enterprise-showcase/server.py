"""Local web server for the PhysicalAI Enterprise Showcase Dashboard.

Binds strictly to 127.0.0.1:8780 (no Docker required) and bridges browser UI
actions to the running PhysicalAI virtual lamp via `usecases.py`.
"""

from __future__ import annotations

import json
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import usecases

HOST = "127.0.0.1"
PORT = 8780
HERE = Path(__file__).resolve().parent


class ShowcaseHandler(BaseHTTPRequestHandler):
    server_version = "PhysicalAI-Enterprise-Showcase/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write(f"[showcase] {self.address_string()} - {fmt % args}\n")

    def _send_json(self, payload: dict[str, Any], status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        data = json.loads(raw.decode("utf-8"))
        return data if isinstance(data, dict) else {}

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            html = (HERE / "index.html").read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        try:
            if path == "/api/status":
                self._send_json(usecases.get_live_status())
                return
            if path == "/api/usecases":
                info = usecases.get_robot_info()
                self._send_json({
                    "ok": True,
                    "robot": info,
                    "environments": list(usecases.ENVIRONMENTS.values()),
                    "usecases": usecases.USE_CASES,
                })
                return
            self._send_json({"ok": False, "error": f"Not found: {path}"}, HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def _check_post_origin_and_type(self) -> bool:
        port = self.server.server_address[1]
        allowed_origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
        origin = self.headers.get("Origin")
        if origin is not None and origin not in allowed_origins:
            self._send_json({"ok": False, "error": "Forbidden origin"}, HTTPStatus.FORBIDDEN)
            return False
        content_type = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            self._send_json(
                {"ok": False, "error": "Content-Type must be application/json"},
                HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
            )
            return False
        return True

    def do_POST(self) -> None:
        if not self._check_post_origin_and_type():
            return
        path = self.path.split("?", 1)[0]
        try:
            body = self._read_json()
            if path == "/api/env":
                env_id = str(body.get("environment", "")).strip()
                self._send_json(usecases.switch_environment(env_id))
                return
            if path == "/api/run":
                case_id = str(body.get("case_id", "")).strip()
                if body.get("switch_env", True):
                    meta = next((u for u in usecases.USE_CASES if u["id"] == case_id), None)
                    if meta:
                        usecases.switch_environment(meta["environment"])
                self._send_json(usecases.run_use_case(case_id))
                return
            if path == "/api/custom":
                self._send_json(
                    usecases.run_custom_action(
                        say=body.get("say") or None,
                        gesture=body.get("gesture") or None,
                        colour=body.get("colour") or None,
                        level=int(body.get("level", 3)),
                        prompt=body.get("prompt") or None,
                    )
                )
                return
            if path == "/api/verify-all":
                results = []
                for case in usecases.USE_CASES:
                    results.append(usecases.run_use_case(case["id"]))
                self._send_json({
                    "ok": all(r["ok"] for r in results),
                    "passed": sum(1 for r in results if r["ok"]),
                    "total": len(results),
                    "results": results,
                })
                return
            self._send_json({"ok": False, "error": f"Not found: {path}"}, HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self._send_json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    server = ThreadingHTTPServer((HOST, port), ShowcaseHandler)
    print(f"PhysicalAI Enterprise Showcase listening on http://{HOST}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
