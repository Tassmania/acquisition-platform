"""Campaign YAML loader I/O matrix for Story 1.3."""

from __future__ import annotations

import copy
import dataclasses
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from acquisition.campaign import (
    DEFAULT_CAMPAIGNS_DIR,
    SIDECAR_NAME,
    Campaign,
    CampaignLoadError,
    load_campaign,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = REPO_ROOT / "src"
AUDA_CHILE_PATH = DEFAULT_CAMPAIGNS_DIR / "auda-chile-21719.yaml"

REQUIRED_FIELDS = (
    "id",
    "version",
    "geography",
    "language",
    "autonomy_mode",
    "scoring_profile",
    "qualification_threshold",
    "target_personas",
    "outreach.language",
    "outreach.messaging_policy_ref",
)


def _valid_campaign() -> dict[str, Any]:
    return {
        "id": "auda-chile-21719",
        "version": 1,
        "geography": "CL",
        "language": "es",
        "autonomy_mode": "MANUAL",
        "scoring_profile": {"id": "auda-chile-21719-sp", "version": 1},
        "qualification_threshold": 75,
        "target_personas": ["legal", "privacy", "compliance"],
        "outreach": {
            "language": "es",
            "messaging_policy_ref": "policies/auda-chile-no-unsupported-legal-claims",
        },
        "discovery_sources": [],
        "product": "auda",
        "name": "Auda Chile Law 21.719",
        "autonomy": {"global_autonomy_enabled": False},
    }


def _write_campaign(directory: Path, data: dict[str, Any], name: str = "campaign.yaml") -> Path:
    path = directory / name
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return path


def _drop_field(data: dict[str, Any], field: str) -> dict[str, Any]:
    payload = copy.deepcopy(data)
    if "." not in field:
        payload.pop(field, None)
        return payload
    parent_key, child_key = field.split(".", 1)
    parent = payload.get(parent_key)
    if isinstance(parent, dict):
        parent.pop(child_key, None)
    return payload


def test_happy_load_auda_chile() -> None:
    campaign = load_campaign("auda-chile-21719")
    assert campaign.id == "auda-chile-21719"
    assert campaign.version == 1
    assert campaign.autonomy_mode == "MANUAL"
    assert campaign.geography == "CL"
    assert campaign.language == "es"
    assert campaign.qualification_threshold == 75
    assert campaign.outreach.language == "es"
    assert "no-unsupported-legal-claims" in campaign.outreach.messaging_policy_ref
    field_names = {item.name for item in dataclasses.fields(campaign)}
    assert "product" not in field_names
    assert "name" not in field_names
    assert "autonomy" not in field_names


def test_optional_confidence_unset_is_display_only() -> None:
    campaign = load_campaign(AUDA_CHILE_PATH)
    raw = yaml.safe_load(AUDA_CHILE_PATH.read_text(encoding="utf-8"))
    assert "minimum_assessment_confidence" not in raw
    assert campaign.minimum_assessment_confidence is None
    assert campaign.confidence_is_display_only is True
    assert campaign.minimum_assessment_confidence != 70


def test_empty_discovery_sources_allowed(tmp_path: Path) -> None:
    empty_list = _valid_campaign()
    empty_list["discovery_sources"] = []
    omitted = _valid_campaign()
    omitted.pop("discovery_sources")

    listed = load_campaign(_write_campaign(tmp_path, empty_list, "empty.yaml"))
    omitted_loaded = load_campaign(_write_campaign(tmp_path, omitted, "omitted.yaml"))

    assert listed.discovery_sources == ()
    assert omitted_loaded.discovery_sources == ()


def test_unknown_extras_are_ignored(tmp_path: Path) -> None:
    data = _valid_campaign()
    data["product"] = "auda"
    data["name"] = "extra name"
    data["autonomy"] = {"auto_send_email": False}
    campaign = load_campaign(_write_campaign(tmp_path, data))
    assert campaign.id == "auda-chile-21719"
    assert not hasattr(campaign, "product")
    assert not hasattr(campaign, "name")
    assert not hasattr(campaign, "autonomy")


@pytest.mark.parametrize("field", REQUIRED_FIELDS)
def test_missing_required_field_is_field_level_error(tmp_path: Path, field: str) -> None:
    path = _write_campaign(tmp_path, _drop_field(_valid_campaign(), field))
    with pytest.raises(CampaignLoadError) as excinfo:
        load_campaign(path)
    assert excinfo.value.field == field
    assert not hasattr(sys.modules["acquisition.campaign"], "Assessment")
    assert list(tmp_path.glob("*assessment*")) == []
    assert list(tmp_path.glob("*Assessment*")) == []


def test_same_version_semantic_edit_is_rejected(tmp_path: Path) -> None:
    original = _valid_campaign()
    path = _write_campaign(tmp_path, original)
    first = load_campaign(path)
    sidecar = tmp_path / SIDECAR_NAME
    accepted = json.loads(sidecar.read_text(encoding="utf-8"))
    digest_before = accepted[first.id][str(first.version)]
    edited = _valid_campaign()
    edited["qualification_threshold"] = 80
    _write_campaign(tmp_path, edited)
    with pytest.raises(CampaignLoadError) as excinfo:
        load_campaign(path)
    assert excinfo.value.field == "version"
    assert first.id == "auda-chile-21719"
    assert first.version == 1
    digest_after = json.loads(sidecar.read_text(encoding="utf-8"))[first.id][str(first.version)]
    assert digest_after == digest_before
    _write_campaign(tmp_path, original)
    reloaded = load_campaign(path)
    assert reloaded.id == first.id
    assert reloaded.version == first.version
    assert reloaded.qualification_threshold == original["qualification_threshold"]


@pytest.mark.parametrize(
    "mutate",
    [
        lambda data: data.update(qualification_threshold=10),
        lambda data: data.update(target_personas=["legal"]),
        lambda data: data.update(scoring_profile={"id": "auda-chile-21719-sp", "version": 2}),
    ],
    ids=("threshold", "personas", "scoring_profile"),
)
def test_same_version_fingerprint_fields_are_guarded(tmp_path: Path, mutate: Any) -> None:
    path = _write_campaign(tmp_path, _valid_campaign())
    load_campaign(path)
    edited = _valid_campaign()
    mutate(edited)
    _write_campaign(tmp_path, edited)
    with pytest.raises(CampaignLoadError) as excinfo:
        load_campaign(path)
    assert excinfo.value.field == "version"


def test_same_version_identical_load_succeeds() -> None:
    first = load_campaign("auda-chile-21719")
    second = load_campaign(AUDA_CHILE_PATH)
    assert first.id == second.id == "auda-chile-21719"
    assert first.version == second.version


def test_restart_then_semantic_edit_uses_sidecar(tmp_path: Path) -> None:
    path = _write_campaign(tmp_path, _valid_campaign())
    env = {**os.environ, "PYTHONPATH": str(SRC_DIR), "CAMPAIGN_PATH": str(path)}
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            "import os; from acquisition.campaign import load_campaign; "
            "load_campaign(os.environ['CAMPAIGN_PATH'])",
        ],
        check=False,
        capture_output=True,
        text=True,
        env=env,
        timeout=20,
    )
    assert completed.returncode == 0, completed.stderr
    sidecar = tmp_path / SIDECAR_NAME
    assert sidecar.is_file()
    assert "password" not in sidecar.read_text(encoding="utf-8").lower()
    assert "secret" not in sidecar.read_text(encoding="utf-8").lower()

    edited = _valid_campaign()
    edited["target_personas"] = ["legal", "ciso"]
    _write_campaign(tmp_path, edited)
    with pytest.raises(CampaignLoadError) as excinfo:
        load_campaign(path)
    assert excinfo.value.field == "version"


def test_inline_scoring_profile_weights_are_accepted(tmp_path: Path) -> None:
    data = _valid_campaign()
    data["id"] = "inline-weights"
    data["scoring_profile"] = {"weights": {"evidence_strength": 0.6, "freshness": 0.4}}
    campaign = load_campaign(_write_campaign(tmp_path, data))
    assert campaign.scoring_profile.weights == {"evidence_strength": 0.6, "freshness": 0.4}
    assert campaign.id == "inline-weights"
    assert campaign.version == 1


def test_same_version_inline_weight_edit_is_rejected(tmp_path: Path) -> None:
    data = _valid_campaign()
    data["id"] = "inline-weights"
    data["scoring_profile"] = {"weights": {"evidence_strength": 0.6, "freshness": 0.4}}
    path = _write_campaign(tmp_path, data)
    load_campaign(path)
    data["scoring_profile"] = {"weights": {"evidence_strength": 0.1, "freshness": 0.9}}
    _write_campaign(tmp_path, data)
    with pytest.raises(CampaignLoadError) as excinfo:
        load_campaign(path)
    assert excinfo.value.field == "version"


def test_new_version_allows_semantic_change(tmp_path: Path) -> None:
    original = _valid_campaign()
    path = _write_campaign(tmp_path, original)
    first = load_campaign(path)
    bumped = _valid_campaign()
    bumped["version"] = 2
    bumped["qualification_threshold"] = 80
    _write_campaign(tmp_path, bumped)
    second = load_campaign(path)
    assert first.version == 1
    assert second.id == first.id
    assert second.version == 2
    assert second.qualification_threshold == 80


def test_loaded_campaign_exposes_id_and_version_for_attribution() -> None:
    campaign = load_campaign("auda-chile-21719")
    assert isinstance(campaign, Campaign)
    assert campaign.id == "auda-chile-21719"
    assert campaign.version == 1


def test_no_assessment_schema_or_admin_ui() -> None:
    assert not (REPO_ROOT / "apps" / "campaign-admin").exists()
    domain = REPO_ROOT / "packages" / "domain"
    assert list(domain.glob("*assessment*")) == []
    assert list(domain.glob("*Assessment*")) == []
    assert list(domain.glob("*company*")) == []
