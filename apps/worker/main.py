from __future__ import annotations

import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from packages.events import DomainEvent
from services.assessment import build_claimer

HEALTH_BODY = b'{"status":"ok"}'


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(HEALTH_BODY)))
            self.end_headers()
            self.wfile.write(HEALTH_BODY)
            return
        self.send_response(404)
        self.end_headers()


DISCOVERY_EVENT_TYPES = frozenset(
    {
        "company.discovered",
        "company.identity_resolved",
    }
)


class DiscoveryWorker:
    """No-op stub until V0.1B (AD-10). Does not advance lifecycle."""

    def process(self, event: DomainEvent | None = None) -> None:
        return None


def claim_and_ack(claimer=None):
    """Claim one unpublished outbox row and mark claimed/published. No lifecycle UPDATE."""
    active = claimer if claimer is not None else build_claimer()
    return active.claim_and_ack()


def _claim_once(claimer, discovery: DiscoveryWorker):
    """Claim only discovery event types. Never ack assessment.* (Story 2.3 owns those)."""
    event = claimer.claim_and_ack(event_types=DISCOVERY_EVENT_TYPES)
    discovery.process(event)
    return event


def _claim_loop(claimer, discovery: DiscoveryWorker) -> None:
    while True:
        try:
            _claim_once(claimer, discovery)
        except Exception:
            pass
        time.sleep(1.0)


def main() -> None:
    claimer = build_claimer()
    discovery = DiscoveryWorker()
    thread = threading.Thread(target=_claim_loop, args=(claimer, discovery), daemon=True)
    thread.start()
    server = HTTPServer(("0.0.0.0", 8081), HealthHandler)
    server.serve_forever()


if __name__ == "__main__":
    main()
