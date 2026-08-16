"""In-process GET /health checks for the Compose app stubs. No Docker required."""

from __future__ import annotations

import importlib.util
import threading
from http.server import HTTPServer
from pathlib import Path
from urllib.request import urlopen

from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load(module_name: str, path: Path):
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_control_api_health_ok() -> None:
    control_api = _load("control_api_main", REPO_ROOT / "apps" / "control-api" / "main.py")
    with TestClient(control_api.app) as client:
        response = client.get("/health")
    assert response.status_code == 200


def test_worker_health_ok() -> None:
    worker = _load("worker_main", REPO_ROOT / "apps" / "worker" / "main.py")
    server = HTTPServer(("127.0.0.1", 0), worker.HealthHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_address[1]
        with urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as response:
            assert response.status == 200
    finally:
        server.shutdown()
        thread.join(timeout=2)
