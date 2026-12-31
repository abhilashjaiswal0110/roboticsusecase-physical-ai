"""Enterprise & Core Capability Showcase Use Cases for PhysicalAI.

Each scenario drives the live PhysicalAI robot (virtual or physical) over its
Foxglove WebSocket bridge using the official `pai` SDK:
  1. Enterprise Front-Desk Concierge (office-reception)
  2. Smart Meeting Room Facilitator (meeting-room)
  3. SOC / DevOps Incident Beacon (home-office-night)
  4. Core 5-Layer PhysicalAI Showcase (senses, knowledge, reflexes, brains, actions)
"""

from __future__ import annotations

import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pai

ROBOT_LOCK = threading.Lock()
PRACTICE_DIR = Path.home() / "physical-ai-local"
_ACTIVE_ENV: str | None = "office-reception"

# Gentle custom motion frames: [head_pitch, head_roll, base_yaw, shoulder, elbow]
# First and last frames must be all zeros per PhysicalAI body contract.
GENTLE_GLANCE = [
    [0, 0, 0, 0, 0],
    [4, 3, -12, 2, 2],
    [5, -3, 12, 3, 3],
    [0, 0, 0, 0, 0],
]

ATTENTIVE_LEAN = [
    [0, 0, 0, 0, 0],
    [3, 0, 0, 6, 6],
    [5, 2, 0, 8, 8],
    [0, 0, 0, 0, 0],
]

ENVIRONMENTS: dict[str, dict[str, str]] = {
    "office-reception": {
        "id": "office-reception",
        "label": "Office Reception",
        "subtitle": "Front-desk concierge, visitor check-in & badge security",
    },
    "meeting-room": {
        "id": "meeting-room",
        "label": "Meeting Room",
        "subtitle": "Non-intrusive timekeeping, wrap-up cues & room handover",
    },
    "home-office-night": {
        "id": "home-office-night",
        "label": "NOC / Engineering Desk",
        "subtitle": "Incident beacon, triage briefing & executive focus companion",
    },
}

USE_CASES: list[dict[str, Any]] = [
    {
        "id": "reception_welcome",
        "category": "Enterprise · Workplace & Visitor Ops",
        "title": "Front-Desk Concierge — Verified Visitor Check-In",
        "environment": "office-reception",
        "summary": (
            "Detects visitor presence, illuminates a warm welcome ring, greets with a "
            "natural head nod, speaks check-in instructions, and publishes structured "
            "telemetry to `enterprise/reception/event`."
        ),
        "capabilities": ["room/presence", "light (warm)", "gesture (greeting)", "voice/say", "topic pub"],
    },
    {
        "id": "reception_security",
        "category": "Enterprise · Physical Security",
        "title": "Front-Desk Concierge — Unbadged Visitor Escalation",
        "environment": "office-reception",
        "summary": (
            "Switches ring to amber (`orange`), performs a calm attentive glance, "
            "politely asks for host verification without sounding alarmist, and "
            "publishes a security escalation event on the bus."
        ),
        "capabilities": ["light (orange)", "custom move", "voice/say", "enterprise/security"],
    },
    {
        "id": "meeting_warning",
        "category": "Enterprise · Smart Conference Rooms",
        "title": "Meeting Facilitator — 5-Minute Ambient Wrap-Up Cue",
        "environment": "meeting-room",
        "summary": (
            "Replaces disruptive calendar buzzers with a living physical cue: shifts "
            "ambient ring from `cyan` to soft `orange`, leans attentively, and gives a "
            "quiet wrap-up reminder."
        ),
        "capabilities": ["light (cyan->orange)", "custom move", "voice/say", "enterprise/meeting"],
    },
    {
        "id": "meeting_handover",
        "category": "Enterprise · Smart Conference Rooms",
        "title": "Meeting Facilitator — Overtime & Next-Team Handover",
        "environment": "meeting-room",
        "summary": (
            "Signals room handover with a calm `purple` ring, polite `nod`, spoken "
            "transition notice for the incoming team, and updates `enterprise/meeting/status`."
        ),
        "capabilities": ["light (purple)", "gesture (nod)", "voice/say", "enterprise/meeting"],
    },
    {
        "id": "soc_p1_alert",
        "category": "Enterprise · IT Ops / SOC / DevOps",
        "title": "Incident Beacon — P1 Outage Alert & Quick-Brain Triage",
        "environment": "home-office-night",
        "summary": (
            "Illuminates a high-visibility `red` ring, queries the robot's Quick Brain "
            "(`think_fast`) for a triage summary, speaks the P1 alert aloud, and emits "
            "structured incident state to `enterprise/incident/state`."
        ),
        "capabilities": ["light (red, L5)", "think_fast", "voice/say", "enterprise/incident"],
    },
    {
        "id": "soc_resolved",
        "category": "Enterprise · IT Ops / SOC / DevOps",
        "title": "Incident Beacon — P1 Resolved All-Clear",
        "environment": "home-office-night",
        "summary": (
            "Transitions the desk beacon to calm `green`, performs a reassuring `nod`, "
            "announces service restoration, and records resolution on the robot bus."
        ),
        "capabilities": ["light (green)", "gesture (nod)", "voice/say", "enterprise/incident"],
    },
    {
        "id": "core_reflex_and_brains",
        "category": "Core PhysicalAI · 5-Layer Architecture",
        "title": "5-Layer Showcase — Senses, Reflex, Quick & Slow Brains",
        "environment": "home-office-night",
        "summary": (
            "Demonstrates the full PhysicalAI stack end-to-end: simulates departure & "
            "arrival on `room/presence`, triggers an arrival reflex (`nod` + `warm` glow), "
            "and invokes both Quick Brain (`think_fast`) and Slow Agent (`think_slow`)."
        ),
        "capabilities": ["room/presence pub/sub", "reflex", "think_fast", "think_slow", "actions"],
    },
]


def get_robot_info() -> dict[str, Any]:
    """Return active virtual robot name, model, and WebSocket/viewer address."""
    robots = pai.robot.ls()
    current = next((r for r in robots if r.get("current")), None) or (robots[0] if robots else None)
    if not current:
        raise RuntimeError("No robot registered. Run `pai robot new lamp my-lamp` first.")
    if not current.get("address"):
        r = subprocess.run(
            [sys.executable, "-m", "pai", "robot", "start", current["name"], "--json"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if r.returncode != 0:
            raise RuntimeError(f"Failed to start robot: {r.stderr or r.stdout}")
        robots = pai.robot.ls()
        current = next((x for x in robots if x["name"] == current["name"]), current)
    return current


def switch_environment(env_id: str) -> dict[str, Any]:
    """Ensure the selected environment is loaded in the simulator viewer."""
    global _ACTIVE_ENV
    if env_id not in ENVIRONMENTS:
        raise ValueError(f"Unknown environment: {env_id}")
    PRACTICE_DIR.mkdir(exist_ok=True)
    info = get_robot_info()
    viewer_url = f"http://{info['address']}/?environment={env_id}&kind={info['model']}"
    t0 = time.monotonic()

    if _ACTIVE_ENV == env_id and (PRACTICE_DIR / env_id).is_dir():
        return {
            "ok": True,
            "environment": env_id,
            "viewer_url": viewer_url,
            "elapsed_ms": round((time.monotonic() - t0) * 1000),
            "cached": True,
        }

    with ROBOT_LOCK:
        r = subprocess.run(
            [sys.executable, "-m", "pai", "env", "open", env_id, "--no-open"],
            cwd=PRACTICE_DIR,
            capture_output=True,
            text=True,
            timeout=30,
        )
    if r.returncode == 0:
        _ACTIVE_ENV = env_id
        return {
            "ok": True,
            "environment": env_id,
            "viewer_url": viewer_url,
            "elapsed_ms": round((time.monotonic() - t0) * 1000),
        }

    err = (r.stderr or r.stdout or "").strip()
    if "WinError 5" in err or "Access is denied" in err:
        # Windows locks environment-viewer while a browser tab is open; reuse active viewer URL.
        _ACTIVE_ENV = env_id
        return {
            "ok": True,
            "environment": env_id,
            "viewer_url": viewer_url,
            "elapsed_ms": round((time.monotonic() - t0) * 1000),
            "note": "Reused active viewer (Windows file lock while browser tab open)",
        }
    raise RuntimeError(f"Failed to open environment {env_id}: {err}")


def get_live_status() -> dict[str, Any]:
    """Read live robot connection, presence, light, and enterprise bus topics."""
    info = get_robot_info()
    with ROBOT_LOCK:
        with pai.connect(info["name"], timeout=5.0):
            topics = pai.topics()
            services = pai.services()
            advertised = {t["topic"] for t in topics if isinstance(t, dict) and "topic" in t}

            def safe_latest(topic_name: str) -> Any:
                if topic_name not in advertised:
                    return None
                try:
                    return pai.latest(topic_name, timeout=0.5)
                except pai.LampError:
                    return None

            presence = safe_latest("room/presence")
            light_state = safe_latest("light/drawn") or safe_latest("light/state")
            enterprise_topics = {}
            for topic_name in (
                "enterprise/reception/event",
                "enterprise/meeting/status",
                "enterprise/incident/state",
                "enterprise/showcase/last",
            ):
                val = safe_latest(topic_name)
                if val is not None:
                    enterprise_topics[topic_name] = val
    return {
        "ok": True,
        "robot": info,
        "topic_count": len(topics),
        "service_count": len(services),
        "presence": presence,
        "light": light_state,
        "enterprise_topics": enterprise_topics,
    }


def run_use_case(case_id: str) -> dict[str, Any]:
    """Execute one enterprise or core showcase scenario on the live robot."""
    meta = next((u for u in USE_CASES if u["id"] == case_id), None)
    if meta is None:
        raise ValueError(f"Unknown use case: {case_id}")

    info = get_robot_info()
    steps: list[dict[str, Any]] = []
    t0 = time.monotonic()

    def record(step: str, detail: Any) -> None:
        steps.append({
            "t_ms": round((time.monotonic() - t0) * 1000),
            "step": step,
            "detail": detail,
        })

    with ROBOT_LOCK:
        with pai.connect(info["name"], timeout=8.0):
            if case_id == "reception_welcome":
                pai.publish("room/presence", {"someone": True, "nobody_s": 0, "by": "face"}, latest=True)
                record("sense", "Visitor detected at reception desk (room/presence: someone=True)")

                pai.light("warm", 4, seconds=8, wait=False)
                record("light", "Ring illuminated warm (level 4, 8s)")

                spoken = pai.say("Welcome to Atos Enterprise HQ. Your visitor badge is active—please take the elevators on your right to Floor 4.")
                record("say", spoken)

                gest = pai.gesture("greeting", timeout=15)
                record("gesture", gest)

                event = {
                    "type": "visitor_checked_in",
                    "badge_verified": True,
                    "destination": "Floor 4 — Executive Briefing Center",
                    "timestamp": time.strftime("%H:%M:%S"),
                }
                pai.publish("enterprise/reception/event", event, latest=True)
                pai.flush()
                record("bus_publish", {"topic": "enterprise/reception/event", "payload": event})

            elif case_id == "reception_security":
                pai.light("orange", 4, seconds=8, wait=False)
                record("light", "Ring switched to amber caution (orange, level 4, 8s)")

                mv = pai.move(GENTLE_GLANCE, step_ms=550, name="security-glance")
                record("move", mv)

                spoken = pai.say("Hello—I don't see an active visitor badge yet. May I have your host's name so I can notify security?")
                record("say", spoken)

                event = {
                    "type": "unbadged_visitor_escalation",
                    "badge_verified": False,
                    "action": "host_verification_requested",
                    "timestamp": time.strftime("%H:%M:%S"),
                }
                pai.publish("enterprise/reception/event", event, latest=True)
                pai.flush()
                record("bus_publish", {"topic": "enterprise/reception/event", "payload": event})

            elif case_id == "meeting_warning":
                pai.light("cyan", 2, seconds=2, wait=False)
                record("light", "Active meeting ambient glow (cyan, level 2)")
                time.sleep(0.4)
                pai.light("orange", 3, seconds=8, wait=False)
                record("light", "5-minute wrap-up cue (orange, level 3, 8s)")

                mv = pai.move(ATTENTIVE_LEAN, step_ms=550, name="meeting-cue")
                record("move", mv)

                spoken = pai.say("Quick heads up—five minutes remaining in this room booking.")
                record("say", spoken)

                status = {
                    "room": "Boardroom B",
                    "phase": "five_minute_warning",
                    "next_booking": "Architecture Review at :00",
                    "timestamp": time.strftime("%H:%M:%S"),
                }
                pai.publish("enterprise/meeting/status", status, latest=True)
                pai.flush()
                record("bus_publish", {"topic": "enterprise/meeting/status", "payload": status})

            elif case_id == "meeting_handover":
                pai.light("purple", 3, seconds=8, wait=False)
                record("light", "Handover glow (purple, level 3, 8s)")

                spoken = pai.say("This session has wrapped. Welcome to the next team—the display and room audio are ready.")
                record("say", spoken)

                gest = pai.gesture("nod", timeout=15)
                record("gesture", gest)

                status = {
                    "room": "Boardroom B",
                    "phase": "handover_complete",
                    "timestamp": time.strftime("%H:%M:%S"),
                }
                pai.publish("enterprise/meeting/status", status, latest=True)
                pai.flush()
                record("bus_publish", {"topic": "enterprise/meeting/status", "payload": status})

            elif case_id == "soc_p1_alert":
                pai.light("red", 5, seconds=10, wait=False)
                record("light", "P1 Critical beacon (red, level 5, 10s)")

                triage = pai.think_fast("P1 alert: eu-west payment-api p99 latency > 4s. Give a 1-line triage summary.")
                record("think_fast", triage)

                spoken = pai.say("Priority one alert: payment API latency spike in EU West. On-call engineer paged and runbook opened.")
                record("say", spoken)

                gest = pai.gesture("headshake", timeout=15)
                record("gesture", gest)

                incident = {
                    "severity": "P1",
                    "service": "payment-api-eu-west",
                    "status": "investigating",
                    "quick_brain_note": triage,
                    "timestamp": time.strftime("%H:%M:%S"),
                }
                pai.publish("enterprise/incident/state", incident, latest=True)
                pai.flush()
                record("bus_publish", {"topic": "enterprise/incident/state", "payload": incident})

            elif case_id == "soc_resolved":
                pai.light("green", 3, seconds=8, wait=False)
                record("light", "All-clear beacon (green, level 3, 8s)")

                spoken = pai.say("Incident resolved. Payment API latency is back within SLA.")
                record("say", spoken)

                gest = pai.gesture("nod", timeout=15)
                record("gesture", gest)

                incident = {
                    "severity": "P1",
                    "service": "payment-api-eu-west",
                    "status": "resolved",
                    "timestamp": time.strftime("%H:%M:%S"),
                }
                pai.publish("enterprise/incident/state", incident, latest=True)
                pai.flush()
                record("bus_publish", {"topic": "enterprise/incident/state", "payload": incident})

            elif case_id == "core_reflex_and_brains":
                # 1. Senses & Knowledge: simulate departure -> arrival edge
                pai.publish("room/presence", {"someone": False, "nobody_s": 95}, latest=True)
                pai.flush()
                time.sleep(0.2)
                pai.publish("room/presence", {"someone": True, "nobody_s": 0, "by": "face"}, latest=True)
                pai.flush()
                record("sense_reflex", "Simulated room/presence transition False -> True (arrival edge)")

                # 2. Reflex action: warm glow + nod
                pai.light("warm", 3, seconds=8, wait=False)
                gest = pai.gesture("nod", timeout=15)
                record("reflex_action", {"light": "warm L3", "gesture": gest})

                # 3. Quick Brain (seconds)
                quick = pai.think_fast("Greet an engineer returning to their desk in one short sentence.")
                record("think_fast", quick)

                # 4. Slow Brain (agent planning)
                slow = pai.think_slow("Prepare a brief end-of-day enterprise handoff plan.")
                record("think_slow", slow)

                # 5. Voice action
                spoken = pai.say("Welcome back. Both quick thinking and background agent planning are online.")
                record("say", spoken)

            summary_payload = {
                "case_id": case_id,
                "title": meta["title"],
                "elapsed_ms": round((time.monotonic() - t0) * 1000),
                "timestamp": time.strftime("%H:%M:%S"),
            }
            pai.publish("enterprise/showcase/last", summary_payload, latest=True)
            pai.flush()

    return {
        "ok": True,
        "case_id": case_id,
        "title": meta["title"],
        "environment": meta["environment"],
        "elapsed_ms": round((time.monotonic() - t0) * 1000),
        "steps": steps,
    }


def run_custom_action(
    *,
    say: str | None = None,
    gesture: str | None = None,
    colour: str | None = None,
    level: int = 3,
    prompt: str | None = None,
) -> dict[str, Any]:
    """Run an ad-hoc user command from the browser console."""
    info = get_robot_info()
    results: dict[str, Any] = {}
    t0 = time.monotonic()

    with ROBOT_LOCK:
        with pai.connect(info["name"], timeout=8.0):
            if colour:
                pai.light(colour, max(1, min(5, int(level))), seconds=8, wait=False)
                results["light"] = {"colour": colour, "level": level}
            if prompt:
                results["think_fast"] = pai.think_fast(prompt)
            if say:
                results["say"] = pai.say(say)
            if gesture:
                results["gesture"] = pai.gesture(gesture, timeout=15)

    return {
        "ok": True,
        "elapsed_ms": round((time.monotonic() - t0) * 1000),
        "results": results,
    }
