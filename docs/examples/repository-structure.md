# Proposed Repository Structure

``` text
acquisition-platform/
├── apps/
│   ├── control-api/
│   └── admin-web/
├── agents/
│   ├── website-research/
│   ├── signal-extraction/
│   ├── contact-research/
│   ├── outreach/
│   └── reply-classification/
├── services/
│   ├── discovery/
│   ├── identity-resolution/
│   ├── scoring/
│   ├── communications/
│   ├── crm/
│   ├── policy/
│   └── workflow/
├── connectors/
│   ├── chile/
│   ├── web/
│   ├── email/
│   └── crm/
├── packages/
│   ├── agent-sdk/
│   ├── connector-sdk/
│   ├── domain/
│   ├── events/
│   ├── ai-gateway/
│   └── observability/
├── configs/
│   └── campaigns/
│       └── auda-chile/
├── infra/
│   ├── docker/
│   └── gcp/
├── tests/
│   ├── fixtures/
│   ├── unit/
│   ├── integration/
│   └── evaluations/
└── docs/
    ├── architecture/
    └── adr/
```
