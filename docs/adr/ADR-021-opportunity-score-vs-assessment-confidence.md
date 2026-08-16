# ADR-021 — Separate Opportunity Score from Assessment Confidence

## Title

Separate Opportunity Score from Assessment Confidence

## Status

Accepted

## Decision

Opportunity attractiveness and evidence sufficiency are independent dimensions. The platform calculates and stores an **Opportunity Score** separately from an **Assessment Confidence** measure. Missing or inconclusive evidence is represented as **UNKNOWN** (or equivalent typed uncertainty), not automatically as negative evidence (FALSE).

Deterministic Scoring Profiles define how typed Signal values (including UNKNOWN / LIKELY / UNLIKELY) contribute to Opportunity Score and how evidence coverage, freshness, and uncertainty contribute to Assessment Confidence. Assessment Confidence must not be solely an LLM self-reported confidence score.

## Consequences

Reviewers and downstream Qualification can distinguish “strong prospect, thin evidence” from “weak prospect.” Architecture must expose both fields on Assessments and in the Sales Reviewer UI. Revisit only if calibration proves a single metric is sufficient — evidence to date says it is not.
