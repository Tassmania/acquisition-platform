"""SecretProvider I/O matrix: prompt/log fixture and env-bypass guard."""

from __future__ import annotations

import ast
import logging
import uuid
from pathlib import Path

import pytest

from services.policy import (
    REDACTED_PLACEHOLDER,
    EnvSecretProvider,
    ExternalAction,
    PolicyEngine,
    SecretProvider,
    render_research_prompt,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SECRET_ADAPTER = (REPO_ROOT / "services" / "policy" / "secrets.py").resolve()
PRODUCTION_ROOTS = (
    REPO_ROOT / "apps",
    REPO_ROOT / "src",
    REPO_ROOT / "services",
    REPO_ROOT / "agents",
)
_ENV_ATTRS = frozenset({"environ", "getenv"})


def _iter_production_python() -> list[Path]:
    files: list[Path] = []
    for root in PRODUCTION_ROOTS:
        if not root.exists():
            continue
        files.extend(
            path
            for path in root.rglob("*.py")
            if path.is_file() and "__pycache__" not in path.parts
        )
    return files


def _reads_process_env(path: Path) -> bool:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Attribute)
            and node.attr in _ENV_ATTRS
            and isinstance(node.value, ast.Name)
            and node.value.id == "os"
        ):
            return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getenv":
            return True
    return False


def test_secret_absent_from_prompt_log_and_source(caplog: pytest.LogCaptureFixture) -> None:
    secret = f"fixture-{uuid.uuid4().hex}"
    provider: SecretProvider = EnvSecretProvider({"ACQUISITION_FIXTURE_SECRET": secret})
    retrieved = provider.get_secret("ACQUISITION_FIXTURE_SECRET")
    assert retrieved == secret
    assert provider.get_secret("missing-secret") is None

    prompt = render_research_prompt(
        untrusted_content=f"<html><p>Acme page mentions {retrieved}</p></html>",
        campaign_id="auda-chile-21719",
        secrets=[retrieved],
    )
    assert retrieved not in prompt
    assert REDACTED_PLACEHOLDER in prompt

    engine = PolicyEngine.from_campaign("auda-chile-21719")
    with caplog.at_level(logging.INFO, logger="acquisition.policy"):
        engine.evaluate(
            ExternalAction.SEND_EMAIL,
            untrusted_content=f"untrusted blob {retrieved}",
            secrets=[retrieved],
        )
    assert retrieved not in caplog.text
    assert REDACTED_PLACEHOLDER in caplog.text

    for path in _iter_production_python():
        assert secret not in path.read_text(encoding="utf-8")
    campaign_yaml = REPO_ROOT / "configs" / "campaigns" / "auda-chile-21719.yaml"
    assert secret not in campaign_yaml.read_text(encoding="utf-8")


def test_env_secret_provider_reads_process_env(monkeypatch: pytest.MonkeyPatch) -> None:
    name = "ACQUISITION_FIXTURE_SECRET"
    value = f"fixture-{uuid.uuid4().hex}"
    monkeypatch.setenv(name, value)
    provider = EnvSecretProvider()
    assert provider.get_secret(name) == value
    assert provider.get_secret("ACQUISITION_MISSING_SECRET") is None


def test_env_secret_reads_only_via_secret_provider() -> None:
    offenders: list[Path] = []
    for path in _iter_production_python():
        if path.resolve() == SECRET_ADAPTER:
            continue
        if _reads_process_env(path):
            offenders.append(path)
    assert offenders == []
    assert _reads_process_env(SECRET_ADAPTER)
    assert isinstance(EnvSecretProvider(), SecretProvider)
