#!/usr/bin/env python3
"""
ostp_node_server.py - OSTP v0.1 Proof-of-Concept Node Server

Zero external dependencies (Python 3 standard library only).
Implements:
  - GET  /.well-known/ostp-node.json   (Node Discovery & Capabilities)
  - POST /ostp/v1/traverse/request     (Avatar Traversal & Policy Negotiation)
  - POST /ostp/v1/agent/lease          (AI World-Gen Spatial Lease Allocation)
  - POST /ostp/v1/agent/commit         (AI World-Gen Resource-Checked Scene Commit)
  - POST /ostp/v1/commerce/quote       (Rail-Agnostic Item/Portal Quote)
  - POST /ostp/v1/commerce/settle      (Signed Entitlement Receipt & Revenue Split)
  - GET  /ostp/v1/world/state          (Live Scene Objects, Entities & Economic Ledger)
"""

import argparse
import hashlib
import hmac
import json
import time
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse


class OSTPNodeState:
    def __init__(self, node_name: str, port: int, portal_target: str, strict: bool):
        self.node_name = node_name
        self.port = port
        self.portal_target = portal_target
        self.strict = strict
        self.signing_secret = f"ostp_secret_{node_name}_{port}".encode("utf-8")

        # Initial world objects (base plaza + glowing portal gate)
        self.objects = [
            {
                "object_id": "plaza_floor",
                "type": "ground",
                "color": "#1a2234" if not strict else "#221a2e",
                "pos": [0.0, -0.5, 0.0],
                "scale": [40.0, 1.0, 40.0],
                "author": "system"
            },
            {
                "object_id": "portal_gate_01",
                "type": "portal",
                "target_url": portal_target,
                "label": f"PORTAL -> {portal_target}",
                "color": "#00ffcc" if not strict else "#ffaa00",
                "pos": [0.0, 2.0, -10.0],
                "scale": [3.5, 4.0, 0.5],
                "author": "system"
            }
        ]

        # Active players & autonomous NPCs
        self.entities = {}
        self.leases = {}
        self.receipts = []
        self.quotes = {}

        # Resource limits per AI build lease
        self.lease_budget = {
            "allowed_formats": ["gltf-2.0", "openusd"],
            "max_triangles": 25000 if strict else 50000,
            "max_texture_vram_mb": 16 if strict else 32,
            "max_draw_calls": 20 if strict else 40,
            "allow_portals": False,
            "script_runtime": "declarative_triggers_only"
        }

        # Catalog items available in this world
        self.catalog = {
            "item_cyber_visor": {
                "title": "Neural HUD Visor (glTF 2.0)",
                "price_usd": 5.00,
                "creator": "ostp://curator-studio@builders.example",
                "agent": "ostp://architect-bot@builders.example"
            },
            "item_vip_pass": {
                "title": "Executive Showroom Key",
                "price_usd": 15.00,
                "creator": f"ostp://admin@{node_name.lower()}.example",
                "agent": "ostp://concierge-ai@builders.example"
            }
        }

    def sign_payload(self, data: dict) -> str:
        canonical = json.dumps(data, sort_keys=True).encode("utf-8")
        return "sig_hmac_" + hmac.new(self.signing_secret, canonical, hashlib.sha256).hexdigest()[:24]


class OSTPRequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        print(f"[{self.server.state.node_name}] {self.address_string()} - {format % args}")

    def _send_json(self, status: int, payload: dict):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(json.dumps(payload, indent=2).encode("utf-8"))

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def do_OPTIONS(self):
        self._send_json(200, {"status": "ok"})

    def do_GET(self):
        state: OSTPNodeState = self.server.state
        path = urlparse(self.path).path

        if path == "/.well-known/ostp-node.json":
            self._send_json(200, {
                "ostp_version": "0.1",
                "node_name": state.node_name,
                "portal_target": state.portal_target,
                "strict_commercial_mode": state.strict,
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
            })
        elif path == "/ostp/v1/world/state":
            self._send_json(200, {
                "node_name": state.node_name,
                "strict_commercial_mode": state.strict,
                "portal_target": state.portal_target,
                "objects": state.objects,
                "entities": list(state.entities.values()),
                "catalog": state.catalog,
                "recent_receipts": state.receipts[-5:]
            })
        else:
            self._send_json(404, {"error": "Endpoint not found"})

    def do_POST(self):
        state: OSTPNodeState = self.server.state
        path = urlparse(self.path).path

        try:
            body = self._read_json()
        except json.JSONDecodeError:
            self._send_json(400, {"error": "Invalid JSON body"})
            return

        # 1. Traversal & Policy Negotiation
        if path == "/ostp/v1/traverse/request":
            user = body.get("user", {})
            avatar = body.get("avatar", {})
            user_id = user.get("id", "ostp://guest@local")
            poly_count = avatar.get("poly_count", 15000)

            max_polys = 25000 if state.strict else 100000
            avatar_override = None
            if state.strict and poly_count > max_polys:
                avatar_override = "https://cdn.ostp.example/avatars/corporate_guest_lowpoly.glb"

            policy = {
                "allow_custom_shaders": not state.strict,
                "max_poly_count": max_polys,
                "drm_mode": "strict_entitlements" if state.strict else "open",
                "avatar_override": avatar_override
            }

            ticket = f"st_{uuid.uuid4().hex[:16]}"
            state.entities[user_id] = {
                "id": user_id,
                "display_name": user.get("display_name", "Visitor"),
                "entity_type": "human",
                "pos": [0.0, 1.0, 6.0],
                "avatar_effective": avatar_override or avatar.get("manifest_url", "default.glb"),
                "joined_at": int(time.time())
            }

            self._send_json(200, {
                "status": "accepted",
                "node": state.node_name,
                "session_ticket": ticket,
                "expires_in": 300,
                "world_policy": policy,
                "portal_exit": state.portal_target
            })

        # 2. Player Movement / Sync Update
        elif path == "/ostp/v1/world/move":
            user_id = body.get("user_id")
            pos = body.get("pos", [0.0, 1.0, 0.0])
            if user_id in state.entities:
                state.entities[user_id]["pos"] = pos
                self._send_json(200, {"status": "updated", "pos": pos})
            else:
                self._send_json(404, {"error": "Entity not active on this node"})

        # 3. AI Builder: Request Spatial Lease
        elif path == "/ostp/v1/agent/lease":
            agent = body.get("agent", {})
            if agent.get("entity_type") != "autonomous_agent":
                self._send_json(403, {"error": "Only entity_type='autonomous_agent' may request build leases"})
                return

            bounds = body.get("requested_bounds", {"min": [-15, 0, -15], "max": [15, 10, 15]})
            lease_id = f"lease_{uuid.uuid4().hex[:10]}"
            state.leases[lease_id] = {
                "lease_id": lease_id,
                "agent_id": agent.get("id", "ostp://bot@local"),
                "operator": agent.get("operator", "ostp://unknown@local"),
                "bounds": bounds,
                "budget": state.lease_budget,
                "created_at": int(time.time())
            }
            self._send_json(200, {
                "status": "granted",
                "lease_id": lease_id,
                "expires_in": 120,
                "approved_bounds": bounds,
                "resource_budget": state.lease_budget
            })

        # 4. AI Builder: Commit Generated Objects within Resource Budget
        elif path == "/ostp/v1/agent/commit":
            lease_id = body.get("lease_id")
            lease = state.leases.get(lease_id)
            if not lease:
                self._send_json(403, {"error": "Invalid or expired lease_id"})
                return

            manifest = body.get("zone_manifest", {})
            objects = manifest.get("objects", [])
            total_tris = sum(o.get("metrics", {}).get("triangles", 0) for o in objects)
            total_vram = sum(o.get("metrics", {}).get("texture_vram_mb", 0) for o in objects)

            if total_tris > lease["budget"]["max_triangles"]:
                self._send_json(422, {
                    "error": "Resource budget exceeded: max_triangles",
                    "submitted": total_tris,
                    "limit": lease["budget"]["max_triangles"]
                })
                return

            if total_vram > lease["budget"]["max_texture_vram_mb"]:
                self._send_json(422, {
                    "error": "Resource budget exceeded: max_texture_vram_mb",
                    "submitted": total_vram,
                    "limit": lease["budget"]["max_texture_vram_mb"]
                })
                return

            added = 0
            for obj in objects:
                state.objects.append({
                    "object_id": obj.get("object_id", f"gen_{uuid.uuid4().hex[:6]}"),
                    "type": obj.get("type", "structure"),
                    "label": obj.get("label", "AI Structure"),
                    "color": obj.get("color", "#44aaff"),
                    "pos": obj.get("transform", {}).get("pos", [0.0, 1.0, 0.0]),
                    "scale": obj.get("transform", {}).get("scale", [2.0, 2.0, 2.0]),
                    "author": lease["agent_id"]
                })
                added += 1

            for npc in manifest.get("npcs", []):
                npc_id = npc.get("id", f"ostp://npc-{uuid.uuid4().hex[:4]}@local")
                state.entities[npc_id] = {
                    "id": npc_id,
                    "display_name": npc.get("display_name", "AI Vendor"),
                    "entity_type": "autonomous_agent",
                    "pos": npc.get("spawn_pos", [3.0, 1.0, -2.0]),
                    "avatar_effective": "ai_npc_construct.glb"
                }

            self._send_json(200, {
                "status": "committed",
                "lease_id": lease_id,
                "objects_added": added,
                "metrics_verified": {"triangles": total_tris, "texture_vram_mb": total_vram}
            })

        # 5. Commerce: Request Quote
        elif path == "/ostp/v1/commerce/quote":
            item_id = body.get("item_id", "item_cyber_visor")
            buyer = body.get("buyer", "ostp://alice@home.example")
            item = state.catalog.get(item_id)
            if not item:
                self._send_json(404, {"error": f"Unknown catalog item: {item_id}"})
                return

            quote_id = f"qt_{uuid.uuid4().hex[:12]}"
            quote_data = {
                "quote_id": quote_id,
                "item_id": item_id,
                "title": item["title"],
                "buyer": buyer,
                "amount_usd": item["price_usd"],
                "accepted_rails": ["stripe", "usd_balance", "usdc", "node_credits"],
                "revenue_split": {
                    "creator_curator_70pct": {"recipient": item["creator"], "usd": round(item["price_usd"] * 0.70, 2)},
                    "node_host_20pct": {"recipient": f"ostp://host@{state.node_name.lower()}.example", "usd": round(item["price_usd"] * 0.20, 2)},
                    "ai_compute_10pct": {"recipient": item["agent"], "usd": round(item["price_usd"] * 0.10, 2)}
                }
            }
            quote_data["signature"] = state.sign_payload(quote_data)
            state.quotes[quote_id] = quote_data
            self._send_json(200, quote_data)

        # 6. Commerce: Settle & Issue Portable Entitlement Receipt
        elif path == "/ostp/v1/commerce/settle":
            quote_id = body.get("quote_id")
            rail = body.get("rail", "stripe")
            quote = state.quotes.get(quote_id)
            if not quote:
                self._send_json(404, {"error": "Quote not found or expired"})
                return

            receipt = {
                "receipt_id": f"rcpt_{uuid.uuid4().hex[:12]}",
                "quote_id": quote_id,
                "item_id": quote["item_id"],
                "title": quote["title"],
                "owner": quote["buyer"],
                "settled_via": rail,
                "amount_usd": quote["amount_usd"],
                "splits_executed": quote["revenue_split"],
                "portable": True,
                "issued_by": state.node_name,
                "timestamp": int(time.time())
            }
            receipt["entitlement_signature"] = state.sign_payload(receipt)
            state.receipts.append(receipt)
            self._send_json(200, {"status": "settled", "entitlement_receipt": receipt})

        else:
            self._send_json(404, {"error": "Endpoint not found"})


def main():
    parser = argparse.ArgumentParser(description="OSTP v0.1 Proof-of-Concept Node Server")
    parser.add_argument("--port", type=int, default=8001, help="Port to listen on")
    parser.add_argument("--name", type=str, default="Indie-Plaza", help="Node display name")
    parser.add_argument("--portal", type=str, default="http://127.0.0.1:8002", help="Target portal URL")
    parser.add_argument("--strict", action="store_true", help="Enable commercial policy enforcement")
    args = parser.parse_args()

    server = HTTPServer(("127.0.0.1", args.port), OSTPRequestHandler)
    server.state = OSTPNodeState(args.name, args.port, args.portal, args.strict)
    print(f"=== OSTP v0.1 Node '{args.name}' listening on http://127.0.0.1:{args.port} (strict={args.strict}) ===")
    print(f"    Portal linked to: {args.portal}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("
Shutting down node.")


if __name__ == "__main__":
    main()
