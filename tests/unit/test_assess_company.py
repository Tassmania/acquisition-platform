"""I/O matrix for Story 2.1: start an Assessment from a domain."""

from __future__ import annotations

import ast
import importlib.util
from difflib import SequenceMatcher
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from acquisition.campaign import CampaignLoadError
from acquisition.cli import main
from packages.domain import Company, CompanyIdentifier, LifecycleState
from services.assessment import (
    AssessmentApplicationService,
    DomainValidationError,
    InMemoryAssessmentRepository,
    PostgresAssessmentRepository,
    build_repository,
)
from services.assessment.identity import IDENTITY_MATCH_THRESHOLD, normalize_domain
from services.policy.engine import DEFAULT_TENANT_ID
from services.policy.secrets import EnvSecretProvider

REPO_ROOT = Path(__file__).resolve().parents[2]
INIT_DIR = REPO_ROOT / "infra" / "docker" / "init"
CAMPAIGN_ID = "auda-chile-21719"


def _service(repo: InMemoryAssessmentRepository | None = None) -> AssessmentApplicationService:
    return AssessmentApplicationService(repo or InMemoryAssessmentRepository())


def _load_control_api():
    spec = importlib.util.spec_from_file_location(
        "control_api_main",
        REPO_ROOT / "apps" / "control-api" / "main.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class _QueryResult:
    def __init__(self, row=None, rows=None) -> None:
        self._row = row
        self._rows = list(rows or [])

    def fetchone(self):
        return self._row

    def fetchall(self):
        return self._rows


class RecordingConnection:
    def __init__(self) -> None:
        self.statements: list[str] = []

    def execute(self, sql: str, params=None) -> _QueryResult:
        self.statements.append(sql)
        return _QueryResult()

    def commit(self) -> None:
        return None


class StatefulConnection:
    """In-process stand-in for Postgres: persist then re-read. No live DB."""

    def __init__(self) -> None:
        self.statements: list[str] = []
        self.companies: dict[str, tuple[str, str, str]] = {}
        self.by_domain: dict[tuple[str, str], str] = {}
        self.identifiers: list[tuple[str, str, str, str | None]] = []
        self.assessments: dict[str, tuple] = {}

    def execute(self, sql: str, params=None) -> _QueryResult:
        self.statements.append(sql)
        text = " ".join(sql.split()).lower()
        values = tuple(params or ())
        if text.startswith("create"):
            return _QueryResult()
        if text.startswith("insert into companies"):
            company_id, tenant_id, domain = values[0], values[1], values[2]
            self.companies[company_id] = (company_id, tenant_id, domain)
            self.by_domain[(tenant_id, domain)] = company_id
            return _QueryResult()
        if text.startswith("insert into company_identifiers"):
            self.identifiers.append((values[0], values[1], values[2], values[3]))
            return _QueryResult()
        if text.startswith("insert into assessments"):
            self.assessments[values[0]] = values
            return _QueryResult()
        if "from company_identifiers" in text:
            rows = [
                (item[1], item[2], item[3])
                for item in self.identifiers
                if item[0] == values[0]
            ]
            return _QueryResult(rows=rows)
        if "from assessments" in text and "where id" in text:
            return _QueryResult(row=self.assessments.get(values[0]))
        if "from assessments" in text and "where company_id" in text:
            rows = [row for row in self.assessments.values() if row[2] == values[0]]
            return _QueryResult(rows=rows)
        if "from companies" in text and "where tenant_id" in text and "primary_domain" in text.split("where", 1)[-1]:
            company_id = self.by_domain.get((values[0], values[1]))
            row = self.companies.get(company_id) if company_id else None
            return _QueryResult(row=row)
        if "from companies" in text and "where tenant_id" in text:
            rows = [row for row in self.companies.values() if row[1] == values[0]]
            return _QueryResult(rows=rows)
        if "from companies" in text and "where id" in text:
            row = self.companies.get(values[0])
            return _QueryResult(row=(row[0],) if row else None)
        return _QueryResult()

    def commit(self) -> None:
        return None


def test_cli_happy_creates_company_and_created_assessment(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = InMemoryAssessmentRepository()
    monkeypatch.setattr(
        "acquisition.cli.build_assessment_service",
        lambda: AssessmentApplicationService(repo),
    )
    assert main(["assess", "--domain", "example.cl", "--campaign", CAMPAIGN_ID]) == 0
    output = capsys.readouterr().out
    assert "assessment_id=" in output
    assert "lifecycle_state=RESEARCHING" in output
    assert len(repo.companies) == 1
    company = next(iter(repo.companies.values()))
    assessment = next(iter(repo.assessments.values()))
    assert company.primary_domain == "example.cl"
    assert company.tenant_id == DEFAULT_TENANT_ID == "v0.1-local"
    assert assessment.lifecycle_state == LifecycleState.RESEARCHING
    assert assessment.campaign_id == CAMPAIGN_ID
    assert assessment.campaign_version == 1
    assert assessment.tenant_id == DEFAULT_TENANT_ID
    assert assessment.company_id == company.id
    assert assessment.id in output


def test_api_same_path_as_cli() -> None:
    repo = InMemoryAssessmentRepository()
    service = AssessmentApplicationService(repo)
    cli_result = service.assess_company("example.cl", CAMPAIGN_ID)
    control_api = _load_control_api()
    app = control_api.create_app(service)
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200
        response = client.post(
            "/api/v1/assessments",
            json={"domain": "https://www.example.cl/", "campaign": CAMPAIGN_ID},
        )
    assert response.status_code == 201
    body = response.json()
    assert body["company_id"] == cli_result.company_id
    assert cli_result.lifecycle_state == "CREATED"
    assert body["lifecycle_state"] == "RESEARCHING"
    assert body["assessment_id"] != cli_result.assessment_id
    assert len(repo.assessments) == 2
    assert {row.company_id for row in repo.assessments.values()} == {cli_result.company_id}


def test_reassess_new_assessment_same_company() -> None:
    service = _service()
    first = service.assess_company("example.cl", CAMPAIGN_ID)
    second = service.assess_company("example.cl", CAMPAIGN_ID)
    assert first.company_id == second.company_id
    assert first.assessment_id != second.assessment_id
    assert second.lifecycle_state == "CREATED"
    assert len(service.repository.list_assessments_for_company(first.company_id)) == 2


@pytest.mark.parametrize(
    "alias",
    ("Example.CL", "https://www.example.cl/", "http://www.example.cl:443/path", "example.cl."),
)
def test_domain_aliases_match_same_company(alias: str) -> None:
    service = _service()
    first = service.assess_company("example.cl", CAMPAIGN_ID)
    second = service.assess_company(alias, CAMPAIGN_ID)
    assert normalize_domain(alias) == "example.cl"
    assert second.company_id == first.company_id
    assert second.assessment_id != first.assessment_id


def test_unknown_campaign_persists_nothing() -> None:
    repo = InMemoryAssessmentRepository()
    service = AssessmentApplicationService(repo)
    with pytest.raises(CampaignLoadError):
        service.assess_company("example.cl", "not-a-campaign")
    assert repo.companies == {}
    assert repo.assessments == {}


def test_unknown_campaign_cli_and_api_are_4xx(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = InMemoryAssessmentRepository()
    monkeypatch.setattr(
        "acquisition.cli.build_assessment_service",
        lambda: AssessmentApplicationService(repo),
    )
    assert main(["assess", "--domain", "example.cl", "--campaign", "missing-campaign"]) == 2
    assert "missing-campaign" in capsys.readouterr().err
    assert repo.companies == {}
    control_api = _load_control_api()
    with TestClient(control_api.create_app(AssessmentApplicationService(repo))) as client:
        response = client.post(
            "/api/v1/assessments",
            json={"domain": "example.cl", "campaign": "missing-campaign"},
        )
    assert response.status_code == 400
    assert repo.assessments == {}


@pytest.mark.parametrize("domain", ("", "   ", "https://", "not a domain"))
def test_invalid_domain_persists_nothing(domain: str) -> None:
    repo = InMemoryAssessmentRepository()
    service = AssessmentApplicationService(repo)
    with pytest.raises(DomainValidationError):
        service.assess_company(domain, CAMPAIGN_ID)
    assert repo.companies == {}
    assert repo.assessments == {}


def test_invalid_domain_api_is_4xx() -> None:
    repo = InMemoryAssessmentRepository()
    control_api = _load_control_api()
    with TestClient(control_api.create_app(AssessmentApplicationService(repo))) as client:
        response = client.post(
            "/api/v1/assessments",
            json={"domain": "", "campaign": CAMPAIGN_ID},
        )
    assert response.status_code == 400
    assert repo.companies == {}


def test_registration_id_confidence_pass_matches_company() -> None:
    repo = InMemoryAssessmentRepository()
    existing = Company(
        id="co-rut",
        tenant_id=DEFAULT_TENANT_ID,
        primary_domain="other.cl",
        identifiers=(
            CompanyIdentifier(type="domain", value="other.cl"),
            CompanyIdentifier(type="registration_id", value="76.123.456-7"),
        ),
    )
    repo.save_company(existing)
    result = AssessmentApplicationService(repo).assess_company(
        "new-name.cl",
        CAMPAIGN_ID,
        identifiers=(CompanyIdentifier(type="registration_id", value="76.123.456-7"),),
    )
    assert result.company_id == existing.id
    assert result.company.primary_domain == "other.cl"


def test_confidence_miss_creates_new_company() -> None:
    repo = InMemoryAssessmentRepository()
    existing = Company(
        id="co-old",
        tenant_id=DEFAULT_TENANT_ID,
        primary_domain="known.cl",
        identifiers=(
            CompanyIdentifier(type="domain", value="known.cl"),
            CompanyIdentifier(type="registration_id", value="ABC-11111111"),
        ),
    )
    repo.save_company(existing)
    incoming = CompanyIdentifier(type="registration_id", value="XYZ-99999999")
    assert SequenceMatcher(None, "abc-11111111", "xyz-99999999").ratio() < IDENTITY_MATCH_THRESHOLD
    result = AssessmentApplicationService(repo).assess_company(
        "unknown.cl",
        CAMPAIGN_ID,
        identifiers=(incoming,),
    )
    assert result.company_id != existing.id
    assert result.company.primary_domain == "unknown.cl"
    assert len(repo.companies) == 2


def test_domain_only_miss_does_not_fuzzy_merge() -> None:
    service = _service()
    first = service.assess_company("example.cl", CAMPAIGN_ID)
    second = service.assess_company("totally-different.cl", CAMPAIGN_ID)
    assert first.company_id != second.company_id
    assert len(service.repository.companies) == 2


def test_similar_domains_are_two_companies() -> None:
    left = "acme-industria.cl"
    right = "acme-industrias.cl"
    assert SequenceMatcher(None, left, right).ratio() >= IDENTITY_MATCH_THRESHOLD
    service = _service()
    first = service.assess_company(left, CAMPAIGN_ID)
    second = service.assess_company(right, CAMPAIGN_ID)
    assert first.company_id != second.company_id
    assert len(service.repository.companies) == 2


def test_postgres_adapter_applies_init_sql_then_persist() -> None:
    conn = RecordingConnection()
    repo = PostgresAssessmentRepository(connection=conn, init_dir=INIT_DIR)
    result = AssessmentApplicationService(repo).assess_company("example.cl", CAMPAIGN_ID)
    blob = "\n".join(conn.statements).lower()
    assert "create table if not exists companies" in blob
    assert "create table if not exists assessments" in blob
    assert any("insert into companies" in sql.lower() for sql in conn.statements)
    assert any("insert into assessments" in sql.lower() for sql in conn.statements)
    assert result.lifecycle_state == "CREATED"
    assert result.assessment.opportunity_score is None
    sql_text = (INIT_DIR / "001_company_assessment.sql").read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS companies" in sql_text
    assert "CREATE TABLE IF NOT EXISTS assessments" in sql_text


def test_database_url_selects_postgres_not_memory() -> None:
    postgres = build_repository(EnvSecretProvider({"DATABASE_URL": "postgresql://acquisition@postgres/acquisition"}))
    memory = build_repository(EnvSecretProvider({}))
    assert isinstance(postgres, PostgresAssessmentRepository)
    assert isinstance(memory, InMemoryAssessmentRepository)


def test_compose_postgres_host_selects_postgres() -> None:
    repo = build_repository(EnvSecretProvider({"POSTGRES_HOST": "postgres"}))
    assert isinstance(repo, PostgresAssessmentRepository)


def test_api_registration_id_matches_seeded_company() -> None:
    repo = InMemoryAssessmentRepository()
    existing = Company(
        id="co-rut-api",
        tenant_id=DEFAULT_TENANT_ID,
        primary_domain="other.cl",
        identifiers=(
            CompanyIdentifier(type="domain", value="other.cl"),
            CompanyIdentifier(type="registration_id", value="76.123.456-7"),
        ),
    )
    repo.save_company(existing)
    control_api = _load_control_api()
    with TestClient(control_api.create_app(AssessmentApplicationService(repo))) as client:
        response = client.post(
            "/api/v1/assessments",
            json={
                "domain": "new-name.cl",
                "campaign": CAMPAIGN_ID,
                "registration_id": "76.123.456-7",
            },
        )
    assert response.status_code == 201
    body = response.json()
    assert body["company_id"] == existing.id
    assert body["lifecycle_state"] == "RESEARCHING"
    assert body["assessment_id"]
    stored = repo.get_assessment(body["assessment_id"])
    assert stored is not None
    assert stored.company_id == existing.id
    assert stored.lifecycle_state == "RESEARCHING"


def test_cli_empty_domain_returns_error(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = InMemoryAssessmentRepository()
    monkeypatch.setattr(
        "acquisition.cli.build_assessment_service",
        lambda: AssessmentApplicationService(repo),
    )
    assert main(["assess", "--domain", "", "--campaign", CAMPAIGN_ID]) == 2
    err = capsys.readouterr().err
    assert err.strip()
    assert repo.companies == {}
    assert repo.assessments == {}


def test_postgres_stateful_fake_rereads_same_company() -> None:
    conn = StatefulConnection()
    repo = PostgresAssessmentRepository(connection=conn, init_dir=INIT_DIR)
    service = AssessmentApplicationService(repo)
    first = service.assess_company(
        "example.cl",
        CAMPAIGN_ID,
        identifiers=(CompanyIdentifier(type="registration_id", value="76.123.456-7"),),
    )
    alias = service.assess_company("https://www.example.cl/", CAMPAIGN_ID)
    by_reg = service.assess_company(
        "new-name.cl",
        CAMPAIGN_ID,
        identifiers=(CompanyIdentifier(type="registration_id", value="76.123.456-7"),),
    )
    assert alias.company_id == first.company_id
    assert by_reg.company_id == first.company_id
    assert alias.assessment_id != first.assessment_id
    assert alias.lifecycle_state == "CREATED"
    assert by_reg.lifecycle_state == "CREATED"
    loaded = repo.get_assessment(alias.assessment_id)
    assert loaded is not None
    assert loaded.company_id == first.company_id
    assert loaded.lifecycle_state == "CREATED"
    assert loaded.campaign_version == 1
    assert len(repo.list_assessments_for_company(first.company_id)) == 3


def test_create_app_without_injected_service_uses_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo = InMemoryAssessmentRepository()
    service = AssessmentApplicationService(repo)
    calls = {"count": 0}

    def _factory() -> AssessmentApplicationService:
        calls["count"] += 1
        return service

    control_api = _load_control_api()
    monkeypatch.setattr(control_api, "build_assessment_service", _factory)
    app = control_api.create_app()
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/assessments",
            json={"domain": "example.cl", "campaign": CAMPAIGN_ID},
        )
    assert calls["count"] == 1
    assert response.status_code == 201
    assert response.json()["lifecycle_state"] == "RESEARCHING"
    assert len(repo.assessments) == 1


def test_create_does_not_run_pipeline() -> None:
    result = _service().assess_company("example.cl", CAMPAIGN_ID)
    assessment = result.assessment
    assert assessment.lifecycle_state == "CREATED"
    assert assessment.opportunity_score is None
    assert assessment.assessment_confidence is None
    assert assessment.crm_sync_status is None
    assert assessment.qualification is None
    assert assessment.confidence_formula_version is None
    service_src = (REPO_ROOT / "services" / "assessment" / "service.py").read_text(encoding="utf-8")
    tree = ast.parse(service_src)
    assess_fn = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "assess_company"
    )
    called = {child.attr for child in ast.walk(assess_fn) if isinstance(child, ast.Attribute)}
    called.update(child.id for child in ast.walk(assess_fn) if isinstance(child, ast.Name))
    assert "request_next_step" not in called
    for token in (
        "CrmSyncWorker",
        "crm.sync.requested",
        "research_company",
        "score_assessment",
        "draft_outreach",
        "ApprovalService",
    ):
        assert token not in service_src
    names = {node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)}
    assert "CrmSyncWorker" not in names
    assert "ApprovalService" not in names
