<!--
Sync Impact Report
- Version change: template-unversioned → 1.0.0
- Modified principles:
	- Template Principle 1 → Compliance First
	- Template Principle 2 → Automation Over Manual Intervention
	- Template Principle 3 → Single Source of Truth
	- Template Principle 4 → Maker-Checker Is Non-Negotiable
	- Template Principle 5 → Auditability by Design
	- Added: Correctness Over Speed
	- Added: Explicit State Transitions
	- Added: Secure by Default
	- Added: AI as an Assistant, Not an Authority
	- Added: Human-Readable First
- Added sections:
	- Operational Constraints
	- Delivery Workflow & Quality Gates
- Removed sections:
	- None
- Templates requiring updates:
	- ✅ .specify/templates/plan-template.md
	- ✅ .specify/templates/spec-template.md
	- ✅ .specify/templates/tasks-template.md
	- ✅ .specify/templates/commands/*.md (no command templates present)
- Follow-up TODOs:
	- None
-->

# GCash Re-KYM Platform Constitution

## Core Principles

### 1. Compliance First
All system behavior MUST prioritize regulatory compliance (BSP, AML, and internal audit)
over convenience or delivery speed. No feature may bypass required controls, including
Maker-Checker approval, audit logging, and document retention requirements.
Rationale: non-compliant automation creates legal and operational risk.

### 2. Automation Over Manual Intervention
Manual steps such as email handoffs, tracker updates, and document filing MUST be
treated as defects to eliminate. The platform MUST automate partner communication,
database updates, reminders/escalations, archival, and audit logging.
Rationale: manual workflows are non-scalable and error-prone.

### 3. Single Source of Truth
The Partner Database MUST be the sole authoritative source for merchant compliance
status and lifecycle state. Spreadsheets, shared drives, and email threads MUST NOT
serve as system state.
Rationale: fragmented state causes audit failures and inconsistent decisions.

### 4. Maker-Checker Is Non-Negotiable
Every compliance decision MUST follow a Maker-Checker approval flow. No actor,
human or automated, may approve work they initiated or materially edited. This MUST
be enforced by system permissions and workflow constraints.
Rationale: structural separation of duties is a core control.

### 5. Auditability by Design
Every action MUST be logged, time-stamped, and attributable to a user identity or
system agent identity, and MUST be reconstructible for audit replay. If an action
cannot be audited, it MUST NOT be implemented.
Rationale: auditability is a first-class product requirement.

### 6. Correctness Over Speed
The platform MUST optimize for correctness, traceability, and clarity over fast task
completion. Automation MUST reduce defects and compliance ambiguity rather than only
accelerating workflow throughput.
Rationale: incorrect speed increases downstream rework and compliance exposure.

### 7. Explicit State Transitions
Merchant Re-KYM status MUST change only through explicit, defined workflow
transitions. Implicit, side-effect, or out-of-band state updates are prohibited.
Rationale: controlled transitions preserve deterministic behavior and audit replay.

### 8. Secure by Default
Access controls MUST follow least-privilege principles. Document exchange via email
attachments is prohibited. All external interactions MUST be authenticated and logged.
Rationale: security controls are mandatory preconditions for compliant operation.

### 9. AI as an Assistant, Not an Authority
AI agents MAY recommend, validate, summarize, and draft artifacts, but final
compliance decisions MUST be made by authorized human approvers.
Rationale: accountability and regulatory ownership remain human responsibilities.

### 10. Human-Readable First
Dashboards, logs, and decision records MUST be understandable by auditors and
operations stakeholders without requiring engineering interpretation.
Rationale: transparency reduces operational friction and audit latency.

## Operational Constraints

- All production-impacting changes MUST preserve Maker-Checker and audit trail integrity.
- Any process relying on spreadsheet or inbox state MUST be migrated to system-managed state.
- Sensitive artifacts MUST be stored in approved repositories with retention policies applied.
- Integrations with partner-facing channels MUST support authenticated delivery and evidence capture.

## Delivery Workflow & Quality Gates

Work planning and delivery artifacts MUST encode constitutional controls:

- Feature specs MUST define explicit workflow states, approver roles, audit events, and failure handling.
- Implementation plans MUST include constitution gates for compliance, security, and automation coverage.
- Tasks MUST include work for audit logs, role enforcement, state-transition controls, and user-facing traceability.
- Pull requests MUST include evidence that no self-approval path exists and that every new state change is auditable.

## Governance

- This constitution supersedes conflicting local practices for the Re-KYM platform.
- Amendments require: (1) documented rationale, (2) impact review on templates and workflow,
	and (3) approval by platform and compliance owners.
- Versioning policy follows semantic versioning for governance:
	- MAJOR: incompatible principle removal or redefinition.
	- MINOR: new principle/section or materially expanded governance guidance.
	- PATCH: clarifications and non-semantic wording updates.
- Compliance reviews MUST occur at least once per feature plan and once before release cut.
- Constitutional compliance exceptions MUST be time-bound, documented, and approved by
	both engineering and compliance authorities.

**Version**: 1.0.0 | **Ratified**: 2026-02-21 | **Last Amended**: 2026-02-21
