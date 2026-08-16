"""Typed assess-path errors. Unknown campaign stays CampaignLoadError."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from packages.domain import Assessment, ExecutionTrace


class DomainValidationError(ValueError):
    """Empty or unparseable domain. Nothing is persisted."""


class TransitionError(ValueError):
    """Lifecycle request rejected. State is unchanged; rejected trace may exist."""

    def __init__(
        self,
        message: str,
        *,
        assessment: Assessment | None = None,
        trace: ExecutionTrace | None = None,
    ) -> None:
        super().__init__(message)
        self.assessment = assessment
        self.trace = trace
