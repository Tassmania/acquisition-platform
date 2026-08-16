"""Compose the ApplicationService. Postgres when DATABASE_URL / Compose is present."""

from __future__ import annotations

from urllib.parse import quote

from services.assessment.memory import InMemoryAssessmentRepository
from services.assessment.outbox import OutboxClaimer, build_outbox_claimer
from services.assessment.postgres import PostgresAssessmentRepository
from services.assessment.repository import AssessmentRepository
from services.assessment.service import AssessmentApplicationService
from services.policy.secrets import EnvSecretProvider, SecretProvider


def _secret_text(secrets: SecretProvider, name: str) -> str | None:
    value = secrets.get_secret(name)
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def build_repository(secrets: SecretProvider | None = None) -> AssessmentRepository:
    provider = secrets if secrets is not None else EnvSecretProvider()
    database_url = _secret_text(provider, "DATABASE_URL")
    if not database_url:
        database_url = _compose_database_url(provider)
    if database_url:
        return PostgresAssessmentRepository(database_url)
    return InMemoryAssessmentRepository()


def build_assessment_service(
    *,
    repository: AssessmentRepository | None = None,
    secrets: SecretProvider | None = None,
) -> AssessmentApplicationService:
    return AssessmentApplicationService(
        repository if repository is not None else build_repository(secrets)
    )


def build_claimer(secrets: SecretProvider | None = None) -> OutboxClaimer:
    return build_outbox_claimer(build_repository(secrets))


def _compose_database_url(secrets: SecretProvider) -> str | None:
    host = _secret_text(secrets, "POSTGRES_HOST")
    if not host:
        return None
    user = secrets.get_secret("POSTGRES_USER") or "acquisition"
    password = secrets.get_secret("POSTGRES_PASSWORD") or "acquisition"
    port = secrets.get_secret("POSTGRES_PORT") or "5432"
    name = secrets.get_secret("POSTGRES_DB") or "acquisition"
    return (
        f"postgresql://{quote(user, safe='')}:{quote(password, safe='')}@{host}:{port}/{name}"
    )
