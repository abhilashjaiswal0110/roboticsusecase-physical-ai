# PhysicalAI Enterprise & Core Capabilities Showcase

An interactive, zero-Docker local showcase demonstrating how **PhysicalAI** brings agentic AI into physical enterprise spaces. It embeds the live 3D PhysicalAI simulator alongside an executive control console that runs **7 verified Enterprise and Core capability scenarios** over the real Foxglove WebSocket SDK (`physical-ai-sdk`).

> **Moving to real hardware & production?** Read the companion [Pilot-to-Production Blueprint](./PILOT_TO_PROD.md) for architecture, security, privacy, enterprise integration, and 90-day rollout guidance.

---

## Why PhysicalAI in the Enterprise?

Modern enterprises suffer from **screen and notification fatigue**: critical alerts drown in Slack/Teams channels, meeting rooms overrun because calendar popups are ignored, and front desks struggle with repetitive visitor triage.

PhysicalAI solves this by giving enterprise AI agents a **calm, living physical presence** built on a five-layer architecture:

1. **Robot (Hardware Abstraction)**: Camera, microphones, touch, motors, and ambient light ring—swap between Lamp, Reachy Mini, Unitree, or custom enterprise hardware without rewriting business logic.
2. **Senses (Fact-Only Reporting)**: Publishes clean facts (`room/presence`, `ears/sudden`, `voice/heard`) on named bus topics. Senses never make business decisions.
3. **Knowledge (Shared Situational State)**: Unifies live room state and memory so every subsystem agrees on what is happening right now.
4. **Three-Speed Brain**:
   - **Reflexes (instant, offline)**: Immediate physical reactions (e.g., turning or nodding on arrival) with zero cloud dependency.
   - **Quick Thinking (1–2 s)**: Fast conversational responses, triage summaries, and lightweight physical cues (`pai.think_fast`).
   - **Slow Thinking (seconds–minutes)**: Deep agentic workflows (`pai.think_slow`) connected to Claude Code, Codex, MCP tools, or enterprise platforms.
5. **Actions (Safe Embodiment)**: Expressive motion (`pai.gesture`, `pai.move`), ambient status lighting (`pai.light`), and voice (`pai.say`) constrained by hardware safety limits.

### Key Enterprise Benefits
- **Ambient awareness without disruption**: Color-coded light rings and subtle gestures communicate urgency (P1 outage, 5-minute meeting wrap-up, visitor arrival) peripherally—faster to notice than text, less jarring than alarms.
- **Simulation-first development**: Validate workflows, edge cases, and natural behavior in 3D browser rooms before buying or deploying hardware.
- **Clean event-bus integration**: Every scenario publishes structured JSON telemetry to custom topics (`enterprise/reception/event`, `enterprise/meeting/status`, `enterprise/incident/state`) that downstream SIEM, ITSM, or analytics systems can subscribe to.
- **Low-footprint local execution**: Runs directly via Python (`physical-ai-sdk`) with no Docker Desktop required.

---

## Included Showcase Use Cases

All 7 scenarios are implemented in [usecases.py](./usecases.py) and runnable live from [index.html](./index.html):

| # | Domain | Scenario | 3D Room | PhysicalAI Capabilities Exercised | Enterprise Value |
|---|---|---|---|---|---|
| 1 | **Workplace & Visitor Ops** | **Front-Desk Concierge — Verified Visitor Check-In** | `office-reception` | `room/presence`, `light (warm L4)`, `gesture (greeting)`, `voice/say`, `enterprise/reception/event` | Automates routine lobby welcomes and wayfinding while logging structured check-in events. |
| 2 | **Physical Security** | **Front-Desk Concierge — Unbadged Visitor Escalation** | `office-reception` | `light (orange L4)`, custom `pai.move` (`security-glance`), `voice/say`, `enterprise/reception/event` | De-escalates unbadged arrivals politely while immediately alerting security/hosts on the bus. |
| 3 | **Smart Conference Rooms** | **Meeting Facilitator — 5-Minute Ambient Wrap-Up Cue** | `meeting-room` | `light (cyan → orange)`, custom `pai.move` (`meeting-cue`), `voice/say`, `enterprise/meeting/status` | Replaces disruptive calendar buzzers with subtle ambient light and physical cues to prevent overruns. |
| 4 | **Smart Conference Rooms** | **Meeting Facilitator — Overtime & Next-Team Handover** | `meeting-room` | `light (purple L3)`, `gesture (nod)`, `voice/say`, `enterprise/meeting/status` | Smoothly transitions back-to-back bookings and confirms AV/room readiness for the incoming team. |
| 5 | **IT Ops / SOC / DevOps** | **Incident Beacon — P1 Outage Alert & Quick-Brain Triage** | `home-office-night` | `light (red L5)`, `think_fast`, `gesture (headshake)`, `voice/say`, `enterprise/incident/state` | Cuts through alert fatigue in war rooms/NOCs with an unmistakable physical P1 beacon and spoken triage. |
| 6 | **IT Ops / SOC / DevOps** | **Incident Beacon — P1 Resolved All-Clear** | `home-office-night` | `light (green L3)`, `gesture (nod)`, `voice/say`, `enterprise/incident/state` | Signals SLA restoration visually across the engineering floor and records closure telemetry. |
| 7 | **Core 5-Layer Architecture** | **5-Layer Showcase — Senses, Reflex, Quick & Slow Brains** | `home-office-night` | `room/presence` edge transition, reflex (`nod` + `warm`), `think_fast`, `think_slow`, `voice/say` | Demonstrates the complete PhysicalAI stack end-to-end in a single verifiable workflow. |

---

## What Else Can Be Built for the Enterprise?

The same SDK, bus protocol, and simulator pattern extend naturally to additional high-impact enterprise domains:

- **Executive Briefing Centers & Showrooms**: Interactive brand ambassadors that recognize VIP arrivals, trigger demo lighting/AV scenes, and answer product questions via enterprise RAG.
- **Manufacturing, Labs & Cleanrooms**: Hands-free voice/gesture station assistants that read SOP steps aloud, signal quality-gate pass/fail via light rings, and log deviations when operators wear gloves.
- **Healthcare & Clinical Rounding**: Quiet bedside or nursing-station companions that convey non-alarm status cues, assist with hands-free checklist logging, and reduce alarm fatigue.
- **Hybrid Workplace & Accessibility**: Desk-level presence and focus companions (`focus-buddy`) synchronized with Microsoft Teams/Calendar status (`In a Call`, `Do Not Disturb`, `Available`).
- **IT Service Desk & Walk-Up Tech Bars**: Queue triage kiosks that greet employees, capture ticket context via voice, dispatch ServiceNow/Jira tasks via `think_slow` + MCP, and guide users to available technicians.
- **Multi-Robot & Heterogeneous Fleets**: Pair desk-scale expressive robots (Lamp, Reachy Mini) with mobile platforms (Unitree Go2-W) over shared enterprise topics for coordinated facility operations.

---

## Run Locally (No Docker Required)

1. **Ensure the Python SDK virtual environment is ready** (from repo root):
   ```powershell
   & '.\sdk\python\.venv\Scripts\python.exe' -m pai robot start lamp
   ```
2. **Start the Enterprise Showcase dashboard server**:
   ```powershell
   & '.\sdk\python\.venv\Scripts\python.exe' .\enterprise-showcase\server.py
   ```
3. **Open in your browser**:
   - Interactive dashboard: `http://127.0.0.1:8780/`
   - Auto-run full 7-scenario verification suite: `http://127.0.0.1:8780/?autorun=verify`

### Files in This Folder
- [`usecases.py`](./usecases.py) — 7 runnable enterprise & core scenarios + room switching and custom action API.
- [`server.py`](./server.py) — Local HTTP API and dashboard host (`127.0.0.1:8780`).
- [`index.html`](./index.html) — Split-screen UI embedding the live 3D PhysicalAI simulator and enterprise control console.
- [`PILOT_TO_PROD.md`](./PILOT_TO_PROD.md) — Stage-gate blueprint for taking custom PhysicalAI use cases from simulation to pilot and production.
