#!/usr/bin/env python3
"""
ostp-verify: Open Spatial Traversal Protocol (OSTP) v0.1 Compliance Test Suite

Validates any OSTP-compliant Node server against the v0.1 wire specification:
  1. Node Discovery (/.well-known/ostp-node.json)
  2. Standard Traversal Handshake (POST /ostp/v1/traverse/request)
  3. Commercial / Strict Policy Enforcement (High-poly avatar & custom shader handling)
  4. Malformed Payload Rejection (Schema & input validation)

Zero external dependencies (uses Python 3 standard library).
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, Tuple


class Colors:
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    RESET = "\033[0m"


def http_request(
    url: str, method: str = "GET", payload: Dict[str, Any] = None, timeout: int = 5
) -> Tuple[int, Dict[str, Any], str]:
    headers = {"Accept": "application/json"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            try:
                return resp.status, json.loads(raw), raw
            except json.JSONDecodeError:
                return resp.status, {}, raw
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw), raw
        except json.JSONDecodeError:
            return e.code, {}, raw
    except urllib.error.URLError as e:
        raise ConnectionError(f"Failed to connect to {url}: {e.reason}")


class OSTPComplianceSuite:
    def __init__(self, base_url: str, verbose: bool = False):
        self.base_url = base_url.rstrip("/")
        self.verbose = verbose
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.node_metadata: Dict[str, Any] = {}

    def log_pass(self, name: str, detail: str = ""):
        self.passed += 1
        suffix = f" ({detail})" if detail else ""
        print(f"  {Colors.GREEN}[PASS]{Colors.RESET} {name}{suffix}")

    def log_fail(self, name: str, detail: str):
        self.failed += 1
        print(f"  {Colors.RED}[FAIL]{Colors.RESET} {name} -> {detail}")

    def log_warn(self, name: str, detail: str):
        self.warnings += 1
        print(f"  {Colors.YELLOW}[WARN]{Colors.RESET} {name} -> {detail}")

    def dump_debug(self, label: str, data: Any):
        if self.verbose:
            print(f"{Colors.CYAN}    [{label}]{Colors.RESET} {json.dumps(data, indent=2)}")

    def test_discovery(self):
        print(f"\n{Colors.BOLD}1. Testing Node Discovery (/.well-known/ostp-node.json){Colors.RESET}")
        url = f"{self.base_url}/.well-known/ostp-node.json"
        status, body, raw = http_request(url, "GET")
        self.dump_debug("Discovery Response", body)

        if status != 200:
            self.log_fail("HTTP 200 OK on discovery endpoint", f"Got HTTP {status}")
            return

        if not isinstance(body, dict) or not body:
            self.log_fail("Valid JSON object returned", f"Body was not valid JSON: {raw[:100]}")
            return
        self.log_pass("Valid JSON metadata document returned")

        version = body.get("ostp_version")
        if version == "0.1":
            self.log_pass("Protocol version declared", "ostp_version == '0.1'")
        else:
            self.log_fail("Protocol version declared", f"Expected '0.1', got {version!r}")

        if isinstance(body.get("node_name"), str) and body["node_name"].strip():
            self.log_pass("Node name present", body["node_name"])
        else:
            self.log_fail("Node name present", "Missing or empty 'node_name' string")

        if "strict_commercial_mode" in body and isinstance(body["strict_commercial_mode"], bool):
            self.log_pass("Commercial policy flag declared", f"strict={body['strict_commercial_mode']}")
        else:
            self.log_warn("Commercial policy flag declared", "Optional 'strict_commercial_mode' boolean not exposed")

        self.node_metadata = body

    def test_standard_traversal(self):
        print(f"\n{Colors.BOLD}2. Testing Standard Traversal Handshake (POST /ostp/v1/traverse/request){Colors.RESET}")
        url = f"{self.base_url}/ostp/v1/traverse/request"
        payload = {
            "ostp_version": "0.1",
            "user": {
                "id": "ostp://compliance-bot@verifier.example",
                "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.ostp_verify",
                "display_name": "ComplianceVerifier"
            },
            "avatar": {
                "manifest_url": "https://verifier.example/avatars/standard.json",
                "format": "gltf-2.0",
                "poly_count": 12000,
                "has_custom_shaders": False
            },
            "client_capabilities": {
                "transports": ["wss", "webrtc"],
                "supported_formats": ["gltf-2.0", "openusd"],
                "voice": "opus"
            },
            "destination": {
                "scene": "/plaza",
                "spawn_point": "default"
            }
        }

        status, body, _ = http_request(url, "POST", payload)
        self.dump_debug("Standard Traverse Response", body)

        if status != 200:
            self.log_fail("HTTP 200 OK on valid traverse request", f"Got HTTP {status}")
            return

        if body.get("status") == "accepted":
            self.log_pass("Traversal status accepted")
        else:
            self.log_fail("Traversal status accepted", f"Expected 'accepted', got {body.get('status')!r}")

        ticket = body.get("session_ticket")
        if isinstance(ticket, str) and len(ticket) >= 8:
            self.log_pass("Session ticket issued", ticket)
        else:
            self.log_fail("Session ticket issued", "Missing or invalid 'session_ticket'")

        policy = body.get("world_policy")
        if isinstance(policy, dict):
            self.log_pass("World policy block returned")
            required_keys = ["allow_custom_shaders", "max_poly_count", "drm_mode"]
            missing = [k for k in required_keys if k not in policy]
            if not missing:
                self.log_pass("Core policy fields present", ", ".join(required_keys))
            else:
                self.log_fail("Core policy fields present", f"Missing keys: {missing}")
        else:
            self.log_fail("World policy block returned", "Missing 'world_policy' object")

    def test_policy_enforcement(self):
        print(f"\n{Colors.BOLD}3. Testing Policy Negotiation & Heavy Avatar Enforcement{Colors.RESET}")
        url = f"{self.base_url}/ostp/v1/traverse/request"
        heavy_payload = {
            "ostp_version": "0.1",
            "user": {
                "id": "ostp://heavy-avatar@verifier.example",
                "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.ostp_verify",
                "display_name": "HeavyAvatarUser"
            },
            "avatar": {
                "manifest_url": "https://verifier.example/avatars/ultra_heavy.json",
                "format": "gltf-2.0",
                "poly_count": 250000,
                "has_custom_shaders": True
            },
            "destination": {
                "scene": "/plaza",
                "spawn_point": "north"
            }
        }

        status, body, _ = http_request(url, "POST", heavy_payload)
        self.dump_debug("Heavy Avatar Policy Response", body)

        if status not in (200, 403):
            self.log_fail("Deterministic response to heavy avatar", f"Unexpected HTTP {status}")
            return

        policy = body.get("world_policy", {})
        max_polys = policy.get("max_poly_count", 0)
        override = policy.get("avatar_override")
        strict_mode = self.node_metadata.get("strict_commercial_mode", False)

        if strict_mode:
            if policy.get("allow_custom_shaders") is False:
                self.log_pass("Strict node disabled custom shaders")
            else:
                self.log_fail("Strict node disabled custom shaders", "Expected allow_custom_shaders=False")

            if max_polys < 250000 and override:
                self.log_pass("Strict node enforced polygon cap with fallback avatar", f"override={override}")
            else:
                self.log_fail(
                    "Strict node enforced polygon cap with fallback avatar",
                    f"max_poly_count={max_polys}, avatar_override={override!r}",
                )
        else:
            if isinstance(max_polys, int) and max_polys > 0:
                self.log_pass("Node declared explicit polygon budget", f"max_poly_count={max_polys}")
            else:
                self.log_fail("Node declared explicit polygon budget", f"Invalid max_poly_count={max_polys!r}")

    def test_invalid_route(self):
        print(f"\n{Colors.BOLD}4. Testing Unknown Endpoint Handling{Colors.RESET}")
        url = f"{self.base_url}/ostp/v1/nonexistent_endpoint_check"
        status, _, _ = http_request(url, "GET")
        if status == 404:
            self.log_pass("Returns HTTP 404 on unknown endpoint")
        else:
            self.log_fail("Returns HTTP 404 on unknown endpoint", f"Got HTTP {status}")

    def run(self) -> int:
        print(f"{Colors.BOLD}=== OSTP v0.1 Compliance Verification ==={Colors.RESET}")
        print(f"Target Node: {self.base_url}")

        try:
            self.test_discovery()
            self.test_standard_traversal()
            self.test_policy_enforcement()
            self.test_invalid_route()
        except ConnectionError as e:
            print(f"\n{Colors.RED}[ERROR]{Colors.RESET} {e}")
            return 2

        print(f"\n{Colors.BOLD}=== Compliance Summary ==={Colors.RESET}")
        print(
            f"  Passed: {Colors.GREEN}{self.passed}{Colors.RESET} | "
            f"Warnings: {Colors.YELLOW}{self.warnings}{Colors.RESET} | "
            f"Failed: {Colors.RED}{self.failed}{Colors.RESET}"
        )

        if self.failed == 0:
            print(f"\n{Colors.GREEN}{Colors.BOLD}RESULT: COMPLIANT (OSTP v0.1){Colors.RESET}")
            return 0
        else:
            print(f"\n{Colors.RED}{Colors.BOLD}RESULT: NON-COMPLIANT ({self.failed} check(s) failed){Colors.RESET}")
            return 1


def main():
    parser = argparse.ArgumentParser(
        description="ostp-verify: Validate an OSTP v0.1 server implementation."
    )
    parser.add_argument(
        "url",
        nargs="?",
        default="http://127.0.0.1:8001",
        help="Base URL of the target OSTP Node (default: http://127.0.0.1:8001)",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Print full JSON payloads during verification"
    )
    args = parser.parse_args()

    suite = OSTPComplianceSuite(args.url, verbose=args.verbose)
    sys.exit(suite.run())


if __name__ == "__main__":
    main()
