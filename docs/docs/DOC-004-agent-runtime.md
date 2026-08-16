# DOC-004 - Agent SDK and Runtime Specification

## 1. Objective

Provide a stable internal agent contract independent of any specific
LLM/agent framework.

## 2. Principle

Application agents implement PlatformAgent, not vendor framework
classes.

## 3. Agent definition

Each agent declares: - name and semantic version - purpose - input
schema - output schema - permitted tools - model policy -
instructions/prompt version - timeout - retry class - confidence
expectations - guardrails - side-effect classification

## 4. Runtime contract

Conceptual interface:

``` python
class PlatformAgent:
    definition: AgentDefinition

    async def execute(self, context, input_model):
        ...
```

ExecutionContext provides: - tenant/campaign - correlation/causation
IDs - AI Gateway - authorized tool registry - evidence access -
telemetry - policy context - cancellation/deadline

## 5. Structured output

Agents return typed models. Free-form prose may be a field but must not
be the sole machine contract.

## 6. Tool model

Tools are platform capabilities, not arbitrary shell access. Examples: -
fetch_public_page - get_company - save_observation - query_evidence -
find_contact_candidates - create_communication_draft

Tools declare input/output schemas, authorization, side-effect class,
and audit behavior.

## 7. Side-effect classes

-   PURE: no persistent/external mutation
-   INTERNAL_WRITE: platform state only
-   EXTERNAL_READ: external data retrieval
-   EXTERNAL_WRITE: email/CRM/provider mutation

EXTERNAL_WRITE always passes Policy Engine.

## 8. Memory

V0.1 avoids opaque agent memory. Agents retrieve explicit domain state
from PostgreSQL and evidence stores. Conversation/session memory may be
used only where the use case requires it and must remain inspectable.

## 9. AI Gateway

Responsibilities: - provider/model routing - structured output
enforcement - prompt/version registry - retry/timeouts - token and cost
telemetry - redaction/filtering where required - model capability
policy - fallback strategy - evaluation hooks

## 10. Initial agents

### WebsiteResearchAgent

Input: company/domain/campaign context. Output: structured observations
plus evidence references.

### SignalExtractionAgent

May initially be merged with WebsiteResearchAgent. Output: normalized
signals with confidence and evidence.

### ContactResearchAgent

Input: company, personas, authorized sources. Output: candidate
people/contact points with provenance.

### OutreachAgent

Input: company twin, score, evidence, contact, campaign policy. Output:
structured personalized email draft, evidence used, confidence, risk
flags.

### ReplyClassificationAgent

Later milestone. Output: interested/not
interested/question/referral/out-of-office/unsubscribe/wrong-contact/unknown
plus recommended next action.

## 11. Agent evaluation

Maintain test fixtures for: - known companies - expected observations -
expected signal ranges - unsupported-claim detection - message quality -
policy violations - regression across prompt/model versions

## 12. Agent execution record

Record: - execution ID - definition/version - input/output hashes -
model/provider - prompt version - tools - evidence IDs - start/end -
token/cost - retries - confidence - status/error - correlation/causation
IDs
