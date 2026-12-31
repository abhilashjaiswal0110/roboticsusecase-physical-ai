# Pilot-to-Production Blueprint for Custom Enterprise PhysicalAI Use Cases

This guide outlines the engineering, security, integration, and operational requirements to take a custom PhysicalAI use case from a **local simulator prototype** to a **controlled hardware pilot** and finally to **enterprise-grade production**.

---

## Stage-Gate Overview

| Stage | Goal | Runtime Target | Exit Criteria |
|---|---|---|---|
| **0. Discovery & Simulation** | Prove value and natural behavior without hardware | Python SDK virtual robot (`pai`) + custom `pai env` scenes | Scenario passes `pai env check`, edge cases scored, stakeholder sign-off |
| **1. Hardware Pilot** | Validate real-world acoustics, vision, latency, and human UX | 1–5 physical robots (Lamp, Reachy Mini, or custom body) on isolated pilot VLAN | Measurable KPI improvement, acceptable interaction latency, zero safety incidents |
| **2. Enterprise Integration** | Connect robot bus to corporate identity, ITSM, calendars, and private AI | Pilot fleet + enterprise API gateways / MCP servers / private LLM endpoints | End-to-end authenticated workflows, audit trails, failover tested |
| **3. Production Fleet** | Scale across floors, offices, or sites with lifecycle management | Managed fleet with OTA updates, monitoring, and SRE runbooks | SLOs met, security/privacy sign-off, support & replacement process active |

---

## Phase 0: Simulation & Digital Twin Validation (Weeks 1–2)

Before procuring or deploying hardware, validate behavior in simulation:

1. **Model the physical space & edge cases**:
   - Create a custom environment (`pai env new <use-case>`) with realistic room events, interruptions, and noisy inputs.
   - Define objective success criteria in `challenge.json` and prove fairness by testing both a strong and a naive program (`pai env check --require-score`).
2. **Respect PhysicalAI design principles**:
   - Keep programs small and decoupled over named bus topics and services.
   - Avoid brittle hard-coded behavior rules (timers, word lists, arbitrary caps) where the model or a missing fact on the bus should decide.
   - Verify that autonomous motion, light, and speech feel calm and natural—not mechanical or intrusive.
3. **Zero-Docker developer onboarding**:
   - Teams can iterate locally with `physical-ai-sdk` (Python 3.10–3.13 for MuJoCo physics; 3.14 for lightweight non-physics simulation) without provisioning GPUs or Docker Desktop.

---

## Phase 1: Controlled Hardware Pilot (Weeks 3–6)

Moving from simulation to physical devices introduces real sensors, acoustics, lighting, and people.

### Hardware & Runtime Readiness
- **Target hardware**: Provision physical Lamp units (or port an existing robot body using [the porting guide](../os/docs/porting.md) with motor limits and safety envelopes).
- **On-device deployment**: Package and deploy the program directly onto the robot so it runs independently of a developer laptop:
  ```sh
  pai robot ls
  pai robot use <pilot-robot>
  pai program deploy <program-dir> --always
  pai program logs <program-name> -f
  ```
- **Latency & UX verification**: Measure real-world end-to-end response time on target hardware (wake/trigger → immediate feedback → spoken/physical completion), including first use, repeated triggers, and degraded network conditions.
- **Physical placement & ergonomics**: Validate microphone pickup vs. ambient office HVAC/chatter, camera field-of-view and glare, speaker volume limits for shared spaces, and power/network cabling.

### Pilot Success Metrics (Example KPIs)
- **Reception Concierge**: Median visitor check-in time, host notification latency, false-positive/false-negative escalation rate.
- **Meeting Room Facilitator**: Reduction in meeting overruns, participant sentiment score (non-intrusiveness).
- **SOC / DevOps Incident Beacon**: Mean time to acknowledge (MTTA) P1 alerts vs. Slack/email-only baselines.

---

## Phase 2: Enterprise Systems & AI Integration (Weeks 5–10)

In production, the robot is an embodied endpoint inside your existing enterprise architecture.

### 1. Enterprise Connectors & Event Bus Bridges
Build thin adapter services (or MCP servers) that subscribe to and publish on the robot's Foxglove WebSocket bus:
- **Workplace & Visitor Ops**: Microsoft Graph / Google Workspace Calendar, Envoy / Proxyclick visitor management, Lenel / HID badge access events.
- **IT Ops / SOC / DevOps**: PagerDuty, ServiceNow, Azure Monitor, Datadog, Jira Service Management, Microsoft Teams / Slack webhooks.
- **Agentic Orchestration**: Connect `think_slow` and MCP (`pai mcp`) to enterprise AI platforms (Microsoft Foundry, Azure OpenAI, Bedrock, Vertex AI, or self-hosted vLLM) with RAG over approved corporate knowledge bases.

### 2. Model Routing & Fallback Strategy
- **Reflex layer (0–100 ms, local)**: Presence, safety stops, touch, privacy mute—must never depend on WAN connectivity.
- **Quick Brain (1–2 s, edge or regional low-latency LLM)**: Conversational responses, quick triage summaries, intent routing.
- **Slow Brain (seconds–minutes, enterprise agent)**: Multi-step tool use, ticket creation, calendar rebooking, incident runbook execution.
- **Graceful degradation**: If cloud LLM or corporate APIs are unreachable, the robot must fall back cleanly to local status lighting and clear spoken status without hanging or looping.

---

## Phase 3: Security, Privacy & Governance (Mandatory Pre-Prod Gate)

Physical robots with cameras, microphones, and actuators require strict enterprise controls:

1. **Network & Protocol Security**:
   - Place robots on a dedicated **IoT / Robotics VLAN** with strict firewall egress rules (allowlist only required enterprise gateways and model endpoints).
   - Never expose the unauthenticated developer bridge (`8765`) on untrusted corporate Wi-Fi. Use the paired control protocol (`pai-control`, port `7731`) with scoped capability grants (`--grants body,light,speak,...`) and TLS/mTLS tunnels for remote management.
2. **Privacy by Design**:
   - Respect physical privacy controls (mute slides, camera shutter/ring indicator marks) at the OS/hardware layer—application code must never override user privacy state.
   - Minimize biometric/PII retention: keep face/voice embeddings ephemeral or on-device with explicit opt-in and automated purge policies (`GDPR` / corporate DPO review).
   - Sanitize transcripts and telemetry before forwarding to cloud LLMs or SIEM systems.
3. **Safety & Compliance**:
   - Enforce joint reach, velocity, and torque limits in the hardware body layer (`pai-body`), never solely in application scripts.
   - Maintain immutable audit logs of all external actions triggered by the robot (e.g., visitor badge approvals, P1 escalations, ticket creation).

---

## Phase 4: Production Fleet Operations (Day-2 Readiness)

| Operational Pillar | Production Requirement |
|---|---|
| **Fleet Provisioning** | Golden OS image, automated certificate/secret enrollment (e.g., Azure Key Vault / HashiCorp Vault), zero-touch pairing |
| **CI/CD & Releases** | Automated simulation regression tests (`pai env test`), pinned SDK/OS versions, staged canary rollouts (1 room → 1 floor → global) |
| **Observability** | Forward robot health (`room/presence`, bridge uptime, latency histograms, error rates) to Prometheus / Azure Monitor / OpenTelemetry |
| **Support & Spares** | Hot-swap hardware spares, remote diagnostics via authorized jump host, clear escalation between Facilities, IT, and Security |
| **Human-in-the-Loop** | Explicit operator override/mute, clear physical indicators when camera/mic are active, quarterly UX and prompt/skill reviews |

---

## Recommended 90-Day Rollout Plan

- **Days 1–15**: Select 1 high-value enterprise use case (e.g., Executive Briefing Center Concierge or SOC Incident Beacon); run stakeholders through the live [Enterprise Showcase](./README.md) in the browser.
- **Days 16–45**: Build custom environment + real enterprise API adapter (sandboxed ServiceNow/Graph/Teams); complete InfoSec & Privacy DPIA review.
- **Days 46–75**: Deploy 2–3 physical units in a single pilot room/floor; measure latency, reliability, and user adoption; tune skills and light/motion cues.
- **Days 76–90**: Harden networking/telemetry, finalize SRE runbooks, and approve Phase-2 multi-room production rollout.
