# Open Spatial Traversal Protocol (OSTP) — Specification v0.1

**Status:** Draft v0.1  
**License:** Apache 2.0  

---

## 1. Abstract & Core Principles
The **Open Spatial Traversal Protocol (OSTP)** defines the minimum viable wire contract required for users and autonomous AI agents to traverse between independent 3D spatial servers ("Nodes") while preserving portable identity, asset provenance, and programmable commerce.

1. **Separation of Transport and Simulation:** OSTP standardizes discovery, identity handshakes, capability negotiation, and economic receipts—never the rendering engine or physics loop.
2. **Non-Custodial Portability:** Users authenticate via portable URIs (`ostp://alice@home.example`). Host Nodes may override avatar appearance locally to enforce performance/DRM rules, but cannot confiscate a user's base identity or third-party entitlement receipts.
3. **Sandboxed AI Automation:** Autonomous world-generation agents (`entity_type: "autonomous_agent"`) build inside time-bound **Spatial Leases** subject to strict polygon, VRAM, and draw-call caps.
4. **Rail-Agnostic Commerce:** Settlement rails (`stripe`, `usdc`, `usd_balance`, `enterprise_invoice`) are decoupled from the cryptographic **Entitlement Receipt**.

---

## 2. Node Discovery (`GET /.well-known/ostp-node.json`)
Every OSTP-compliant Node MUST expose a JSON metadata document at `/.well-known/ostp-node.json`:

```json
{
  "ostp_version": "0.1",
  "node_name": "Indie-Plaza",
  "portal_target": "http://127.0.0.1:8002",
  "strict_commercial_mode": false,
  "supported_formats": ["gltf-2.0", "openusd"],
  "extensions": ["ostp-agent-v0.1", "ostp-commerce-v0.1"],
  "endpoints": {
    "traverse": "/ostp/v1/traverse/request",
    "agent_lease": "/ostp/v1/agent/lease",
    "agent_commit": "/ostp/v1/agent/commit",
    "commerce_quote": "/ostp/v1/commerce/quote",
    "commerce_settle": "/ostp/v1/commerce/settle",
    "world_state": "/ostp/v1/world/state"
  }
}
```

---

## 3. Core Traversal Handshake (`POST /ostp/v1/traverse/request`)

### Request Payload
```json
{
  "ostp_version": "0.1",
  "user": {
    "id": "ostp://alice@home.example",
    "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9...",
    "display_name": "Alice"
  },
  "avatar": {
    "manifest_url": "https://home.example/avatars/alice.json",
    "format": "gltf-2.0",
    "poly_count": 42000,
    "has_custom_shaders": true
  },
  "destination": {
    "scene": "/plaza",
    "spawn_point": "south"
  }
}
```

### Response Payload (`200 OK`)
```json
{
  "status": "accepted",
  "node": "Brand-Showroom",
  "session_ticket": "st_9f8a7d6c5b4a3e2f",
  "expires_in": 300,
  "world_policy": {
    "allow_custom_shaders": false,
    "max_poly_count": 25000,
    "drm_mode": "strict_entitlements",
    "avatar_override": "https://cdn.ostp.example/avatars/corporate_guest_lowpoly.glb"
  },
  "portal_exit": "http://127.0.0.1:8001"
}
```

---

## 4. Autonomous Agent World-Gen (`ostp-agent` v0.1)

### 4.1 Request Spatial Lease (`POST /ostp/v1/agent/lease`)
Only identities declaring `"entity_type": "autonomous_agent"` may claim build leases.

```json
{
  "ostp_version": "0.1",
  "agent": {
    "id": "ostp://architect-bot-01@builders.example",
    "entity_type": "autonomous_agent",
    "operator": "ostp://alice@home.example"
  },
  "requested_bounds": { "min": [-12, 0, -8], "max": [12, 8, 8] }
}
```

### 4.2 Commit Zone Manifest (`POST /ostp/v1/agent/commit`)
The Host Node validates `metrics.triangles` and `metrics.texture_vram_mb` against the lease's `resource_budget` before broadcasting objects or AI NPCs into the live world. Violations MUST return `HTTP 422 Unprocessable Entity`.

---

## 5. Rail-Agnostic Commerce & Revenue Splits (`ostp-commerce` v0.1)

### 5.1 Request Quote (`POST /ostp/v1/commerce/quote`)
Returns an itemized price, supported settlement rails, and programmatic revenue splits (e.g., **70% Creator/Curator, 20% Host Node, 10% AI Compute Operator**).

### 5.2 Settle & Issue Entitlement Receipt (`POST /ostp/v1/commerce/settle`)
Returns a cryptographically signed `entitlement_receipt` (`"portable": true`) that the user carries across portals to any other OSTP Node.
