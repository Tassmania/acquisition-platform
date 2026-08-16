-- Company Digital Twin + Assessment at CREATED.
-- Applied by Postgres initdb (fresh volume) and by the adapter on connect.

CREATE TABLE IF NOT EXISTS companies (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    primary_domain TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS companies_tenant_domain
    ON companies (tenant_id, primary_domain);

CREATE TABLE IF NOT EXISTS company_identifiers (
    company_id TEXT NOT NULL REFERENCES companies (id),
    identifier_type TEXT NOT NULL,
    identifier_value TEXT NOT NULL,
    source TEXT
);

CREATE TABLE IF NOT EXISTS assessments (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    company_id TEXT NOT NULL REFERENCES companies (id),
    campaign_id TEXT NOT NULL,
    campaign_version TEXT NOT NULL,
    lifecycle_state TEXT NOT NULL,
    crm_sync_status TEXT,
    opportunity_score DOUBLE PRECISION,
    assessment_confidence DOUBLE PRECISION,
    confidence_formula_version TEXT,
    qualification TEXT,
    scoring_profile_id TEXT,
    scoring_profile_version TEXT
);
