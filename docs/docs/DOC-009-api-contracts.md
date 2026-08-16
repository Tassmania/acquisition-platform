# DOC-009 - API and Integration Contracts

## 1. Design

All external systems are accessed through adapters. Domain services do
not import provider SDKs directly.

## 2. DiscoveryConnector

Operations: - discover(query/config, cursor) -
fetch_record(external_id) - health() - capabilities()

Returns normalized SourceRecord objects.

## 3. CRMAdapter

Operations: - upsert_company - upsert_person - create_activity -
create_or_update_opportunity - update_stage - add_note - get_mapping -
health

Initial implementation: Twenty CRM.

## 4. EmailProvider

Operations: - send_message - get_message - get_thread - list/retrieve
replies or receive webhook event - get_delivery_state - health

Initial implementation: Gmail API / Google Workspace.

## 5. AI Gateway

Operations: - generate_structured - classify - embed if later required -
estimate/record cost - health

Inputs include model policy and output schema, not provider-specific
model names in business code.

## 6. EventBus

Operations: - publish - subscribe/register consumer - acknowledge -
dead-letter - health

Local and Pub/Sub adapters implement the same interface.

## 7. WorkflowEngine

Operations: - start_workflow - signal - schedule/wake - cancel -
get_state - retry/resume

V0.1 may use a persisted state machine; interface remains compatible
with a future durable engine.

## 8. Idempotency

External writes require an idempotency key derived from stable business
action identity, not random retry execution IDs.

## 9. Versioning

APIs and event schemas use explicit versions. Breaking changes require a
new major schema/interface version or migration strategy.
