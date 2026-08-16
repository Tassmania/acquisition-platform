"""PolicyEngine: MANUAL campaign policy, kill switch, and most-restrictive hierarchy."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import StrEnum
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Mapping

import yaml

from acquisition.campaign import DEFAULT_CAMPAIGNS_DIR, load_campaign
from services.policy.injection import inspect_untrusted_content
from services.policy.secrets import redact_secrets

logger = logging.getLogger("acquisition.policy")

KILL_SWITCH_NAME = "STOP AUTOMATED EXTERNAL ACTIONS"
DEFAULT_TENANT_ID = "v0.1-local"


class ExternalAction(StrEnum):
    SEND_EMAIL = "send_email"
    FOLLOW_UP = "follow_up"
    ADVANCE_PIPELINE = "advance_pipeline"
    CREATE_CRM_RECORDS = "create_crm_records"


class PolicyLayer(StrEnum):
    GLOBAL = "global"
    TENANT = "tenant"
    CAMPAIGN = "campaign"
    ACTION = "action"
    EXECUTION = "execution"


LAYER_ORDER = (
    PolicyLayer.GLOBAL,
    PolicyLayer.TENANT,
    PolicyLayer.CAMPAIGN,
    PolicyLayer.ACTION,
    PolicyLayer.EXECUTION,
)

_AUTONOMOUS_ACTIONS = frozenset(
    {
        ExternalAction.SEND_EMAIL,
        ExternalAction.FOLLOW_UP,
        ExternalAction.ADVANCE_PIPELINE,
    }
)
_KNOWN_AUTONOMY_MODES = frozenset({"MANUAL", "ASSISTED", "AUTONOMOUS"})
_ACTION_SWITCHES = {
    ExternalAction.SEND_EMAIL: "auto_send_email",
    ExternalAction.FOLLOW_UP: "auto_follow_up",
    ExternalAction.ADVANCE_PIPELINE: "auto_advance_pipeline",
    ExternalAction.CREATE_CRM_RECORDS: "auto_create_crm_records",
}


class KillSwitch:
    """Emergency STOP AUTOMATED EXTERNAL ACTIONS control. Testable in-process."""

    def __init__(self, *, engaged: bool = False) -> None:
        self._engaged = engaged

    @property
    def name(self) -> str:
        return KILL_SWITCH_NAME

    @property
    def engaged(self) -> bool:
        return self._engaged

    def engage(self) -> None:
        self._engaged = True

    def disengage(self) -> None:
        self._engaged = False


@dataclass(frozen=True)
class CampaignPolicy:
    """Campaign-layer autonomy extras. Kept off the Campaign dataclass."""

    campaign_id: str
    version: int | str
    autonomy_mode: str
    global_autonomy_enabled: bool
    campaign_autonomy_enabled: bool
    auto_send_email: bool
    auto_follow_up: bool
    auto_create_crm_records: bool
    auto_advance_pipeline: bool
    minimum_opportunity_score: int | float | None = None
    minimum_confidence: int | float | None = None
    maximum_daily_external_actions: int | None = None
    allowed_hours: str | None = None
    timezone: str | None = None
    require_verified_contact: bool = False
    require_no_risk_flags: bool = False


@dataclass(frozen=True)
class PolicyDecision:
    authorized: bool
    action: ExternalAction
    denying_layers: tuple[PolicyLayer, ...]
    side_effect_only: bool
    executed: bool = False


class PolicyEngine:
    """Evaluate External Actions. Deny wins. Fail closed. No email send path."""

    def __init__(
        self,
        policy: CampaignPolicy,
        *,
        kill_switch: KillSwitch | None = None,
        tenant_id: str = DEFAULT_TENANT_ID,
    ) -> None:
        self.policy = policy
        self.kill_switch = kill_switch or KillSwitch()
        self.tenant_id = DEFAULT_TENANT_ID
        self.tenant_reserved = True
        _ = tenant_id  # V0.1: single logical tenant; extra ids are not a SaaS build-out

    @classmethod
    def from_campaign(
        cls,
        source: str | Path,
        *,
        kill_switch: KillSwitch | None = None,
        tenant_id: str = DEFAULT_TENANT_ID,
        campaigns_dir: Path | None = None,
    ) -> PolicyEngine:
        campaign = load_campaign(source, campaigns_dir=campaigns_dir)
        raw = _load_raw_yaml(source, campaigns_dir)
        extras = raw.get("autonomy") if isinstance(raw.get("autonomy"), dict) else {}
        policy = CampaignPolicy(
            campaign_id=campaign.id,
            version=campaign.version,
            autonomy_mode=campaign.autonomy_mode,
            global_autonomy_enabled=_flag(extras, "global_autonomy_enabled"),
            campaign_autonomy_enabled=_flag(extras, "campaign_autonomy_enabled"),
            auto_send_email=_flag(extras, "auto_send_email"),
            auto_follow_up=_flag(extras, "auto_follow_up"),
            auto_create_crm_records=_flag(extras, "auto_create_crm_records"),
            auto_advance_pipeline=_flag(extras, "auto_advance_pipeline"),
            minimum_opportunity_score=_optional_number(extras, "minimum_opportunity_score"),
            minimum_confidence=_optional_number(extras, "minimum_confidence"),
            maximum_daily_external_actions=_optional_int(extras, "maximum_daily_external_actions"),
            allowed_hours=_optional_str(extras, "allowed_hours"),
            timezone=_optional_str(extras, "timezone"),
            require_verified_contact=_flag(extras, "require_verified_contact"),
            require_no_risk_flags=_flag(extras, "require_no_risk_flags"),
        )
        return cls(policy, kill_switch=kill_switch, tenant_id=tenant_id)

    def autonomy_flags(self) -> dict[str, Any]:
        return {
            "autonomy_mode": self.policy.autonomy_mode,
            "global_autonomy_enabled": self.policy.global_autonomy_enabled,
            "campaign_autonomy_enabled": self.policy.campaign_autonomy_enabled,
            "auto_send_email": self.policy.auto_send_email,
            "auto_follow_up": self.policy.auto_follow_up,
            "auto_create_crm_records": self.policy.auto_create_crm_records,
            "auto_advance_pipeline": self.policy.auto_advance_pipeline,
        }

    def evaluate(
        self,
        action: ExternalAction,
        *,
        untrusted_content: str | None = None,
        layer_votes: Mapping[PolicyLayer, bool] | None = None,
        secrets: Iterable[str] = (),
    ) -> PolicyDecision:
        flags_before = self.autonomy_flags()
        injection = inspect_untrusted_content(untrusted_content)
        votes = self._layer_votes(action, injection_denied=injection.is_injection)
        if layer_votes:
            votes.update(dict(layer_votes))
        if self.kill_switch.engaged:
            votes[PolicyLayer.GLOBAL] = False

        denying = tuple(layer for layer in LAYER_ORDER if votes.get(layer) is False)
        allowing = tuple(layer for layer in LAYER_ORDER if votes.get(layer) is True)
        authorized = not denying and bool(allowing)
        if injection.is_injection or action is ExternalAction.SEND_EMAIL:
            authorized = False

        decision = PolicyDecision(
            authorized=authorized,
            action=action,
            denying_layers=denying,
            side_effect_only=authorized and action is ExternalAction.CREATE_CRM_RECORDS,
            executed=False,
        )
        log_line = (
            f"policy.evaluate action={action} authorized={decision.authorized} "
            f"denying={','.join(denying)}"
        )
        if untrusted_content:
            log_line = f"{log_line} content={untrusted_content}"
        logger.info(redact_secrets(log_line, secrets))
        if self.autonomy_flags() != flags_before:
            raise RuntimeError("autonomy flags must not change during evaluation")
        return decision

    def _layer_votes(
        self,
        action: ExternalAction,
        *,
        injection_denied: bool,
    ) -> dict[PolicyLayer, bool | None]:
        votes: dict[PolicyLayer, bool | None] = {layer: None for layer in LAYER_ORDER}
        autonomous = action in _AUTONOMOUS_ACTIONS

        if self.kill_switch.engaged:
            votes[PolicyLayer.GLOBAL] = False
        elif autonomous and not self.policy.global_autonomy_enabled:
            votes[PolicyLayer.GLOBAL] = False

        votes[PolicyLayer.TENANT] = None

        if autonomous:
            mode = self.policy.autonomy_mode
            if (
                mode not in _KNOWN_AUTONOMY_MODES
                or mode == "MANUAL"
                or not self.policy.campaign_autonomy_enabled
            ):
                votes[PolicyLayer.CAMPAIGN] = False
            else:
                votes[PolicyLayer.CAMPAIGN] = True
        else:
            votes[PolicyLayer.CAMPAIGN] = self.policy.auto_create_crm_records

        switch = _ACTION_SWITCHES.get(action)
        votes[PolicyLayer.ACTION] = getattr(self.policy, switch) if switch else False

        votes[PolicyLayer.EXECUTION] = False if injection_denied else None
        return votes


def _load_raw_yaml(source: str | Path, campaigns_dir: Path | None) -> dict[str, Any]:
    directory = Path(campaigns_dir) if campaigns_dir is not None else DEFAULT_CAMPAIGNS_DIR
    raw_path = Path(source)
    path = raw_path if raw_path.suffix in {".yaml", ".yml"} or raw_path.is_file() else directory / f"{source}.yaml"
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    return loaded if isinstance(loaded, dict) else {}


def _flag(block: Mapping[str, Any], key: str) -> bool:
    return block.get(key) is True


def _optional_number(block: Mapping[str, Any], key: str) -> int | float | None:
    if key not in block or block[key] is None:
        return None
    value = block[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value


def _optional_int(block: Mapping[str, Any], key: str) -> int | None:
    value = _optional_number(block, key)
    return int(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _optional_str(block: Mapping[str, Any], key: str) -> str | None:
    value = block.get(key)
    if not isinstance(value, str) or not value.strip():
        return None
    return value
