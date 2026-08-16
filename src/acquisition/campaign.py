"""Load and version-guard Campaign YAML (V0.1A subset)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CAMPAIGNS_DIR = Path(__file__).resolve().parents[2] / "configs" / "campaigns"
SIDECAR_NAME = "campaign-fingerprints.json"
REQUIRED_AUTONOMY_MODE = "MANUAL"
MESSAGING_POLICY_MARKER = "no-unsupported-legal-claims"

_REQUIRED_TOP_LEVEL = (
    "id",
    "version",
    "geography",
    "language",
    "autonomy_mode",
    "scoring_profile",
    "qualification_threshold",
    "target_personas",
    "outreach",
)


class CampaignLoadError(Exception):
    """Field-level Campaign load failure. No Assessment is created."""

    def __init__(self, field: str, message: str) -> None:
        self.field = field
        super().__init__(f"{field}: {message}")


@dataclass(frozen=True)
class ScoringProfile:
    id: str | None = None
    version: int | str | None = None
    weights: dict[str, Any] | None = None


@dataclass(frozen=True)
class Outreach:
    language: str
    messaging_policy_ref: str


@dataclass(frozen=True)
class Campaign:
    id: str
    version: int | str
    geography: str
    language: str
    autonomy_mode: str
    scoring_profile: ScoringProfile
    qualification_threshold: int | float
    target_personas: tuple[str, ...]
    outreach: Outreach
    discovery_sources: tuple[str, ...] = ()
    minimum_assessment_confidence: int | float | None = None

    @property
    def confidence_is_display_only(self) -> bool:
        return self.minimum_assessment_confidence is None


def load_campaign(
    source: str | Path,
    *,
    campaigns_dir: Path | None = None,
) -> Campaign:
    """Load a Campaign from a YAML path or campaign id. Unknown extra fields are ignored."""

    campaigns_dir = Path(campaigns_dir) if campaigns_dir is not None else DEFAULT_CAMPAIGNS_DIR
    path = _resolve_source(source, campaigns_dir)
    if not path.is_file():
        raise CampaignLoadError("id", f"campaign file not found: {path}")

    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise CampaignLoadError("id", f"invalid YAML: {exc}") from exc

    if not isinstance(raw, dict):
        raise CampaignLoadError("id", "campaign YAML must be a mapping")

    campaign = _parse_campaign(raw)
    _enforce_version_guard(campaign, path.parent / SIDECAR_NAME)
    return campaign


def _resolve_source(source: str | Path, campaigns_dir: Path) -> Path:
    raw = Path(source)
    if raw.suffix in {".yaml", ".yml"} or raw.is_file():
        return raw
    return campaigns_dir / f"{source}.yaml"


def _parse_campaign(raw: dict[str, Any]) -> Campaign:
    for field in _REQUIRED_TOP_LEVEL:
        _require_present(raw, field)

    campaign_id = _require_non_empty_string(raw, "id")
    version = raw["version"]
    if version is None or (isinstance(version, str) and not version.strip()):
        raise CampaignLoadError("version", "required field is missing")

    geography = _require_non_empty_string(raw, "geography")
    language = _require_non_empty_string(raw, "language")
    autonomy_mode = _require_non_empty_string(raw, "autonomy_mode")
    if autonomy_mode != REQUIRED_AUTONOMY_MODE:
        raise CampaignLoadError("autonomy_mode", f"must be {REQUIRED_AUTONOMY_MODE}")

    scoring_profile = _parse_scoring_profile(raw["scoring_profile"])
    qualification_threshold = raw["qualification_threshold"]
    if not isinstance(qualification_threshold, (int, float)) or isinstance(
        qualification_threshold, bool
    ):
        raise CampaignLoadError("qualification_threshold", "must be a number")

    target_personas = _parse_target_personas(raw["target_personas"])
    outreach = _parse_outreach(raw["outreach"])
    discovery_sources = _parse_discovery_sources(raw.get("discovery_sources"))
    confidence = raw.get("minimum_assessment_confidence")
    if confidence is not None and (
        not isinstance(confidence, (int, float)) or isinstance(confidence, bool)
    ):
        raise CampaignLoadError("minimum_assessment_confidence", "must be a number when set")

    return Campaign(
        id=campaign_id,
        version=version,
        geography=geography,
        language=language,
        autonomy_mode=autonomy_mode,
        scoring_profile=scoring_profile,
        qualification_threshold=qualification_threshold,
        target_personas=target_personas,
        outreach=outreach,
        discovery_sources=discovery_sources,
        minimum_assessment_confidence=confidence,
    )


def _require_present(raw: dict[str, Any], field: str) -> None:
    if field not in raw or raw[field] is None:
        raise CampaignLoadError(field, "required field is missing")


def _require_non_empty_string(raw: dict[str, Any], field: str) -> str:
    value = raw[field]
    if not isinstance(value, str) or not value.strip():
        raise CampaignLoadError(field, "required field is missing")
    return value


def _parse_scoring_profile(value: Any) -> ScoringProfile:
    if not isinstance(value, dict):
        raise CampaignLoadError("scoring_profile", "must be a mapping")

    profile_id = value.get("id")
    profile_version = value.get("version")
    weights = value.get("weights")
    has_id_version = (
        isinstance(profile_id, str)
        and bool(profile_id.strip())
        and profile_version is not None
        and not (isinstance(profile_version, str) and not profile_version.strip())
    )
    has_inline_weights = isinstance(weights, dict) and bool(weights)
    if not has_id_version and not has_inline_weights:
        raise CampaignLoadError(
            "scoring_profile",
            "requires id+version or inline weights",
        )
    return ScoringProfile(
        id=profile_id if isinstance(profile_id, str) else None,
        version=profile_version if has_id_version or profile_version is not None else None,
        weights=dict(weights) if has_inline_weights else None,
    )


def _parse_target_personas(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list) or not value:
        raise CampaignLoadError("target_personas", "required field is missing")
    personas: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise CampaignLoadError("target_personas", "required field is missing")
        personas.append(item)
    return tuple(personas)


def _parse_outreach(value: Any) -> Outreach:
    if not isinstance(value, dict):
        raise CampaignLoadError("outreach", "must be a mapping")
    if "language" not in value or value["language"] is None:
        raise CampaignLoadError("outreach.language", "required field is missing")
    language = value["language"]
    if not isinstance(language, str) or not language.strip():
        raise CampaignLoadError("outreach.language", "required field is missing")
    if "messaging_policy_ref" not in value or value["messaging_policy_ref"] is None:
        raise CampaignLoadError("outreach.messaging_policy_ref", "required field is missing")
    policy_ref = value["messaging_policy_ref"]
    if not isinstance(policy_ref, str) or not policy_ref.strip():
        raise CampaignLoadError("outreach.messaging_policy_ref", "required field is missing")
    if MESSAGING_POLICY_MARKER not in policy_ref:
        raise CampaignLoadError(
            "outreach.messaging_policy_ref",
            f"must name {MESSAGING_POLICY_MARKER}",
        )
    return Outreach(language=language, messaging_policy_ref=policy_ref)


def _parse_discovery_sources(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise CampaignLoadError("discovery_sources", "must be a list when set")
    sources: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise CampaignLoadError("discovery_sources", "must be a list of strings")
        sources.append(item)
    return tuple(sources)


def _fingerprint(campaign: Campaign) -> str:
    profile: dict[str, Any] = {}
    if campaign.scoring_profile.id is not None:
        profile["id"] = campaign.scoring_profile.id
    if campaign.scoring_profile.version is not None:
        profile["version"] = campaign.scoring_profile.version
    if campaign.scoring_profile.weights is not None:
        profile["weights"] = campaign.scoring_profile.weights
    payload = {
        "qualification_threshold": campaign.qualification_threshold,
        "scoring_profile": profile,
        "target_personas": list(campaign.target_personas),
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _enforce_version_guard(campaign: Campaign, sidecar_path: Path) -> None:
    store = _read_sidecar(sidecar_path)
    accepted = store.get(campaign.id, {}).get(str(campaign.version))
    digest = _fingerprint(campaign)
    if accepted is None:
        store.setdefault(campaign.id, {})[str(campaign.version)] = digest
        _write_sidecar(sidecar_path, store)
        return
    if accepted != digest:
        raise CampaignLoadError(
            "version",
            "semantic change to scoring_profile, target_personas, or "
            "qualification_threshold requires a new version",
        )


def _read_sidecar(path: Path) -> dict[str, dict[str, str]]:
    if not path.is_file():
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CampaignLoadError("version", f"campaign fingerprint sidecar is unreadable: {exc}") from exc
    if not isinstance(loaded, dict):
        raise CampaignLoadError("version", "campaign fingerprint sidecar must be a mapping")
    store: dict[str, dict[str, str]] = {}
    for campaign_id, versions in loaded.items():
        if not isinstance(campaign_id, str) or not isinstance(versions, dict):
            raise CampaignLoadError("version", "campaign fingerprint sidecar is malformed")
        store[campaign_id] = {str(version): str(digest) for version, digest in versions.items()}
    return store


def _write_sidecar(path: Path, store: dict[str, dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(store, indent=2, sort_keys=True) + "\n"
    tmp_path = path.with_name(f"{path.name}.tmp")
    tmp_path.write_text(serialized, encoding="utf-8")
    tmp_path.replace(path)
