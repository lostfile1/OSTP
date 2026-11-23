# OSTP Technical Roadmap & Contributor Guide

## Phase 1: Wire Protocol & Reference Suite (Current — v0.1)
- [x] Core Discovery (`/.well-known/ostp-node.json`) & Traversal Handshake (`/ostp/v1/traverse/request`)
- [x] Commercial vs. Indie `world_policy` negotiation (`avatar_override`, shader/poly caps)
- [x] Autonomous AI World-Gen Spatial Leases & Resource Gatekeeper (`ostp-agent`)
- [x] Rail-Agnostic Commerce Quotes, Entitlement Receipts & 70/20/10 Splits (`ostp-commerce`)
- [x] Zero-dependency Python Reference Server (`ostp_node_server.py`), Python Client (`ostp_client.py`), and Compliance Suite (`ostp-verify.py`)
- [ ] Replace demo HMAC signatures with asymmetric **Ed25519** keypairs published in `/.well-known/ostp-node.json`

## Phase 2: Real-Time Spatial Transport & 3D Asset Verification (v0.2)
- [ ] Upgrade spatial state sync from HTTP polling to **WebSockets / WebRTC DataChannels** (20–60 Hz)
- [ ] Implement server-side binary header inspection for **glTF 2.0 (`.glb`)** and **OpenUSD (`.usdz`)** to verify actual triangle counts and texture dimensions
- [ ] Add WebAssembly (Wasm) sandbox gas metering for interactive object triggers
- [ ] Reference Three.js / WebGPU spatial browser client

## Phase 3: Federation Mesh & Enterprise Pilots (v0.3)
- [ ] Multi-node portal directory & decentralized Home Node DID resolution
- [ ] Live Stripe & USDC webhook adapters for `ostp-commerce` settlement
- [ ] Reference Unreal Engine 5 and Godot 4 C++/GDScript OSTP client plugins
