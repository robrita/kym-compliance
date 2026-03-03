# Re-KYM Internal User Training Guide

## Audience
- Maker
- Checker
- Compliance Supervisor
- Re-KYM Operations Support

## Training Objectives
- Execute workflow steps with strict Maker-Checker separation.
- Interpret dashboard states and SLA indicators.
- Handle exception and restore workflows with complete rationale.
- Use audit timeline and exports for compliance reviews.

## Role-Based Modules

### Maker Module
- Review submitted case evidence and risk tags.
- Submit complete review packages with actionable remarks.
- Resolve correction loops without bypassing workflow transitions.

### Checker Module
- Evaluate maker submissions with independent judgment.
- Approve or reject with explicit rationale.
- Propose exception restore only when corrective evidence exists.

### Compliance Supervisor Module
- Approve or deny exception restoration proposals.
- Verify policy adherence for denied self-approval attempts.
- Validate retention and audit evidence readiness.

## Operational Controls Checklist
- Internal access via enterprise SSO only.
- External merchant access is disabled; workflows are internal-only.
- No manual tracker usage for normal operations.
- No direct status mutation outside workflow services.
- Every critical action emits attributable audit events.

## Completion Criteria
- User can complete role-specific scenario walk-throughs.
- User can identify and escalate Exception-state cases correctly.
- User can produce human-readable audit evidence for a case timeline.
