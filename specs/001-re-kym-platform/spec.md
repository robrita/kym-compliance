# Feature Specification: GCash Re-KYM Centralized Compliance Platform

**Feature Branch**: `001-re-kym-platform`  
**Created**: 2026-02-21  
**Status**: Draft  
**Input**: User description: "Build a centralized Re-KYM platform that automates the end-to-end compliance workflow, ensures real-time Partner Database accuracy, and produces audit-ready evidence by default."

## Clarifications

### Session 2026-02-21

- Q: What authentication model should be used for internal and merchant users? → A: Enterprise SSO for internal users + per-merchant secure portal accounts with MFA.
- Q: What merchant data access scope should the portal enforce? → A: Merchants can access only their own case(s) and document history (strict tenant isolation).
- Q: Who can restore a case from `Exception` to a prior valid state? → A: Assigned Checker proposes resolution, Compliance Supervisor approves before state restoration.
- Q: What evidence retention period should be enforced for archives and audit artifacts? → A: 7 years.
- Q: How should approved status be synchronized to Partner DB? → A: Direct synchronous API update at approval completion time.
- Q: What is the failure policy for reminder/notice delivery automation? → A: Retry 3 times with exponential backoff over 30 minutes, then move case to `Exception` and alert Maker + Supervisor.
- Q: What MFA lockout policy should merchant portal enforce after failed attempts? → A: Lock after 5 failed MFA attempts for 30 minutes, then allow retry; notify merchant and log security event.
- Q: What is the completion-time failure policy for synchronous Partner DB updates? → A: Auto-retry 2 times within 10 minutes; if still failing, keep case in `Exception` and require Checker proposal + Supervisor approval for restore/retry.
- Q: How should API throttling be enforced for workflow and case/state-transition endpoints? → A: Enforce per-tenant + per-user burst and sustained rate limits, return `429`, and log throttling events to audit/security timeline.

## User Scenarios & Testing *(mandatory)*


### User Story 1 - Automated Case Creation and Assignment (Priority: P1)

As a Re-KYM Team member, I need all due Re-KYM cases to be created, tracked, and assigned in one place so no case is missed and manual tracker monitoring is eliminated.

**Why this priority**: This is the control point for all downstream compliance actions. If case triggering and ownership fail, the rest of the workflow cannot be trusted.

**Independent Test**: Can be fully tested by creating merchants with upcoming due dates and qualifying data changes, then verifying cases are automatically created, assigned, and visible with deadlines and escalation status.

**Acceptance Scenarios**:

1. **Given** a merchant becomes due for Re-KYM by schedule, **When** due-time criteria are met, **Then** a new Re-KYM case is created with owner, due date, and initial state.
2. **Given** a merchant record changes in a way that requires re-validation, **When** change criteria are met, **Then** a Re-KYM case is created and linked to the triggering change.
3. **Given** an open case is nearing due time, **When** reminder threshold is reached, **Then** reminder and escalation actions are triggered automatically and reflected in dashboard status.


---

### User Story 2 - Secure Merchant Submission and Document Validation (Priority: P2)

As a Merchant Partner and Maker, I need a secure document submission and validation workflow so required evidence is complete, current, and review-ready without email attachments or shared drives.

**Why this priority**: Submission quality directly affects review quality and turnaround; incomplete submissions are a major source of delay and compliance risk.

**Independent Test**: Can be fully tested by issuing a request, submitting valid and invalid documents, and verifying validation results, correction loops, and version history from a single case view.

**Acceptance Scenarios**:

1. **Given** a merchant receives a Re-KYM request, **When** the merchant submits required documents, **Then** the case records receipt confirmation and document completeness status.
2. **Given** a submission contains missing or invalid documents, **When** validation runs, **Then** deficiencies are flagged with explicit correction instructions and the case remains pending correction.
3. **Given** a corrected document is submitted, **When** the submission is accepted, **Then** version history is preserved and prior versions remain auditable.

---

### User Story 3 - Maker-Checker Review and Decisioning (Priority: P3)

As a Maker and Checker, I need structured review and approval with full case context so decisions are traceable, compliant, and cannot be self-approved.

**Why this priority**: Regulatory integrity depends on separation of duties and clearly attributable decisions.

**Independent Test**: Can be fully tested by having a Maker complete review artifacts, Checker approve or reject, and verifying self-approval is blocked while all remarks and actions are recorded.

**Acceptance Scenarios**:

1. **Given** a Maker finishes document and risk review, **When** the case is submitted for checking, **Then** Checker receives complete context and maker-authored rationale.
2. **Given** a Checker identifies deficiencies, **When** rejecting a case, **Then** explicit remarks are required and case loops back to Maker with action needed.
3. **Given** a Maker attempts to approve their own case, **When** approval is submitted, **Then** the action is denied and logged as a policy violation event.

---

### User Story 4 - Partner DB Synchronization and Audit Archival (Priority: P4)

As a Re-KYM Team member and auditor, I need approved outcomes to update the Partner Database and lock evidence for replayable audits.

**Why this priority**: Business and compliance stakeholders need trusted real-time status and complete evidence reconstruction.

**Independent Test**: Can be fully tested by completing approvals and confirming Partner Database status updates, immutable archival, and timeline replay from trigger to closure.

**Acceptance Scenarios**:

1. **Given** a case is checker-approved, **When** completion processing runs, **Then** Partner Database status is updated to the validated state and linked to the approval decision.
2. **Given** a case is completed, **When** archival executes, **Then** all artifacts and event history are locked from modification and available for audit retrieval.
3. **Given** an auditor requests case evidence, **When** the case timeline is viewed, **Then** all major actions, actors, timestamps, and decisions can be reconstructed end-to-end.

---

### Edge Cases

- Trigger overlap: A merchant is triggered by schedule and data-change on the same day; the system must avoid duplicate active cases.
- Missing recipient metadata: Partner contact details are incomplete or outdated; notice delivery failure must be surfaced and escalated.
- Late correction cycle: Merchant submits corrected documents after reminder/escalation windows; case priority and SLA indicators must update accordingly.
- Role conflict: A user holds both Maker and Checker roles for different merchants; the same user must still be blocked from approving their own prepared case.
- Concurrent updates: Two users update a case nearly simultaneously; status and audit timeline must remain consistent and ordered.
- Post-approval data mismatch: Partner Database update fails or conflicts; case must remain in controlled exception state until resolved.
- Notification delivery outage: If reminder/notice delivery fails, system retries 3 times with exponential backoff in a 30-minute window; persistent failure moves case to `Exception` and alerts Maker + Supervisor.
- Merchant authentication abuse: After 5 failed MFA attempts, merchant account is temporarily locked for 30 minutes; unlock, notification, and all related events must be auditable.
- Transient completion sync failure: On synchronous Partner DB failure at completion, system performs two automated retries within 10 minutes; unresolved failures remain in `Exception` pending Checker proposal and Supervisor-approved restore/retry.
- Workflow API abuse/throttling: Case and state-transition APIs enforce per-tenant and per-user burst/sustained rate limits; exceeded requests return `429` and are audit/security logged.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST automatically create Re-KYM cases when schedule-based or data-change trigger conditions are met.
- **FR-002**: System MUST assign each case to an accountable owner and track due dates, reminder milestones, and escalation status.
- **FR-003**: System MUST provide a unified dashboard showing all active and completed Re-KYM cases with current workflow state.
- **FR-004**: System MUST send notices and reminders using approved message templates to validated recipients.
- **FR-005**: System MUST display communication delivery status and failure reasons at case level.
- **FR-006**: System MUST provide a secure submission channel for merchant-required documents.
- **FR-007**: System MUST validate document completeness and required attributes, and identify missing or invalid submissions.
- **FR-008**: System MUST store case documents centrally with version history and retrieval by case.
- **FR-009**: Makers MUST be able to record document review outcomes and risk tags with supporting remarks.
- **FR-010**: System MUST enforce Maker-Checker workflow where compliance decisioning progresses only through allowed state transitions.
- **FR-011**: Checkers MUST be able to approve, request correction, or permanently reject with explicit rationale; correction requests MUST route case to correction state; terminal rejections MUST move case to `Rejected` as a final disposition.
- **FR-012**: System MUST prevent self-approval for any case where the same user performed maker actions.
- **FR-013**: Upon checker approval, system MUST initiate completion workflow and generate the Partner Database synchronization payload with validated Re-KYM status and effective date.
- **FR-014**: System MUST archive all case artifacts and event history upon completion and lock records for audit integrity.
- **FR-015**: System MUST provide case-level evidence views that reconstruct the full lifecycle from trigger to closure.
- **FR-016**: System MUST authenticate internal users via enterprise SSO.
- **FR-017**: System MUST authenticate merchant users via secure portal accounts with mandatory MFA.
- **FR-018**: System MUST enforce strict tenant isolation so each merchant can access only its own cases and document history.
- **FR-019**: System MUST require dual authorization for exception recovery where assigned Checker proposes restoration and Compliance Supervisor approves before returning to a prior valid state.
- **FR-020**: Completion workflow MUST call Partner Database via direct synchronous API and transition case to `Completed` only after explicit success response; any non-success response MUST keep case out of `Completed`.
- **FR-021**: System MUST retry failed notice/reminder deliveries exactly 3 times using backoff intervals of 5, 10, and 15 minutes (30-minute total window); if still unsuccessful, case MUST transition to `Exception` and notify assigned Maker and Compliance Supervisor.
- **FR-022**: System MUST lock merchant portal authentication for 30 minutes after 5 failed MFA attempts, then permit retry and notify the merchant of the lockout event.
- **FR-023**: System MUST automatically retry synchronous Partner DB completion updates 2 times within 10 minutes after initial failure; unresolved failures MUST keep case in `Exception` until Checker proposal and Supervisor-approved restore/retry are completed.
- **FR-024**: System MUST enforce rate limits on case and state-transition APIs with thresholds of tenant burst 120 requests/minute, tenant sustained 3000 requests/hour, user burst 30 requests/minute, and user sustained 600 requests/hour; exceeded requests MUST return `429`, write throttling audit events, and MUST NOT perform partial state mutations.

### Compliance & Control Requirements *(mandatory)*

- **CR-001**: Every compliance decision MUST require distinct Maker and Checker actors and record both identities.
- **CR-002**: Every state transition MUST record actor, timestamp, action reason, and resulting state.
- **CR-003**: Partner Database MUST be treated as the single source of truth for merchant Re-KYM status.
- **CR-004**: Workflow MUST reject any direct status update that bypasses defined transitions.
- **CR-005**: Manual case tracking in spreadsheets, email threads, or external drives MUST NOT be required for normal operations.
- **CR-006**: Audit records and archived artifacts MUST be retained in immutable form for 7 years.
- **CR-007**: All external communications and submissions MUST be attributable and auditable per case.
- **CR-008**: Dashboard and audit outputs MUST be understandable by compliance and audit users without technical interpretation.
- **CR-009**: If AI assistance is introduced, AI outputs MUST be advisory only and final approval authority MUST remain with human Checkers.
- **CR-010**: Authentication controls MUST enforce enterprise identity for internal roles and MFA-protected merchant portal identities for external submissions.
- **CR-011**: Authorization controls MUST prevent cross-merchant data access in all merchant portal views, APIs, and downloads.
- **CR-012**: Exception-state restorations MUST capture checker proposal, supervisor approval, rationale, and timestamps before any state rollback is applied.
- **CR-013**: Partner Database synchronization MUST be blocking for completion state transition; if synchronous update fails, case MUST remain in `Exception` with retry/audit evidence.
- **CR-014**: Notification retry attempts, backoff timing, final failure transition to `Exception`, and resulting Maker/Supervisor alerts MUST be captured as attributable audit events.
- **CR-015**: MFA failures, temporary lockout activation, lockout expiry, merchant notification, and subsequent successful authentication MUST be recorded as attributable security audit events.
- **CR-016**: Completion-sync retry attempts, retry timestamps, terminal failure state, and any subsequent Checker proposal/Supervisor approval for restore/retry MUST be recorded as attributable audit events.
- **CR-017**: API throttling limit evaluations, `429` responses, and tenant/user identifiers for throttled requests MUST be recorded in audit/security timelines as attributable events.

### Key Entities *(include if feature involves data)*

- **Merchant Profile**: Merchant identity and compliance attributes used to determine Re-KYM due status.
- **Re-KYM Case**: Compliance workflow record representing one re-validation cycle for a merchant, including owner, due dates, status, and priority.
- **Document Submission**: Merchant-provided evidence package containing document items, validation outcomes, and version history.
- **Review Record**: Maker analysis including risk tags, document disposition, and remarks.
- **Approval Decision**: Checker verdict (approve/reject) with rationale and decision timestamp.
- **Communication Event**: Outbound/inbound notices and reminders with recipient, template reference, delivery result, and timestamp.
- **Audit Event**: Immutable event entry for every material action and state transition.
- **Archive Package**: Locked collection of case artifacts and event trail preserved after completion.

### State Model *(mandatory when workflow status changes exist)*

- **States**:
  - `Due`
  - `Notified`
  - `AwaitingSubmission`
  - `UnderMakerReview`
  - `PendingCheckerReview`
  - `NeedsCorrection`
  - `Approved`
  - `Rejected`
  - `Completed`
  - `Exception`

- **Transitions**:
  - `Due` → `Notified` (system sends initial notice)
  - `Notified` → `AwaitingSubmission` (notification accepted for response period)
  - `AwaitingSubmission` → `UnderMakerReview` (merchant submission received and preliminarily validated)
  - `UnderMakerReview` → `PendingCheckerReview` (Maker submits review package)
  - `PendingCheckerReview` → `Approved` (Checker approves)
  - `PendingCheckerReview` → `NeedsCorrection` (Checker requests correction with remarks)
  - `PendingCheckerReview` → `Rejected` (Checker permanently rejects — terminal non-compliance with mandatory rationale)
  - `NeedsCorrection` → `UnderMakerReview` (Maker updates after correction)
  - `Approved` → `Completed` (Partner Database update and archival succeed)
  - Any active state → `Exception` (system-detected blocking failure requiring controlled resolution)
  - `Exception` → prior valid state (assigned Checker proposes with rationale, Compliance Supervisor approves, and audit evidence is captured)

- **Invalid Transitions**:
  - Any direct transition to `Completed` without prior `Approved`.
  - Any transition from `UnderMakerReview` to `Approved` without checker action.
  - Any transition that changes status outside transition handlers.
  - Any approval action where actor identity equals maker identity for the same case.
  - Any transition from `Rejected` (terminal state — case is permanently closed).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of Re-KYM-eligible merchants have a system-tracked case; 0 eligible cases rely on manual email or spreadsheet tracking.
- **SC-002**: At least 99% of approved Re-KYM cases reflect updated Partner Database status within 5 minutes of approval.
- **SC-003**: 100% of compliance decisions include attributable Maker and Checker identities with timestamped rationale.
- **SC-004**: 100% of completed cases are reconstructible end-to-end from trigger, communication, review, decision, and archival evidence.
- **SC-005**: At least 95% of merchant submissions receive receipt confirmation within 1 minute of successful submission.
- **SC-006**: At least 90% of correction-required cases include explicit actionable remarks accepted by Makers without clarification follow-up.

## Assumptions

- Merchant due criteria and trigger rules are defined by compliance policy and available to the platform at runtime.
- Approved communication templates and recipient ownership rules are maintained by authorized operations/compliance owners.
- Re-KYM evidence retention is fixed at 7 years and applied uniformly across archived case artifacts.
- Partner Database provides an accepted status model for synchronized Re-KYM outcomes.
- Partner Database integration uses a synchronous API contract with deterministic success/failure responses.
