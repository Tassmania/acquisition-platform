"""I/O matrix for Story 2.2: lifecycle, outbox events, traces, and claim-ack."""

from __future__ import annotations

import importlib.util
import json
import re
import threading
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pytest

from packages.domain import Assessment, AssessmentStateMachine, LifecycleState
from packages.events import DomainEvent, lifecycle_event_type
from services.assessment import (
    AssessmentApplicationService,
    InMemoryAssessmentRepository,
    PostgresAssessmentRepository,
    TransitionError,
)
from services.assessment.memory import InMemoryWorkflowEngine
from services.assessment.outbox import (
    CLAIM_SKIP_LOCKED_SQL,
    InMemoryOutboxClaimer,
    PostgresOutboxClaimer,
)
from services.assessment.workflow import TRACE_ACCEPTED, TRACE_REJECTED
from services.assessment.workflow_postgres import LIFECYCLE_CAS_SQL, PostgresWorkflowEngine, _rowcount
from services.policy.engine import DEFAULT_TENANT_ID

REPO_ROOT = Path(__file__).resolve().parents[2]
INIT_DIR = REPO_ROOT / "infra" / "docker" / "init"
CAMPAIGN_ID = "auda-chile-21719"
HAPPY_PATH = (
    LifecycleState.CREATED,
    LifecycleState.RESEARCHING,
    LifecycleState.RESEARCHED,
    LifecycleState.CONTACT_RESEARCH,
    LifecycleState.SCORING,
    LifecycleState.SCORED,
    LifecycleState.DRAFTING,
    LifecycleState.READY_FOR_REVIEW,
)
LIFECYCLE_UPDATE_RE = re.compile(
    r"update\s+assessments\s+set\s+lifecycle_state",
    re.IGNORECASE,
)
ALLOWED_LIFECYCLE_UPDATE_FILES = frozenset(
    {
        REPO_ROOT / "services" / "assessment" / "workflow_postgres.py",
    }
)
SCAN_SUFFIXES = {".py", ".sql"}


class _QueryResult:
    def __init__(self, row=None, rows=None, rowcount: int = 0) -> None:
        self._row = row
        self._rows = list(rows or [])
        self.rowcount = rowcount

    def fetchone(self):
        return self._row

    def fetchall(self):
        return self._rows


class LifecycleConnection:
    """In-process stand-in for Postgres lifecycle + outbox + traces."""

    def __init__(self) -> None:
        self.statements: list[str] = []
        self.companies: dict[str, tuple[str, str, str]] = {}
        self.by_domain: dict[tuple[str, str], str] = {}
        self.identifiers: list[tuple[str, str, str, str | None]] = []
        self.assessments: dict[str, list] = {}
        self.events: dict[str, dict] = {}
        self.traces: list[tuple] = []
        self.locked: set[str] = set()
        self._undos: list[Callable[[], None]] = []
        self.rollback_count = 0
        self.fail_on: str | None = None

    def _undo(self, fn: Callable[[], None]) -> None:
        self._undos.append(fn)

    def execute(self, sql: str, params=None) -> _QueryResult:
        self.statements.append(sql)
        text = " ".join(sql.split()).lower()
        if self.fail_on and self.fail_on in text:
            raise RuntimeError(f"injected failure: {self.fail_on}")
        values = tuple(params or ())
        if text.startswith("create"):
            return _QueryResult()
        if text.startswith("insert into companies"):
            company_id, tenant_id, domain = values[0], values[1], values[2]
            self.companies[company_id] = (company_id, tenant_id, domain)
            self.by_domain[(tenant_id, domain)] = company_id
            self._undo(lambda cid=company_id, key=(tenant_id, domain): (
                self.companies.pop(cid, None),
                self.by_domain.pop(key, None),
            ))
            return _QueryResult()
        if text.startswith("insert into company_identifiers"):
            self.identifiers.append((values[0], values[1], values[2], values[3]))
            self._undo(lambda: self.identifiers.pop() if self.identifiers else None)
            return _QueryResult()
        if text.startswith("insert into assessments"):
            self.assessments[values[0]] = list(values)
            self._undo(lambda aid=values[0]: self.assessments.pop(aid, None))
            return _QueryResult()
        if text.startswith("insert into domain_events"):
            self.events[values[0]] = {
                "row": values,
                "claimed_at": None,
                "published_at": None,
            }
            self._undo(lambda eid=values[0]: self.events.pop(eid, None))
            return _QueryResult()
        if text.startswith("insert into execution_traces"):
            self.traces.append(values)
            self._undo(lambda: self.traces.pop() if self.traces else None)
            return _QueryResult()
        if text.startswith("update assessments set lifecycle_state"):
            to_state, assessment_id, from_state = values[0], values[1], values[2]
            row = self.assessments.get(assessment_id)
            if row is None or row[5] != from_state:
                return _QueryResult(rowcount=0)
            previous = list(row)
            row[5] = to_state
            self._undo(lambda aid=assessment_id, prev=previous: self.assessments.__setitem__(aid, prev))
            return _QueryResult(rowcount=1)
        if text.startswith("update domain_events"):
            event_id = values[0]
            stored = self.events.get(event_id)
            if stored is not None:
                old_claimed, old_published = stored["claimed_at"], stored["published_at"]
                stored["claimed_at"] = "now"
                stored["published_at"] = "now"
                self._undo(
                    lambda item=stored, claimed=old_claimed, published=old_published: (
                        item.__setitem__("claimed_at", claimed),
                        item.__setitem__("published_at", published),
                    )
                )
            return _QueryResult(rowcount=1 if stored else 0)
        if "from company_identifiers" in text:
            rows = [
                (item[1], item[2], item[3])
                for item in self.identifiers
                if item[0] == values[0]
            ]
            return _QueryResult(rows=rows)
        if "from assessments" in text and "where id" in text:
            row = self.assessments.get(values[0])
            return _QueryResult(row=tuple(row) if row else None)
        if "from assessments" in text and "where company_id" in text:
            rows = [tuple(row) for row in self.assessments.values() if row[2] == values[0]]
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
        if "from domain_events" in text and "for update skip locked" in text:
            allowed = None
            if "event_type = any" in text and values:
                allowed = set(values[0])
            for event_id, stored in self.events.items():
                if stored["published_at"] is not None or event_id in self.locked:
                    continue
                if allowed is not None and stored["row"][1] not in allowed:
                    continue
                self.locked.add(event_id)
                self._undo(lambda eid=event_id: self.locked.discard(eid))
                return _QueryResult(row=stored["row"])
            return _QueryResult(row=None)
        if "from execution_traces" in text:
            return _QueryResult(rows=self.traces)
        return _QueryResult()

    def commit(self) -> None:
        self._undos.clear()

    def rollback(self) -> None:
        self.rollback_count += 1
        while self._undos:
            self._undos.pop()()


def _service(repo: InMemoryAssessmentRepository | None = None) -> AssessmentApplicationService:
    return AssessmentApplicationService(repo or InMemoryAssessmentRepository())


def _created(repo: InMemoryAssessmentRepository | None = None) -> tuple[AssessmentApplicationService, Assessment]:
    service = _service(repo)
    result = service.assess_company("example.cl", CAMPAIGN_ID)
    return service, result.assessment


def test_event_type_snake_and_schema_keys() -> None:
    assert lifecycle_event_type(LifecycleState.CONTACT_RESEARCH) == "assessment.contact_research"
    assert lifecycle_event_type(LifecycleState.READY_FOR_REVIEW) == "assessment.ready_for_review"
    event = DomainEvent(
        event_id="e1",
        event_type="assessment.researching",
        schema_version="1",
        occurred_at="2026-08-16T00:00:00+00:00",
        tenant_id=DEFAULT_TENANT_ID,
        entity_id="a1",
        correlation_id="c1",
        producer="workflow-engine",
        payload={"from_state": "CREATED", "to_state": "RESEARCHING"},
        campaign_id=CAMPAIGN_ID,
        causation_id=None,
        idempotency_key="a1:CREATED:RESEARCHING",
    )
    keys = set(event.to_dict())
    assert keys == {
        "event_id",
        "event_type",
        "schema_version",
        "occurred_at",
        "tenant_id",
        "campaign_id",
        "entity_id",
        "correlation_id",
        "causation_id",
        "producer",
        "idempotency_key",
        "payload",
    }


def test_request_next_from_created_one_txn() -> None:
    service, created = _created()
    assert created.lifecycle_state == LifecycleState.CREATED
    advanced = service.request_next_step(created.id)
    stored = service.repository.get_assessment(created.id)
    assert advanced.lifecycle_state == LifecycleState.RESEARCHING
    assert stored is not None
    assert stored.lifecycle_state == LifecycleState.RESEARCHING
    assert len(service.repository.outbox) == 1
    record = service.repository.outbox[0]
    assert record.event.event_type == "assessment.researching"
    assert record.event.payload["from_state"] == "CREATED"
    assert record.event.payload["to_state"] == "RESEARCHING"
    assert "crm.sync.requested" not in record.event.event_type
    assert len(service.repository.traces) == 1
    assert service.repository.traces[0].status == TRACE_ACCEPTED
    assert service.repository.traces[0].agent == "workflow-engine"
    assert service.repository.traces[0].correlation_id == record.event.correlation_id


def test_happy_walk_contact_before_score() -> None:
    service, created = _created()
    state = created.lifecycle_state
    for expected in HAPPY_PATH[1:]:
        advanced = service.request_next_step(created.id)
        state = advanced.lifecycle_state
        assert state == expected
    assert state == LifecycleState.READY_FOR_REVIEW
    types = [row.event.event_type for row in service.repository.outbox]
    assert types == [
        "assessment.researching",
        "assessment.researched",
        "assessment.contact_research",
        "assessment.scoring",
        "assessment.scored",
        "assessment.drafting",
        "assessment.ready_for_review",
    ]
    assert types.index("assessment.contact_research") < types.index("assessment.scoring")
    assert "crm.sync.requested" not in types
    assert all(trace.status == TRACE_ACCEPTED for trace in service.repository.traces)
    assert AssessmentStateMachine.next_happy_path(LifecycleState.RESEARCHED) == LifecycleState.CONTACT_RESEARCH
    assert not AssessmentStateMachine.is_allowed(LifecycleState.RESEARCHED, LifecycleState.SCORING)


def test_skip_contact_rejected() -> None:
    service, created = _created()
    service.request_next_step(created.id)
    service.request_next_step(created.id)
    researched = service.repository.get_assessment(created.id)
    assert researched is not None
    assert researched.lifecycle_state == LifecycleState.RESEARCHED
    outbox_before = len(service.repository.outbox)
    with pytest.raises(TransitionError):
        service.workflow_engine.request_transition(created.id, LifecycleState.SCORING)
    after = service.repository.get_assessment(created.id)
    assert after is not None
    assert after.lifecycle_state == LifecycleState.RESEARCHED
    assert len(service.repository.outbox) == outbox_before
    assert service.repository.traces[-1].status == TRACE_REJECTED


@pytest.mark.parametrize("target", ("PARTIAL", "FAILED", "CANCELLED"))
def test_exception_from_in_progress(target: str) -> None:
    service, created = _created()
    service.request_next_step(created.id)
    advanced = service.request_exception(created.id, target)
    assert advanced.lifecycle_state == target
    assert service.repository.outbox[-1].event.event_type == f"assessment.{target.lower()}"
    assert service.repository.traces[-1].status == TRACE_ACCEPTED


def test_created_exception_and_reserved_review_rejected() -> None:
    service, created = _created()
    with pytest.raises(TransitionError):
        service.request_exception(created.id, LifecycleState.CANCELLED)
    assert service.repository.get_assessment(created.id).lifecycle_state == LifecycleState.CREATED
    assert service.repository.outbox == []
    assert service.repository.traces[-1].status == TRACE_REJECTED
    service.request_next_step(created.id)
    for reserved in (LifecycleState.APPROVED, LifecycleState.REJECTED, LifecycleState.IRRELEVANT):
        with pytest.raises(TransitionError):
            service.workflow_engine.request_transition(created.id, reserved)
    assert service.repository.get_assessment(created.id).lifecycle_state == LifecycleState.RESEARCHING
    approval = REPO_ROOT / "services" / "approval"
    assert not approval.exists()
    service_src = (REPO_ROOT / "services" / "assessment" / "service.py").read_text(encoding="utf-8")
    assert "ApprovalService" not in service_src


def test_terminal_next_rejected() -> None:
    service, created = _created()
    for _ in HAPPY_PATH[1:]:
        service.request_next_step(created.id)
    with pytest.raises(TransitionError):
        service.request_next_step(created.id)
    assert service.repository.get_assessment(created.id).lifecycle_state == LifecycleState.READY_FOR_REVIEW
    assert service.repository.traces[-1].status == TRACE_REJECTED
    failed_service, failed_created = _created(InMemoryAssessmentRepository())
    failed_service.request_next_step(failed_created.id)
    failed_service.request_exception(failed_created.id, LifecycleState.FAILED)
    with pytest.raises(TransitionError):
        failed_service.request_next_step(failed_created.id)
    assert failed_service.repository.get_assessment(failed_created.id).lifecycle_state == LifecycleState.FAILED


def test_stale_cas_memory() -> None:
    repo = InMemoryAssessmentRepository()
    service = AssessmentApplicationService(repo)
    created = service.assess_company("example.cl", CAMPAIGN_ID).assessment
    service.request_next_step(created.id)

    class LyingRepo(InMemoryAssessmentRepository):
        def get_assessment(self, assessment_id: str):
            real = super().get_assessment(assessment_id)
            if real is None:
                return None
            return replace(real, lifecycle_state=LifecycleState.CREATED)

    lying = LyingRepo()
    lying.companies = repo.companies
    lying.assessments = repo.assessments
    lying.outbox = repo.outbox
    lying.traces = repo.traces
    lying._outbox_lock = repo._outbox_lock
    engine = InMemoryWorkflowEngine(lying)
    outbox_before = len(repo.outbox)
    with pytest.raises(TransitionError, match="stale"):
        engine.request_next_step(created.id)
    assert repo.get_assessment(created.id).lifecycle_state == LifecycleState.RESEARCHING
    assert len(repo.outbox) == outbox_before
    assert repo.traces[-1].status == TRACE_REJECTED


def test_stale_cas_postgres_zero_row_update() -> None:
    conn = LifecycleConnection()
    repo = PostgresAssessmentRepository(connection=conn, init_dir=INIT_DIR)
    service = AssessmentApplicationService(repo)
    created = service.assess_company("example.cl", CAMPAIGN_ID).assessment
    service.request_next_step(created.id)
    assert conn.assessments[created.id][5] == LifecycleState.RESEARCHING

    class LyingPostgres(PostgresAssessmentRepository):
        def get_assessment(self, assessment_id: str):
            real = super().get_assessment(assessment_id)
            if real is None:
                return None
            return replace(real, lifecycle_state=LifecycleState.CREATED)

    lying = LyingPostgres(connection=conn, init_dir=INIT_DIR)
    lying._schema_ready = True
    engine = PostgresWorkflowEngine(lying)
    events_before = len(conn.events)
    with pytest.raises(TransitionError, match="stale"):
        engine.request_next_step(created.id)
    assert conn.assessments[created.id][5] == LifecycleState.RESEARCHING
    assert len(conn.events) == events_before
    assert conn.traces[-1][4] == TRACE_REJECTED
    assert any(LIFECYCLE_CAS_SQL.split()[0].lower() in sql.lower() for sql in conn.statements)
    cas = [sql for sql in conn.statements if LIFECYCLE_UPDATE_RE.search(sql)]
    assert cas
    assert "lifecycle_state" in cas[-1].lower()
    assert "where" in cas[-1].lower()


def test_postgres_accepted_cas_outbox_trace() -> None:
    conn = LifecycleConnection()
    repo = PostgresAssessmentRepository(connection=conn, init_dir=INIT_DIR)
    service = AssessmentApplicationService(repo)
    created = service.assess_company("example.cl", CAMPAIGN_ID).assessment
    advanced = service.request_next_step(created.id)
    assert advanced.lifecycle_state == LifecycleState.RESEARCHING
    blob = "\n".join(conn.statements).lower()
    assert "create table if not exists domain_events" in blob
    assert "create table if not exists execution_traces" in blob
    assert any(LIFECYCLE_UPDATE_RE.search(sql) for sql in conn.statements)
    assert any("insert into domain_events" in sql.lower() for sql in conn.statements)
    assert any("insert into execution_traces" in sql.lower() for sql in conn.statements)
    event = next(iter(conn.events.values()))
    assert event["row"][1] == "assessment.researching"
    assert json.loads(event["row"][11])["to_state"] == "RESEARCHING"
    assert conn.traces[-1][4] == TRACE_ACCEPTED


def test_claim_ack_memory_does_not_advance_lifecycle() -> None:
    service, created = _created()
    service.request_next_step(created.id)
    claimer = InMemoryOutboxClaimer(service.repository)
    claimed = claimer.claim_and_ack()
    assert claimed is not None
    assert claimed.event_type == "assessment.researching"
    assert service.repository.outbox[0].claimed is True
    assert service.repository.outbox[0].published is True
    assert service.repository.get_assessment(created.id).lifecycle_state == LifecycleState.RESEARCHING
    assert claimer.claim_and_ack() is None


def test_claim_ack_memory_locked_pop_is_exclusive() -> None:
    service, created = _created()
    service.request_next_step(created.id)
    claimer = InMemoryOutboxClaimer(service.repository)
    results: list[DomainEvent | None] = []

    def _claim() -> None:
        results.append(claimer.claim_and_ack())

    threads = [threading.Thread(target=_claim) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sum(1 for item in results if item is not None) == 1
    assert service.repository.get_assessment(created.id).lifecycle_state == LifecycleState.RESEARCHING


def test_claim_ack_postgres_skip_locked_same_txn() -> None:
    conn = LifecycleConnection()
    repo = PostgresAssessmentRepository(connection=conn, init_dir=INIT_DIR)
    service = AssessmentApplicationService(repo)
    created = service.assess_company("example.cl", CAMPAIGN_ID).assessment
    service.request_next_step(created.id)
    claimer = PostgresOutboxClaimer(repo)
    claimed = claimer.claim_and_ack()
    assert claimed is not None
    assert claimed.event_type == "assessment.researching"
    stored = next(iter(conn.events.values()))
    assert stored["claimed_at"] is not None
    assert stored["published_at"] is not None
    assert conn.assessments[created.id][5] == LifecycleState.RESEARCHING
    assert "FOR UPDATE SKIP LOCKED" in CLAIM_SKIP_LOCKED_SQL
    assert any("for update skip locked" in sql.lower() for sql in conn.statements)
    assert any("set claimed_at" in sql.lower() and "published_at" in sql.lower() for sql in conn.statements)
    assert claimer.claim_and_ack() is None


def test_skip_locked_sql_in_postgres_claimer() -> None:
    source = (REPO_ROOT / "services" / "assessment" / "outbox.py").read_text(encoding="utf-8")
    assert "FOR UPDATE SKIP LOCKED" in source
    assert "published_at IS NULL" in source
    assert "event_type = ANY(%s)" in source


def test_no_lifecycle_update_outside_workflow_engine() -> None:
    offenders: list[Path] = []
    roots = (
        REPO_ROOT / "services",
        REPO_ROOT / "apps",
        REPO_ROOT / "packages",
        REPO_ROOT / "src",
    )
    for root in roots:
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix not in SCAN_SUFFIXES:
                continue
            if path in ALLOWED_LIFECYCLE_UPDATE_FILES:
                continue
            text = path.read_text(encoding="utf-8")
            if LIFECYCLE_UPDATE_RE.search(text):
                offenders.append(path)
    assert offenders == []
    engine_src = (REPO_ROOT / "services" / "assessment" / "workflow_postgres.py").read_text(
        encoding="utf-8"
    )
    assert LIFECYCLE_UPDATE_RE.search(engine_src)
    assert "WHERE id" in engine_src or "where id" in engine_src.lower()


def test_assess_company_stays_created_insert_only() -> None:
    result = _service().assess_company("example.cl", CAMPAIGN_ID)
    assert result.lifecycle_state == LifecycleState.CREATED
    assert result.assessment.opportunity_score is None
    assert result.assessment.crm_sync_status is None
    assert result.assessment.qualification is None


def _load_worker():
    spec = importlib.util.spec_from_file_location(
        "worker_main_lifecycle",
        REPO_ROOT / "apps" / "worker" / "main.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_worker_claim_does_not_walk_lifecycle() -> None:
    worker = _load_worker()

    service, created = _created()
    service.request_next_step(created.id)
    event = worker.claim_and_ack(InMemoryOutboxClaimer(service.repository))
    assert event is not None
    worker.DiscoveryWorker().process(event)
    assert service.repository.get_assessment(created.id).lifecycle_state == LifecycleState.RESEARCHING
    worker_src = (REPO_ROOT / "apps" / "worker" / "main.py").read_text(encoding="utf-8")
    assert "class DiscoveryWorker" in worker_src
    assert not LIFECYCLE_UPDATE_RE.search(worker_src)
    assert "request_next_step" not in worker_src
    assert "crm.sync.requested" not in worker_src


def test_compose_worker_widened_and_database_url() -> None:
    compose = (REPO_ROOT / "infra" / "docker" / "docker-compose.yml").read_text(encoding="utf-8")
    dockerfile = (REPO_ROOT / "apps" / "worker" / "Dockerfile").read_text(encoding="utf-8")
    assert "dockerfile: apps/worker/Dockerfile" in compose
    assert "DATABASE_URL: postgresql://" in compose
    assert "COPY services /app/services" in dockerfile
    assert "COPY packages /app/packages" in dockerfile
    assert "COPY infra/docker/init /app/infra/docker/init" in dockerfile
    assert "5434:5432" in compose
    assert "${CRM_BASE_URL:-http://localhost:3000}" in compose
    requirements = (REPO_ROOT / "apps" / "worker" / "requirements.txt").read_text(encoding="utf-8")
    assert "PyYAML>=6" in requirements


def test_init_sql_defines_outbox_and_traces() -> None:
    sql = (INIT_DIR / "002_domain_events_and_traces.sql").read_text(encoding="utf-8")
    assert "CREATE TABLE IF NOT EXISTS domain_events" in sql
    assert "CREATE TABLE IF NOT EXISTS execution_traces" in sql
    statements = PostgresAssessmentRepository(init_dir=INIT_DIR).schema_statements()
    blob = "\n".join(statements).lower()
    assert "create table if not exists domain_events" in blob
    assert "create table if not exists execution_traces" in blob


def test_request_exception_rejects_happy_path_target() -> None:
    service, created = _created()
    with pytest.raises(TransitionError, match="request_exception only accepts"):
        service.request_exception(created.id, LifecycleState.RESEARCHING)
    stored = service.repository.get_assessment(created.id)
    assert stored is not None
    assert stored.lifecycle_state == LifecycleState.CREATED
    assert service.repository.outbox == []
    assert service.repository.traces[-1].status == TRACE_REJECTED
    assert service.repository.traces[-1].assessment_id == created.id


def test_invalid_lifecycle_value_writes_rejected_trace() -> None:
    service, created = _created()
    service.repository.assessments[created.id] = replace(created, lifecycle_state="NOT_A_STATE")
    with pytest.raises(TransitionError, match="invalid lifecycle state"):
        service.request_next_step(created.id)
    assert service.repository.get_assessment(created.id).lifecycle_state == "NOT_A_STATE"
    assert service.repository.outbox == []
    assert service.repository.traces[-1].status == TRACE_REJECTED
    with pytest.raises(TransitionError, match="invalid"):
        service.workflow_engine.request_transition(created.id, "")
    with pytest.raises(TransitionError, match="invalid"):
        service.request_exception(created.id, "NOPE")
    assert service.repository.get_assessment(created.id).lifecycle_state == "NOT_A_STATE"
    assert service.repository.outbox == []
    assert all(trace.status == TRACE_REJECTED for trace in service.repository.traces)


def test_missing_assessment_writes_rejected_trace() -> None:
    service = _service()
    with pytest.raises(TransitionError, match="not found"):
        service.request_next_step("missing-id")
    assert service.repository.traces[-1].assessment_id == "missing-id"
    assert service.repository.traces[-1].status == TRACE_REJECTED
    assert service.repository.outbox == []
    with pytest.raises(TransitionError, match="not found"):
        service.request_exception("missing-id", LifecycleState.PARTIAL)
    assert service.repository.traces[-1].assessment_id == "missing-id"
    assert service.repository.traces[-1].status == TRACE_REJECTED


def test_postgres_missing_assessment_writes_rejected_trace() -> None:
    conn = LifecycleConnection()
    repo = PostgresAssessmentRepository(connection=conn, init_dir=INIT_DIR)
    engine = PostgresWorkflowEngine(repo)
    with pytest.raises(TransitionError, match="not found"):
        engine.request_next_step("missing-id")
    assert conn.traces[-1][1] == "missing-id"
    assert conn.traces[-1][4] == TRACE_REJECTED
    assert conn.events == {}


def test_cas_outbox_insert_failure_rolls_back_lifecycle() -> None:
    conn = LifecycleConnection()
    repo = PostgresAssessmentRepository(connection=conn, init_dir=INIT_DIR)
    service = AssessmentApplicationService(repo)
    created = service.assess_company("example.cl", CAMPAIGN_ID).assessment
    assert created.lifecycle_state == LifecycleState.CREATED
    conn.fail_on = "insert into domain_events"
    with pytest.raises(RuntimeError, match="insert into domain_events"):
        service.request_next_step(created.id)
    assert conn.rollback_count >= 1
    assert conn.assessments[created.id][5] == LifecycleState.CREATED
    assert conn.events == {}
    loaded = repo.get_assessment(created.id)
    assert loaded is not None
    assert loaded.lifecycle_state == LifecycleState.CREATED


def test_claim_ack_failure_leaves_row_unpublished() -> None:
    conn = LifecycleConnection()
    repo = PostgresAssessmentRepository(connection=conn, init_dir=INIT_DIR)
    service = AssessmentApplicationService(repo)
    created = service.assess_company("example.cl", CAMPAIGN_ID).assessment
    service.request_next_step(created.id)
    stored = next(iter(conn.events.values()))
    assert stored["published_at"] is None
    conn.fail_on = "update domain_events"
    claimer = PostgresOutboxClaimer(repo)
    with pytest.raises(RuntimeError, match="update domain_events"):
        claimer.claim_and_ack()
    assert conn.rollback_count >= 1
    stored = next(iter(conn.events.values()))
    assert stored["published_at"] is None
    assert stored["claimed_at"] is None
    conn.fail_on = None
    claimed = claimer.claim_and_ack()
    assert claimed is not None
    assert claimed.event_type == "assessment.researching"
    assert conn.assessments[created.id][5] == LifecycleState.RESEARCHING


def test_worker_loop_does_not_publish_assessment_researching() -> None:
    worker = _load_worker()
    service, created = _created()
    service.request_next_step(created.id)
    record = service.repository.outbox[0]
    assert record.event.event_type == "assessment.researching"
    assert record.published is False
    claimer = InMemoryOutboxClaimer(service.repository)
    event = worker._claim_once(claimer, worker.DiscoveryWorker())
    assert event is None
    assert record.claimed is False
    assert record.published is False
    assert service.repository.get_assessment(created.id).lifecycle_state == LifecycleState.RESEARCHING
    leftover = InMemoryOutboxClaimer(service.repository).claim_and_ack()
    assert leftover is not None
    assert leftover.event_type == "assessment.researching"
    worker_src = (REPO_ROOT / "apps" / "worker" / "main.py").read_text(encoding="utf-8")
    assert "DISCOVERY_EVENT_TYPES" in worker_src
    assert "request_next_step" not in worker_src

    conn = LifecycleConnection()
    repo = PostgresAssessmentRepository(connection=conn, init_dir=INIT_DIR)
    pg_service = AssessmentApplicationService(repo)
    pg_created = pg_service.assess_company("example.cl", CAMPAIGN_ID).assessment
    pg_service.request_next_step(pg_created.id)
    stored = next(iter(conn.events.values()))
    assert stored["row"][1] == "assessment.researching"
    assert stored["published_at"] is None
    filtered = PostgresOutboxClaimer(repo).claim_and_ack(event_types=worker.DISCOVERY_EVENT_TYPES)
    assert filtered is None
    assert stored["published_at"] is None
    assert stored["claimed_at"] is None
    later = PostgresOutboxClaimer(repo).claim_and_ack()
    assert later is not None
    assert later.event_type == "assessment.researching"


def test_rowcount_none_and_negative_are_zero() -> None:
    assert _rowcount(None) == 0
    assert _rowcount(type("C", (), {"rowcount": None})()) == 0
    assert _rowcount(type("C", (), {"rowcount": -1})()) == 0
    assert _rowcount(type("C", (), {"rowcount": 0})()) == 0
    assert _rowcount(type("C", (), {"rowcount": 1})()) == 1
