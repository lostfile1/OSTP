#!/usr/bin/env python3
"""
ostp_client.py - OSTP v0.1 Reference Python Client

Zero external dependencies (Python 3 standard library only).
Demonstrates:
  - Node discovery (/.well-known/ostp-node.json)
  - Traversal handshake & policy negotiation (/ostp/v1/traverse/request)
  - Spatial movement & portal jumping across federated servers
  - Autonomous AI world-generation leases & budget enforcement (/ostp/v1/agent/*)
  - Rail-agnostic commerce & portable inventory across portals (/ostp/v1/commerce/*)

Usage:
  python3 ostp_client.py                # Interactive CLI mode
  python3 ostp_client.py --demo         # Automated end-to-end federation walkthrough
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple


class C:
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    MAGENTA = "\033[95m"
    BOLD = "\033[1m"
    RESET = "\033[0m"


def api_call(url: str, method: str = "GET", payload: Optional[Dict[str, Any]] = None) -> Tuple[int, Dict[str, Any]]:
    headers = {"Accept": "application/json"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except json.JSONDecodeError:
            return e.code, {"error": raw}
    except urllib.error.URLError as e:
        raise ConnectionError(f"Cannot reach {url} ({e.reason}). Is ostp_node_server.py running?")


class OSTPClient:
    def __init__(self, user_id: str, display_name: str):
        self.user_id = user_id
        self.display_name = display_name
        self.current_node_url: Optional[str] = None
        self.node_info: Dict[str, Any] = {}
        self.session_ticket: Optional[str] = None
        self.active_policy: Dict[str, Any] = {}
        self.pos: List[float] = [0.0, 1.0, 6.0]
        self.portable_inventory: List[Dict[str, Any]] = []

    def discover_and_enter(self, node_url: str, poly_count: int = 42000, custom_shaders: bool = True) -> bool:
        node_url = node_url.rstrip("/")
        print(f"\n{C.CYAN}[DISCOVERY]{C.RESET} Fetching {node_url}/.well-known/ostp-node.json ...")
        status, meta = api_call(f"{node_url}/.well-known/ostp-node.json", "GET")
        if status != 200:
            print(f"{C.RED}[ERROR]{C.RESET} Discovery failed (HTTP {status}): {meta}")
            return False

        self.node_info = meta
        print(
            f"  Found Node: {C.BOLD}{meta.get('node_name')}{C.RESET} | "
            f"OSTP v{meta.get('ostp_version')} | Strict Commercial: {meta.get('strict_commercial_mode')}"
        )

        print(f"{C.CYAN}[TRAVERSE]{C.RESET} Requesting entry with {poly_count:,}-poly glTF avatar (custom_shaders={custom_shaders})...")
        req_payload = {
            "ostp_version": "0.1",
            "user": {
                "id": self.user_id,
                "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.demo_client",
                "display_name": self.display_name
            },
            "avatar": {
                "manifest_url": "https://home.example/avatars/alice_v2.json",
                "format": "gltf-2.0",
                "poly_count": poly_count,
                "has_custom_shaders": custom_shaders
            },
            "destination": {"scene": "/plaza", "spawn_point": "south"}
        }

        status, resp = api_call(f"{node_url}/ostp/v1/traverse/request", "POST", req_payload)
        if status != 200 or resp.get("status") != "accepted":
            print(f"{C.RED}[DENIED]{C.RESET} Traversal rejected (HTTP {status}): {resp}")
            return False

        self.current_node_url = node_url
        self.session_ticket = resp["session_ticket"]
        self.active_policy = resp["world_policy"]
        self.pos = [0.0, 1.0, 6.0]

        override = self.active_policy.get("avatar_override")
        policy_color = C.YELLOW if override else C.GREEN
        print(f"{C.GREEN}[CONNECTED]{C.RESET} Ticket: {self.session_ticket} | Portal Exit: {resp.get('portal_exit')}")
        print(f"  {policy_color}Enforced Policy:{C.RESET} {json.dumps(self.active_policy)}")
        return True

    def step_through_portal(self) -> bool:
        target = self.node_info.get("portal_target")
        if not target:
            print(f"{C.YELLOW}[INFO]{C.RESET} Current node has no linked portal_target.")
            return False
        print(f"\n{C.MAGENTA}[PORTAL JUMP]{C.RESET} Stepping through spatial portal -> {target}")
        return self.discover_and_enter(target)

    def inspect_world(self):
        status, state = api_call(f"{self.current_node_url}/ostp/v1/world/state", "GET")
        if status != 200:
            print(f"{C.RED}[ERROR]{C.RESET} Could not fetch world state.")
            return
        print(f"\n{C.BOLD}--- World State: {state.get('node_name')} ---{C.RESET}")
        print(f"  Objects ({len(state.get('objects', []))}):")
        for obj in state.get("objects", []):
            print(f"    - {obj['object_id']} ({obj['type']}) at {obj['pos']} [author: {obj['author']}]")
        print(f"  Active Entities ({len(state.get('entities', []))}):")
        for ent in state.get("entities", []):
            print(f"    - {ent['display_name']} ({ent['id']}) [{ent['entity_type']}] at {ent['pos']}")

    def trigger_ai_builder(self, exceed_budget: bool = False):
        mode_label = "OVER-BUDGET TEST (95k tris)" if exceed_budget else "VALID BUILD (18k tris)"
        print(f"\n{C.CYAN}[AI AGENT]{C.RESET} Requesting Spatial Lease ({mode_label})...")
        status, lease = api_call(
            f"{self.current_node_url}/ostp/v1/agent/lease",
            "POST",
            {
                "ostp_version": "0.1",
                "agent": {
                    "id": "ostp://architect-bot-01@builders.example",
                    "entity_type": "autonomous_agent",
                    "operator": self.user_id
                },
                "requested_bounds": {"min": [-12, 0, -8], "max": [12, 8, 8]}
            }
        )
        if status != 200:
            print(f"{C.RED}[LEASE DENIED]{C.RESET} {lease}")
            return

        lease_id = lease["lease_id"]
        budget = lease["resource_budget"]
        print(f"  Lease Granted: {lease_id} (Max Triangles: {budget['max_triangles']:,}, Max VRAM: {budget['max_texture_vram_mb']}MB)")

        commit_payload = {
            "lease_id": lease_id,
            "zone_manifest": {
                "biome_tag": "automated_market",
                "objects": [
                    {
                        "object_id": "ai_generated_kiosk_01",
                        "type": "structure",
                        "label": "Automated Retail Kiosk",
                        "transform": {"pos": [4.5, 1.0, -2.0], "scale": [2.5, 2.0, 2.5]},
                        "metrics": {
                            "triangles": 95000 if exceed_budget else 18000,
                            "texture_vram_mb": 8,
                            "draw_calls": 6
                        }
                    }
                ],
                "npcs": [] if exceed_budget else [
                    {
                        "id": "ostp://merchant-ai-01@builders.example",
                        "display_name": "Autonomous Shopkeeper",
                        "spawn_pos": [5.5, 1.0, -2.0]
                    }
                ]
            }
        }

        c_status, c_resp = api_call(f"{self.current_node_url}/ostp/v1/agent/commit", "POST", commit_payload)
        if c_status == 200:
            print(f"{C.GREEN}[COMMITTED]{C.RESET} AI Scene live! Verified metrics: {c_resp['metrics_verified']}")
        else:
            print(f"{C.YELLOW}[GATEKEEPER BLOCKED (HTTP {c_status})]{C.RESET} {c_resp}")

    def purchase_item(self, item_id: str = "item_cyber_visor"):
        print(f"\n{C.CYAN}[COMMERCE]{C.RESET} Requesting quote for '{item_id}'...")
        q_status, quote = api_call(
            f"{self.current_node_url}/ostp/v1/commerce/quote",
            "POST",
            {"item_id": item_id, "buyer": self.user_id}
        )
        if q_status != 200:
            print(f"{C.RED}[QUOTE ERROR]{C.RESET} {quote}")
            return

        print(f"  Quote {quote['quote_id']}: {quote['title']} — ${quote['amount_usd']:.2f}")
        print(f"  Automated Splits: {json.dumps(quote['revenue_split'])}")

        s_status, receipt_resp = api_call(
            f"{self.current_node_url}/ostp/v1/commerce/settle",
            "POST",
            {"quote_id": quote["quote_id"], "rail": "stripe"}
        )
        if s_status == 200:
            rcpt = receipt_resp["entitlement_receipt"]
            self.portable_inventory.append(rcpt)
            print(f"{C.GREEN}[SETTLED]{C.RESET} Portable Receipt Issued: {rcpt['receipt_id']} (Sig: {rcpt['entitlement_signature']})")

    def show_inventory(self):
        print(f"\n{C.BOLD}--- Portable Inventory ({len(self.portable_inventory)} item(s)) ---{C.RESET}")
        if not self.portable_inventory:
            print("  (Empty)")
        for item in self.portable_inventory:
            print(
                f"  * {item['title']} | Issued by: {item['issued_by']} | "
                f"Portable: {item['portable']} | Sig: {item['entitlement_signature']}"
            )


def run_automated_demo(start_url: str):
    print(f"{C.BOLD}========================================================{C.RESET}")
    print(f"{C.BOLD}  OSTP v0.1 Automated Federation & Economy Walkthrough  {C.RESET}")
    print(f"{C.BOLD}========================================================{C.RESET}")

    client = OSTPClient(user_id="ostp://alice@home.example", display_name="Alice")

    # 1. Connect to Indie Plaza (8001)
    if not client.discover_and_enter(start_url):
        sys.exit(1)

    # 2. Trigger AI World-Gen Agent on Indie Plaza
    client.trigger_ai_builder(exceed_budget=False)

    # 3. Purchase an item with 70/20/10 revenue splits
    client.purchase_item("item_cyber_visor")
    client.show_inventory()

    # 4. Walk through Portal into Commercial Brand Showroom (8002)
    if client.step_through_portal():
        # 5. Test Commercial Gatekeeper rejecting over-budget AI geometry
        client.trigger_ai_builder(exceed_budget=True)
        # 6. Confirm portable inventory survived the cross-server portal jump
        client.show_inventory()
        client.inspect_world()

    print(f"\n{C.GREEN}{C.BOLD}Demo complete.{C.RESET}")


def run_interactive(start_url: str):
    client = OSTPClient(user_id="ostp://alice@home.example", display_name="Alice")
    if not client.discover_and_enter(start_url):
        sys.exit(1)

    menu = """
Commands:
  [1] Inspect current world state & entities
  [2] Trigger AI Builder Agent (valid 18k poly stall + AI merchant)
  [3] Test Resource Gatekeeper (submit over-budget 95k poly mesh)
  [4] Buy Neural HUD Visor ($5.00 with 70/20/10 split)
  [5] View portable inventory
  [6] Step through Portal to linked Node
  [q] Quit
"""
    while True:
        print(menu)
        choice = input("ostp> ").strip().lower()
        if choice == "1":
            client.inspect_world()
        elif choice == "2":
            client.trigger_ai_builder(exceed_budget=False)
        elif choice == "3":
            client.trigger_ai_builder(exceed_budget=True)
        elif choice == "4":
            client.purchase_item("item_cyber_visor")
        elif choice == "5":
            client.show_inventory()
        elif choice == "6":
            client.step_through_portal()
        elif choice == "q":
            break
        else:
            print("Unknown command.")


def main():
    parser = argparse.ArgumentParser(description="OSTP v0.1 Reference Python Client")
    parser.add_argument("--node", default="http://127.0.0.1:8001", help="Initial OSTP Node URL")
    parser.add_argument("--demo", action="store_true", help="Run automated end-to-end walkthrough")
    args = parser.parse_args()

    try:
        if args.demo:
            run_automated_demo(args.node)
        else:
            run_interactive(args.node)
    except ConnectionError as e:
        print(f"\n{C.RED}[CONNECTION ERROR]{C.RESET} {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
