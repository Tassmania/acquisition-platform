"""Typed assess-path errors. Unknown campaign stays CampaignLoadError."""


class DomainValidationError(ValueError):
    """Empty or unparseable domain. Nothing is persisted."""
