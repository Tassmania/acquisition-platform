# Auda Campaign Configuration Example

V0.1A required subset (FR-1 / AD-14). Canonical names: `minimum_assessment_confidence` (optional; unset = display/log only). Do not confuse with FR-4 identity-match threshold (default 0.92).

```yaml
id: auda-chile-21719
version: 1
geography: CL
language: es
autonomy_mode: MANUAL
scoring_profile:
  id: auda-chile-21719-sp
  version: 1
qualification_threshold: 75
# minimum_assessment_confidence: unset → display/log only (do not invent 70)
target_personas:
  - legal
  - privacy
  - compliance
  - ciso
  - cio
  - risk
outreach:
  language: es
  messaging_policy_ref: policies/auda-chile-no-unsupported-legal-claims
discovery_sources: []
product: auda
name: Auda Chile Law 21.719
autonomy:
  global_autonomy_enabled: false
  campaign_autonomy_enabled: false
  auto_send_email: false
  auto_follow_up: false
  auto_create_crm_records: true
  auto_advance_pipeline: false
```
