# Open Spatial Traversal Protocol (OSTP) — Draft v0.1

**An engine-agnostic, corporate-compatible, anti-walled-garden federation protocol for AI-automated 3D spatial worlds.**

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.9%2B-green.svg)](https://www.python.org/)
[![Dependencies](https://img.shields.io/badge/Dependencies-Zero_(Stdlib)-brightgreen.svg)]()

---

## Why OSTP Exists
Previous open-source metaverse projects (OpenSim, JanusWeb, High Fidelity) stalled because they forced developers into a single opinionated game engine or stripped away the commercial controls companies need to operate safely. Meanwhile, corporate platforms built closed 30%-tax walled gardens.

**OSTP takes the HTTP / SMTP approach:**
* **Engine-Agnostic:** Works with Unreal Engine, Unity, Godot, WebGPU/Three.js, X_ITE, or headless servers.
* **Anti-Walled-Garden by Wire Design:** Users own their portable identity (`ostp://user@home-node`) and cryptographically signed inventory receipts. No Host Node can lock a user inside its walls or trap their purchases.
* **Enterprise & Corporate Ready:** Nodes retain sovereign control over local physics, moderation, age/KYC gates, shader sandboxing, and DRM via deterministic `world_policy` negotiation.
* **Built for Complete AI Automation:** Treats autonomous world-building agents and AI NPCs as first-class, quota-bound citizens (`ostp-agent`) with hard triangle, VRAM, and draw-call budgets.
* **Rail-Agnostic Economy (`ostp-commerce`):** Standardizes quotes, portable entitlement receipts, and automated creator/host/AI-compute revenue splits across Stripe/fiat, stablecoins, or enterprise billing.

---

## Repository Contents

```text
ostp/
├── README.md                  # Project overview, architecture & quickstart
├── SPEC.md                    # Complete OSTP v0.1 wire specification
├── ROADMAP.md                 # 3-phase technical roadmap & contributor guide
├── LICENSE                    # Apache 2.0 License
├── traverse-request.schema.json # JSON Schema for traversal validation
├── ostp_node_server.py        # Zero-dependency Python reference Node server
├── ostp_client.py             # Zero-dependency Python terminal client & demo runner
└── ostp-verify.py             # Automated compliance test suite for any OSTP server
```

---

## 60-Second Quickstart (Zero Dependencies)

Both the reference server and client use **Python 3's standard library only**—no `pip install`, virtualenvs, or build steps required.

### 1. Start Two Federated Nodes
Open two terminals and launch an **Indie Plaza Node** (port `8001`) linked via portal to a **Commercial Brand Showroom Node** (port `8002`, running with `--strict` policy enforcement):

```bash
# Terminal 1: World A (Indie Plaza)
python3 ostp_node_server.py --port 8001 --name "Indie-Plaza" --portal "http://127.0.0.1:8002"

# Terminal 2: World B (Commercial Showroom with strict polygon/shader policies)
python3 ostp_node_server.py --port 8002 --name "Brand-Showroom" --portal "http://127.0.0.1:8001" --strict
```

### 2. Run the Python Client
In a third terminal, launch the interactive Python client (or run `--demo` for an automated end-to-end walkthrough):

```bash
# Interactive CLI mode
python3 ostp_client.py

# Or run the automated end-to-end federation, AI world-gen & commerce demo
python3 ostp_client.py --demo
```

### 3. Verify Protocol Compliance
Run the compliance test suite against both nodes:

```bash
python3 ostp-verify.py http://127.0.0.1:8001
python3 ostp-verify.py http://127.0.0.1:8002 --verbose
```

---

## Contributing
We are recruiting **systems architects, multiplayer networking engineers (WebRTC/QUIC), OpenUSD/glTF specialists, and AI agent developers**. Read [SPEC.md](./SPEC.md) and [ROADMAP.md](./ROADMAP.md) to pick up a Phase 1 milestone.
