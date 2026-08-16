"""SecretProvider port, env adapter, and redaction helper."""

from __future__ import annotations

import os
from typing import Iterable, Mapping, Protocol, runtime_checkable

REDACTED_PLACEHOLDER = "[REDACTED]"


@runtime_checkable
class SecretProvider(Protocol):
    """Sole path for env-secret reads. Callers must not log or prompt values."""

    def get_secret(self, name: str) -> str | None:
        """Return the named secret, or None if it is not present."""


class EnvSecretProvider:
    """Read secrets from a mapping; process env is the production source."""

    def __init__(self, environ: Mapping[str, str] | None = None) -> None:
        self._environ: Mapping[str, str] = os.environ if environ is None else environ

    def get_secret(self, name: str) -> str | None:
        return self._environ.get(name)


def redact_secrets(text: str, secrets: Iterable[str] = ()) -> str:
    """Replace known secret values so they never appear in prompts or ordinary logs."""

    redacted = text
    for secret in sorted((value for value in secrets if value), key=len, reverse=True):
        redacted = redacted.replace(secret, REDACTED_PLACEHOLDER)
    return redacted
