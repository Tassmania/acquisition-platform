# DOC-006 - Auda Chile Acquisition Reference Implementation

## 1. Objective

Use the generic platform to identify, qualify, and prepare outreach to
Chilean organizations that are plausible customers for Auda's Law 21.719
offering.

## 1.1 Legal / regulatory citations (TODO)

Precise claims about Law 21.719 publication date, full-enforcement date,
supervisory agency powers, and fines must be backed by authoritative
Chilean primary sources (official gazette / statute text / Agencia
citations) before they are treated as business facts in planning or
outreach. Do not promote uncited statutory details into the generic
Platform PRD.

## 2. Campaign configuration

-   geography: Chile
-   language: Spanish
-   product: Auda Systems
-   framework: Law 21.719
-   initial autonomy: MANUAL
-   qualification threshold: provisional 75/100
-   initial daily outbound limit: conservative and configurable
-   first communication: diagnosis/readiness conversation, not generic
    product demo

## 3. Initial company sources

Implement only sources that are publicly/legitimately accessible and
whose terms permit the intended access. Candidate source connectors must
be verified before coding.

Initial connector classes: - Chilean public procurement/company-related
source where permitted - relevant Chilean industry/member directory
where permitted - company website intelligence - optional authorized
search/data provider

Do not make restricted-platform scraping a dependency.

## 4. Research questions

For each company, determine evidence-backed indicators such as: -
B2C/B2B model - online accounts - ecommerce - customer registration -
marketing collection - employee/candidate data - mobile/web
applications - financial/payment interactions - potentially sensitive
data - geographic reach - privacy policy/contact - security/compliance
activity - approximate organizational scale signals

## 5. Provisional Auda signals

Examples: - consumer_data - employee_data - ecommerce -
online_accounts - marketing_database - payment_data -
sensitive_data_possible - high_customer_volume -
multiple_data_channels - privacy_program_signal - compliance_activity -
decision_maker_available - ability_to_pay_proxy

## 6. Provisional scoring

Scoring is configuration, not agent code. Initial weights are hypotheses
and must be calibrated against real conversions.

Example categories: - data intensity: 0-30 - regulatory/compliance
complexity: 0-20 - organizational scale/ability to pay: 0-15 -
urgency/buying signals: 0-15 - digital complexity: 0-10 -
contactability/persona availability: 0-10

Total: 100.

## 7. Buyer personas

Priority may vary by company size: - Legal / General Counsel - Privacy /
Data Protection - Compliance - CISO / Security - CIO / Technology -
Risk - COO - CEO/Founder for smaller firms

## 8. Outreach objective

Offer a short readiness/diagnostic conversation based on observed public
signals. Do not state that the prospect is violating law or make
unsupported legal conclusions.

## 9. First milestone

Input: one Chilean company domain.

Output: - canonical company - evidence-backed company profile - relevant
acquisition signals - deterministic score and explanation - likely
personas - contact candidates where legitimate - personalized Spanish
email draft - CRM record

No email send required.

## 10. Calibration loop

For each company track: - score at outreach - contact validity - draft
approval/edit distance - reply - meeting - demo - proposal - won/lost -
revenue

Use these outcomes to revise score weights and research priorities.
