# DOC-008 - Platform Operations, Deployment, Observability and Cost Controls

## 1. Environments

### Local

Primary development and integration environment on the developer
workstation.

### Staging

Cloud environment for provider/webhook and production-like validation.

### Production

GCP managed runtime.

## 2. Local stack

-   Git monorepo
-   Cursor CLI
-   Python virtual environment/tooling
-   Docker Compose
-   PostgreSQL
-   Twenty CRM
-   Control API
-   worker
-   local event adapter
-   test mail/provider adapters where practical

## 3. Production stack

-   Cloud Run service(s)
-   Cloud Run jobs for batch work
-   Pub/Sub
-   Cloud SQL PostgreSQL when production persistence is required
-   Cloud Storage as needed
-   Secret Manager
-   Cloud Logging/Monitoring

## 4. Cost strategy

Local-first development avoids unnecessary cloud spend. Production
workers should scale to zero where practical. Batch discovery should be
scheduled/bounded. Model calls must be budgeted and attributed.

## 5. Cost dimensions

Track: - model tokens/cost by agent - company research cost - campaign
cost - connector/provider cost - email/provider cost - cloud compute -
database - storage - CRM infrastructure - cost per qualified opportunity

## 6. Budget controls

-   GCP billing budget/alerts
-   campaign execution quotas
-   model cost ceilings
-   maximum pages/documents per research job
-   maximum tool calls per execution
-   timeouts
-   daily discovery limits
-   daily outbound limits

## 7. Observability

Each execution records: - trace/correlation IDs - agent/version -
model/provider - tool calls - evidence IDs - duration - retries - token
usage - estimated cost - policy decisions - approval - outcome/error

## 8. Operational dashboards

Minimum: - jobs/events by state - dead letters - agent failure rate -
provider failure/rate-limit rate - average research cost -
qualified-company rate - draft approval rate - email send/reply rate -
workflow backlog - autonomy/external-action status

## 9. Backups

Production PostgreSQL requires automated backups and tested restoration.
Local development data is non-authoritative.

## 10. Deployment principle

Do not introduce Kubernetes until a measured operational requirement
justifies it.
