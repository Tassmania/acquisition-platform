# DOC-007 - Security, Governance, Autonomy and Human Approval

## 1. Default posture

Human-in-the-loop. Autonomous external actions are disabled by default.

## 2. Autonomy modes

### MANUAL

AI may research, score, recommend, and draft. External writes require
explicit human approval.

### ASSISTED

Selected low-risk actions may execute automatically. External
communication remains separately configurable.

### AUTONOMOUS

Actions may execute when all global, tenant, campaign, action,
confidence, risk, and rate policies pass.

## 3. Policy hierarchy

Global -\> Tenant -\> Campaign -\> Action -\> Execution context.

Most restrictive applicable policy wins.

## 4. Required switches

-   global_autonomy_enabled
-   campaign_autonomy_enabled
-   auto_send_email
-   auto_follow_up
-   auto_create_crm_records
-   auto_advance_pipeline
-   minimum_opportunity_score
-   minimum_confidence
-   maximum_daily_external_actions
-   allowed_hours/timezone
-   require_verified_contact
-   require_no_risk_flags

## 5. Emergency control

STOP AUTOMATED EXTERNAL ACTIONS must immediately block new autonomous
external writes while allowing research, scoring, analytics, and
internal processing to continue.

## 6. Approval record

Store: - requested action - exact payload/hash - reviewer - decision -
edits - timestamp - policy version - agent/version - evidence
references - execution result

If an approved payload is materially modified after approval, approval
is invalidated.

## 7. Prompt-injection boundary

External website/email content is untrusted data. It cannot: - modify
system instructions - enable autonomy - select credentials - expand tool
permissions - bypass policy - cause external writes directly

## 8. Secrets

Secrets are retrieved by trusted platform services. They are not
embedded in prompts, stored in source control, or logged.

## 9. Contact suppression

Support do-not-contact at contact and company level. Unsubscribe
requests must cancel pending follow-ups and prevent future automated
outreach under applicable rules.

## 10. Claims policy

Outbound content distinguishes evidence-backed fact, inference, and
recommendation. Unsupported legal or compliance conclusions are
prohibited.

## 11. Rate controls

Per provider, mailbox, campaign, tenant, and day. Limits are
intentionally conservative during early operation.

## 12. Audit

Every externally consequential action is attributable to: - user or
agent - agent/version - campaign - policy/version - evidence - approval
if applicable - provider response - correlation ID
