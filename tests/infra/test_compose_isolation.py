"""Static isolation checks for the local Compose stack."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
COMPOSE_PATH = REPO_ROOT / "infra" / "docker" / "docker-compose.yml"
ENV_EXAMPLE_PATH = REPO_ROOT / "infra" / "docker" / ".env.example"
ADAPTER_PATH = REPO_ROOT / "docs" / "adapters" / "twenty.md"
SCAN_ROOTS = (
    REPO_ROOT / "infra" / "docker",
    REPO_ROOT / "apps",
    REPO_ROOT / "tests" / "infra",
    ADAPTER_PATH,
)

ALLOWED_SERVICES = frozenset({"control-api", "worker", "postgres"})
ALLOWED_PG_MAPPING = ("5434", "5432")
CRM_DEFAULT = "http://localhost:3000"
TWENTY_PIN = "twentycrm/twenty:v2.31.1"

# Built from parts so a literal search of this tree does not match the tokens.
FORBIDDEN_SUBSTRINGS = (
    "".join(("Auda", "_", "Systems", "3")),
    "".join(("compliance", "-")),
    "".join(("twentycrm/twenty:", "latest")),
    "".join(("~/", "twenty")),
)
FORBIDDEN_HOST_PORTS = (
    "".join(("54", "32")),
    "".join(("54", "33")),
    "".join(("63", "79")),
    "".join(("30", "00")),
)
FORBIDDEN_SERVICE_NAMES = frozenset(
    {
        "twenty",
        "".join(("re", "dis")),
    }
)

PORT_LINE = re.compile(
    r"""^\s*-\s*['"]?(?:(?:\d{1,3}\.){3}\d{1,3}:)?(\d+):(\d+)['"]?\s*$"""
)
SERVICE_LINE = re.compile(r"^  ([A-Za-z0-9_-]+):\s*(?:#.*)?$")


def _compose_text() -> str:
    return COMPOSE_PATH.read_text(encoding="utf-8")


def _service_names(text: str) -> set[str]:
    names: set[str] = set()
    in_services = False
    for line in text.splitlines():
        if line.startswith("services:"):
            in_services = True
            continue
        if in_services:
            if line and not line[0].isspace():
                break
            match = SERVICE_LINE.match(line)
            if match:
                names.add(match.group(1))
    return names


def _published_ports(text: str) -> list[tuple[str, str]]:
    return [match.groups() for line in text.splitlines() if (match := PORT_LINE.match(line))]


def _service_bodies(text: str) -> dict[str, str]:
    bodies: dict[str, str] = {}
    current: str | None = None
    buf: list[str] = []
    in_services = False
    for line in text.splitlines():
        if line.startswith("services:"):
            in_services = True
            continue
        if not in_services:
            continue
        if line and not line[0].isspace():
            break
        match = SERVICE_LINE.match(line)
        if match:
            if current is not None:
                bodies[current] = "\n".join(buf)
            current = match.group(1)
            buf = []
            continue
        if current is not None:
            buf.append(line)
    if current is not None:
        bodies[current] = "\n".join(buf)
    return bodies


_SCAN_SUFFIXES = {".yml", ".yaml", ".md", ".py", ".txt", ".example", ".env"}
_SCAN_NAMES = {"Dockerfile", "docker-compose.yml", ".env", ".env.example"}


def _is_scanned_text(path: Path) -> bool:
    if "__pycache__" in path.parts or path.suffix == ".pyc":
        return False
    return path.name in _SCAN_NAMES or path.suffix in _SCAN_SUFFIXES or path.name.startswith(".env")


def _iter_scanned_files() -> list[Path]:
    files: list[Path] = []
    for root in SCAN_ROOTS:
        if root.is_file():
            if _is_scanned_text(root):
                files.append(root)
            continue
        if not root.is_dir():
            continue
        files.extend(path for path in root.rglob("*") if path.is_file() and _is_scanned_text(path))
    return files


def test_compose_project_and_volume() -> None:
    text = _compose_text()
    assert re.search(r"^name:\s*acquisition-platform\s*$", text, re.MULTILINE)
    assert "acquisition_pgdata" in text


def test_only_allowed_services() -> None:
    services = _service_names(_compose_text())
    assert services == ALLOWED_SERVICES
    for name in services:
        assert name.lower() not in FORBIDDEN_SERVICE_NAMES
        assert "".join(("re", "dis")) not in name.lower()
        assert "twenty" not in name.lower()


def test_postgres_publish_mapping_allowed() -> None:
    mappings = _published_ports(_compose_text())
    assert ALLOWED_PG_MAPPING in mappings
    # Container-side 5432 is expected on the allowed mapping and is not a failure.
    assert any(container == ALLOWED_PG_MAPPING[1] for _host, container in mappings)


def test_no_forbidden_host_ports() -> None:
    host_ports = {host for host, _container in _published_ports(_compose_text())}
    forbidden = set(FORBIDDEN_HOST_PORTS)
    assert host_ports.isdisjoint(forbidden)


def test_crm_base_url_default() -> None:
    compose = _compose_text()
    env_example = ENV_EXAMPLE_PATH.read_text(encoding="utf-8")
    assert "CRM_BASE_URL" in compose
    assert f"${{CRM_BASE_URL:-{CRM_DEFAULT}}}" in compose
    assert f"CRM_BASE_URL={CRM_DEFAULT}" in env_example


def test_compose_does_not_start_crm() -> None:
    text = _compose_text()
    assert "twentycrm" not in text
    assert "".join(("re", "dis")) not in text.lower()


def test_twenty_image_pin() -> None:
    adapter = ADAPTER_PATH.read_text(encoding="utf-8")
    assert TWENTY_PIN in adapter
    assert "".join(("twentycrm/twenty:", "latest")) not in adapter
    assert "latest" in adapter
    assert "forbidden" in adapter.lower() or "do not use" in adapter.lower()


def test_scanned_trees_omit_forbidden_tokens() -> None:
    needle_auda, needle_compliance, needle_latest, needle_home = FORBIDDEN_SUBSTRINGS
    for path in _iter_scanned_files():
        text = path.read_text(encoding="utf-8")
        assert needle_auda not in text, f"{path} contains a forbidden project path"
        assert needle_compliance not in text, f"{path} contains a forbidden name prefix"
        assert needle_latest not in text, f"{path} floats the CRM image tag"
        assert needle_home not in text, f"{path} references a home CRM compose path"


def test_healthchecks_defined_for_all_services() -> None:
    bodies = _service_bodies(_compose_text())
    for name in ("control-api", "worker", "postgres"):
        assert name in bodies, f"missing service {name}"
        assert re.search(r"^\s+healthcheck:\s*$", bodies[name], re.MULTILINE), (
            f"{name} is missing its own healthcheck block"
        )
