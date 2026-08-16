"""Postgres adapter: apply init SQL on connect, then persist Company / Assessment."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from packages.domain import Assessment, Company, CompanyIdentifier
from services.assessment.identity import best_identifier_confidence

DEFAULT_INIT_DIR = Path(__file__).resolve().parents[2] / "infra" / "docker" / "init"
TENANT_DOMAIN_CONSTRAINT = "companies_tenant_domain"


class PostgresAssessmentRepository:
    def __init__(
        self,
        database_url: str | None = None,
        *,
        connection: Any | None = None,
        init_dir: Path | None = None,
    ) -> None:
        self._database_url = database_url
        self._connection = connection
        self._init_dir = Path(init_dir) if init_dir is not None else DEFAULT_INIT_DIR
        self._schema_ready = False

    def ensure_schema(self) -> None:
        if self._schema_ready:
            return
        statements = self.schema_statements()
        if not statements:
            raise RuntimeError("assessment schema SQL is missing; init dir has no statements")
        conn = self._connect()
        try:
            for statement in statements:
                conn.execute(statement)
            if hasattr(conn, "commit"):
                conn.commit()
        finally:
            self._release(conn)
        self._schema_ready = True

    def schema_statements(self) -> list[str]:
        statements: list[str] = []
        if not self._init_dir.is_dir():
            return statements
        for path in sorted(self._init_dir.glob("*.sql")):
            raw = path.read_text(encoding="utf-8")
            statements.extend(part.strip() for part in raw.split(";") if part.strip())
        return statements

    def get_company_by_normalized_domain(self, tenant_id: str, domain: str) -> Company | None:
        self.ensure_schema()
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT id, tenant_id, primary_domain FROM companies "
                "WHERE tenant_id = %s AND primary_domain = %s",
                (tenant_id, domain),
            ).fetchone()
            if row is None:
                return None
            return self._company_from_row(conn, row)
        finally:
            self._release(conn)

    def find_company_by_identifiers(
        self,
        tenant_id: str,
        identifiers: tuple[CompanyIdentifier, ...] | list[CompanyIdentifier],
        *,
        threshold: float,
    ) -> Company | None:
        self.ensure_schema()
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT id, tenant_id, primary_domain FROM companies WHERE tenant_id = %s",
                (tenant_id,),
            ).fetchall()
            best_company: Company | None = None
            best_score = 0.0
            for row in rows:
                company = self._company_from_row(conn, row)
                score = best_identifier_confidence(identifiers, company.identifiers)
                if score > best_score:
                    best_score = score
                    best_company = company
            if best_company is not None and best_score >= threshold:
                return best_company
            return None
        finally:
            self._release(conn)

    def save_company(self, company: Company) -> None:
        self.ensure_schema()
        conn = self._connect()
        try:
            existing = conn.execute(
                "SELECT id FROM companies WHERE id = %s",
                (company.id,),
            ).fetchone()
            if existing is None:
                conn.execute(
                    "INSERT INTO companies (id, tenant_id, primary_domain) VALUES (%s, %s, %s)",
                    (company.id, company.tenant_id, company.primary_domain),
                )
                for identifier in company.identifiers:
                    conn.execute(
                        "INSERT INTO company_identifiers "
                        "(company_id, identifier_type, identifier_value, source) "
                        "VALUES (%s, %s, %s, %s)",
                        (company.id, identifier.type, identifier.value, identifier.source),
                    )
            if hasattr(conn, "commit"):
                conn.commit()
        finally:
            self._release(conn)

    def save_assessment(self, assessment: Assessment) -> None:
        self.ensure_schema()
        conn = self._connect()
        try:
            self._insert_assessment(conn, assessment)
            if hasattr(conn, "commit"):
                conn.commit()
        finally:
            self._release(conn)

    def save_company_and_assessment(
        self,
        company: Company,
        assessment: Assessment,
    ) -> tuple[Company, Assessment]:
        self.ensure_schema()
        conn = self._connect()
        try:
            if hasattr(conn, "transaction"):
                with conn.transaction():
                    company, assessment = self._persist_both(conn, company, assessment)
            else:
                company, assessment = self._persist_both(conn, company, assessment)
                if hasattr(conn, "commit"):
                    conn.commit()
            return company, assessment
        finally:
            self._release(conn)

    def get_assessment(self, assessment_id: str) -> Assessment | None:
        self.ensure_schema()
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT id, tenant_id, company_id, campaign_id, campaign_version, "
                "lifecycle_state, crm_sync_status, opportunity_score, "
                "assessment_confidence, confidence_formula_version, qualification, "
                "scoring_profile_id, scoring_profile_version "
                "FROM assessments WHERE id = %s",
                (assessment_id,),
            ).fetchone()
            if row is None:
                return None
            return self._assessment_from_row(row)
        finally:
            self._release(conn)

    def list_assessments_for_company(self, company_id: str) -> list[Assessment]:
        self.ensure_schema()
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT id, tenant_id, company_id, campaign_id, campaign_version, "
                "lifecycle_state, crm_sync_status, opportunity_score, "
                "assessment_confidence, confidence_formula_version, qualification, "
                "scoring_profile_id, scoring_profile_version "
                "FROM assessments WHERE company_id = %s",
                (company_id,),
            ).fetchall()
            return [self._assessment_from_row(row) for row in rows]
        finally:
            self._release(conn)

    def _company_from_row(self, conn: Any, row: Any) -> Company:
        company_id, tenant_id, primary_domain = row[0], row[1], row[2]
        ident_rows = conn.execute(
            "SELECT identifier_type, identifier_value, source "
            "FROM company_identifiers WHERE company_id = %s",
            (company_id,),
        ).fetchall()
        identifiers = tuple(
            CompanyIdentifier(type=item[0], value=item[1], source=item[2]) for item in ident_rows
        )
        return Company(
            id=company_id,
            tenant_id=tenant_id,
            primary_domain=primary_domain,
            identifiers=identifiers,
        )

    def _assessment_from_row(self, row: Any) -> Assessment:
        return Assessment(
            id=row[0],
            tenant_id=row[1],
            company_id=row[2],
            campaign_id=row[3],
            campaign_version=_parse_stored_version(row[4]),
            lifecycle_state=row[5],
            crm_sync_status=row[6],
            opportunity_score=row[7],
            assessment_confidence=row[8],
            confidence_formula_version=row[9],
            qualification=row[10],
            scoring_profile_id=row[11],
            scoring_profile_version=_parse_stored_version(row[12]),
        )

    def _persist_both(
        self,
        conn: Any,
        company: Company,
        assessment: Assessment,
    ) -> tuple[Company, Assessment]:
        persisted = self._insert_company_or_match(conn, company)
        if persisted.id != assessment.company_id:
            assessment = replace(assessment, company_id=persisted.id)
        self._insert_assessment(conn, assessment)
        return persisted, assessment

    def _insert_company_or_match(self, conn: Any, company: Company) -> Company:
        existing = conn.execute(
            "SELECT id FROM companies WHERE id = %s",
            (company.id,),
        ).fetchone()
        if existing is not None:
            return company
        try:
            if hasattr(conn, "transaction"):
                with conn.transaction():
                    self._write_company_rows(conn, company)
            else:
                self._write_company_rows(conn, company)
            return company
        except Exception as exc:
            if not _is_tenant_domain_conflict(exc):
                raise
            loaded = self._company_from_domain(conn, company.tenant_id, company.primary_domain)
            if loaded is None:
                raise
            return loaded

    def _write_company_rows(self, conn: Any, company: Company) -> None:
        conn.execute(
            "INSERT INTO companies (id, tenant_id, primary_domain) VALUES (%s, %s, %s)",
            (company.id, company.tenant_id, company.primary_domain),
        )
        for identifier in company.identifiers:
            conn.execute(
                "INSERT INTO company_identifiers "
                "(company_id, identifier_type, identifier_value, source) "
                "VALUES (%s, %s, %s, %s)",
                (company.id, identifier.type, identifier.value, identifier.source),
            )

    def _insert_assessment(self, conn: Any, assessment: Assessment) -> None:
        conn.execute(
            "INSERT INTO assessments ("
            "id, tenant_id, company_id, campaign_id, campaign_version, lifecycle_state, "
            "crm_sync_status, opportunity_score, assessment_confidence, "
            "confidence_formula_version, qualification, scoring_profile_id, "
            "scoring_profile_version"
            ") VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (
                assessment.id,
                assessment.tenant_id,
                assessment.company_id,
                assessment.campaign_id,
                str(assessment.campaign_version),
                assessment.lifecycle_state,
                assessment.crm_sync_status,
                assessment.opportunity_score,
                assessment.assessment_confidence,
                assessment.confidence_formula_version,
                assessment.qualification,
                assessment.scoring_profile_id,
                None
                if assessment.scoring_profile_version is None
                else str(assessment.scoring_profile_version),
            ),
        )

    def _company_from_domain(self, conn: Any, tenant_id: str, domain: str) -> Company | None:
        row = conn.execute(
            "SELECT id, tenant_id, primary_domain FROM companies "
            "WHERE tenant_id = %s AND primary_domain = %s",
            (tenant_id, domain),
        ).fetchone()
        if row is None:
            return None
        return self._company_from_row(conn, row)

    def _connect(self) -> Any:
        if self._connection is not None:
            return self._connection
        if not self._database_url:
            raise RuntimeError("DATABASE_URL is required for the Postgres adapter")
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError(
                "psycopg is required when DATABASE_URL is set"
            ) from exc
        return psycopg.connect(self._database_url, connect_timeout=5)

    def _release(self, conn: Any) -> None:
        if self._connection is None and hasattr(conn, "close"):
            conn.close()


def _parse_stored_version(value: Any) -> int | str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return value


def _is_tenant_domain_conflict(exc: BaseException) -> bool:
    name = getattr(getattr(exc, "diag", None), "constraint_name", None)
    if name == TENANT_DOMAIN_CONSTRAINT:
        return True
    return TENANT_DOMAIN_CONSTRAINT in str(exc)
