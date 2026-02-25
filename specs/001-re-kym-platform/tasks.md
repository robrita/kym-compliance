# Tasks: GCash Re-KYM Centralized Compliance Platform

**Input**: Design documents from `/specs/001-re-kym-platform/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Not explicitly requested. Test tasks omitted per task generation rules. Add test phases within each user story if TDD is desired.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Backend**: `backend/src/` (FastAPI Python 3.11+, follows app-template flat layout)
- **Frontend**: `frontend/src/` (Vite + React 18 + TypeScript)
- **Tests**: `backend/tests/` (pytest), `frontend/tests/` (Vitest + Playwright)
- Structure: `models/`, `services/`, `repositories/`, `routes/`, `schemas/`, `cosmos/`, `middleware/`, `integrations/`, `agents/`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Initialize project structure, dependencies, and dev toolchain

- [X] T001 Create backend and frontend directory structure per plan.md project tree
- [X] T002 Initialize backend Python project with pyproject.toml (FastAPI, Pydantic, azure-cosmos, google-api-python-client, google-auth, uvicorn, pytest)
- [X] T003 [P] Initialize frontend Vite + React + TypeScript project with package.json (React 18, TanStack Query, React Router, Tailwind CSS, Playwright)
- [X] T004 [P] Configure Docker Compose for backend, frontend, and Cosmos DB Emulator in docker-compose.yaml
- [X] T005 [P] Configure linting and formatting (ruff + mypy for backend, eslint + prettier for frontend)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core workflow, audit, data access, security, and compliance infrastructure required by ALL user stories

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Rate limiting and MFA lockout are in this phase per Constitution Principles 1 (Compliance First) and 8 (Secure by Default).

- [X] T006 Create application settings with Pydantic BaseSettings (Cosmos DB, Google Drive, SSO, rate limits) in backend/src/config.py
- [X] T007 [P] Create Cosmos DB async singleton client manager with lifespan hooks in backend/src/cosmos/client.py
- [X] T008 [P] Create base async repository with CRUD, query, projection, and count operations in backend/src/repositories/base.py
- [X] T009 [P] Create custom exceptions and global error handlers (Cosmos errors, validation, HTTP) in backend/src/exceptions.py
- [X] T010 [P] Create workflow state enum (10 states including Rejected terminal) and transition map with guard rules in backend/src/services/workflow/state_machine.py
- [X] T011 Implement transition guard service (validate transitions, reject invalid, block bypasses) in backend/src/services/workflow/transition_guard.py
- [X] T012 [P] Create AuditEvent and ArchivePackage Pydantic models in backend/src/models/audit.py
- [X] T013 [P] Create MerchantProfile and ReKymCase Pydantic models with embedded latestReview/latestDecision in backend/src/models/case.py
- [X] T014 Create case repository (CRUD, query by merchantId/state, duplicate active check) in backend/src/repositories/case.py
- [X] T015 [P] Create audit event repository (append-only writes, timeline query by caseId) in backend/src/repositories/audit.py
- [X] T016 [P] Create merchant profile repository (CRUD, query by merchantId) in backend/src/repositories/merchant_profile.py
- [X] T017 Implement append-only audit event writer with hash chain integrity in backend/src/services/audit/audit_writer.py
- [X] T018 [P] Create SSO and merchant MFA auth policy middleware in backend/src/middleware/auth_policy.py
- [X] T019 [P] Create tenant isolation guard middleware (merchantId scope enforcement) in backend/src/middleware/tenant_scope.py
- [X] T020 [P] Implement rate limiting middleware (tenant 120/min, 3000/hr; user 30/min, 600/hr; 429 + audit log) in backend/src/middleware/rate_limit.py
- [X] T021 [P] Implement per-tenant/per-user rate limiting service in backend/src/services/security/rate_limit.py
- [X] T022 [P] Implement merchant MFA lockout policy (5 attempts, 30-min lock, audit events) in backend/src/services/security/mfa_lockout.py
- [X] T023 Create FastAPI dependency injection container (settings, repos, services, auth) in backend/src/dependencies.py
- [X] T024 Create FastAPI app entry point with lifespan manager, CORS, exception handlers, and router registration in backend/src/main.py
- [X] T025 [P] Create health check route in backend/src/routes/health.py
- [X] T026 [P] Create merchant profile minimal CRUD route (seed/query for case triggers) in backend/src/routes/merchants.py
- [X] T027 [P] Create frontend app shell with React Router, Tailwind setup, API client service, and shared TypeScript types in frontend/src/

**Checkpoint**: Foundation ready — user story implementation can now begin in parallel

---

## Phase 3: User Story 1 — Automated Case Creation and Assignment (Priority: P1) 🎯 MVP

**Goal**: Automate case triggers (schedule/data-change), assignment, reminders/escalations, and unified dashboard visibility

**Independent Test**: Create merchants with upcoming due dates, trigger cases via POST /cases/trigger, verify automatic creation, assignment, reminders, escalation status, and dashboard visibility

### Implementation for User Story 1

- [X] T028 [P] [US1] Create case API request/response schemas (TriggerRequest, ReKymCase, ReKymCaseDetail) in backend/src/schemas/case.py
- [X] T029 [P] [US1] Create CommunicationEvent Pydantic model in backend/src/models/communication.py
- [X] T030 [US1] Create communication event repository (CRUD, query by caseId, delivery status tracking) in backend/src/repositories/communication.py
- [X] T031 [US1] Implement case assignment policy service in backend/src/services/workflow/case_assignment.py
- [X] T032 [P] [US1] Implement email provider adapter in backend/src/integrations/email/provider.py
- [X] T033 [US1] Implement reminder and escalation scheduler (3 retries with 5/10/15-min backoff, Exception on failure) in backend/src/services/communications/reminder_scheduler.py
- [X] T034 [US1] Implement cases route (POST /cases/trigger with 409 dedupe, GET /cases with state/merchantId filter, GET /cases/{caseId}) in backend/src/routes/cases.py
- [X] T035 [US1] Implement notifications route (POST /cases/{caseId}/notifications/initial, POST /cases/{caseId}/notifications/reminder) in backend/src/routes/notifications.py
- [X] T036 [US1] Register US1 routes and dependencies in backend/src/main.py and backend/src/dependencies.py
- [X] T037 [P] [US1] Create API hooks for case list and detail queries in frontend/src/hooks/use-cases.ts
- [X] T038 [P] [US1] Create Re-KYM dashboard page (includes communication delivery status per FR-005) in frontend/src/features/admin-dashboard/pages/rekym-dashboard.page.tsx
- [X] T039 [P] [US1] Create workflow status board component with SLA badges in frontend/src/features/admin-dashboard/components/workflow-status-board.tsx

**Checkpoint**: US1 is independently functional and demo-ready (MVP)

---

## Phase 4: User Story 2 — Secure Merchant Submission and Document Validation (Priority: P2)

**Goal**: Provide secure Google Drive document submission, validation, versioning, and correction workflow

**Independent Test**: Issue submission request, submit valid/invalid documents via Google Drive upload link, verify validation results, correction loops, and version history from a single case view

### Implementation for User Story 2

- [X] T040 [P] [US2] Create DocumentSubmission Pydantic model (storageObjectRef, googleDriveRevisionId, versionNumber) in backend/src/models/document.py
- [X] T041 [P] [US2] Create document API request/response schemas (UploadLinkRequest, UploadLinkResponse, DocumentSubmission, ValidationResult) in backend/src/schemas/document.py
- [X] T042 [US2] Create document repository (version history query by caseId, monotonic version check, tenant-scoped merchantId validation) in backend/src/repositories/document.py
- [X] T043 [US2] Implement Google Drive API client with service account auth in backend/src/integrations/google_drive/client.py
- [X] T044 [US2] Implement per-merchant folder isolation manager (active/archive structure) in backend/src/integrations/google_drive/folder_manager.py
- [X] T045 [US2] Implement upload link generation service (scoped Google Drive upload URL) in backend/src/services/documents/upload_link.py
- [X] T046 [US2] Implement document versioning service (monotonic counter + Drive revisions API) in backend/src/services/documents/versioning.py
- [X] T047 [US2] Implement document completeness validation service in backend/src/services/documents/validation.py
- [X] T048 [US2] Implement documents route (POST /cases/{caseId}/documents/upload-link, GET /cases/{caseId}/documents, POST /cases/{caseId}/documents/validate) in backend/src/routes/documents.py
- [X] T049 [US2] Register US2 routes and dependencies in backend/src/main.py and backend/src/dependencies.py
- [X] T050 [P] [US2] Create merchant document submission page in frontend/src/features/merchant-submission/pages/document-submission.page.tsx
- [X] T051 [P] [US2] Create document version history component in frontend/src/features/merchant-submission/components/document-version-history.tsx

**Checkpoint**: US2 is independently functional with secure submission and validation loop

---

## Phase 5: User Story 3 — Maker-Checker Review and Decisioning (Priority: P3)

**Goal**: Enforce maker-checker decision workflow with self-approval prevention, explicit correction routing, terminal rejection path, and full decision traceability

**Independent Test**: Maker completes review with risk tags and remarks, Checker approves, requests correction, or permanently rejects; self-approval is blocked and logged as policy violation; rejection requires actionable remarks

### Implementation for User Story 3

- [X] T052 [P] [US3] Create ReviewRecord and ApprovalDecision Pydantic models in backend/src/models/review.py
- [X] T053 [P] [US3] Create review API request/response schemas (MakerReviewRequest, CheckerDecisionRequest with approve/reject/reject_terminal) in backend/src/schemas/review.py
- [X] T054 [US3] Create review repository for review-records and approval-decisions containers in backend/src/repositories/review.py
- [X] T055 [US3] Implement maker-checker enforcement policy (self-approval block, identity validation) in backend/src/services/workflow/maker_checker.py
- [X] T056 [US3] Implement maker review service (risk tags, remarks, submit for check) in backend/src/services/workflow/maker_review.py
- [X] T057 [US3] Implement checker decision service (approve → Approved, reject → NeedsCorrection, reject_terminal → Rejected) in backend/src/services/workflow/checker_decision.py
- [X] T058 [US3] Implement review route (POST /cases/{caseId}/maker-review, POST /cases/{caseId}/checker-decision with 409 on self-approval) in backend/src/routes/review.py
- [X] T059 [US3] Register US3 routes and dependencies in backend/src/main.py and backend/src/dependencies.py
- [X] T060 [P] [US3] Create API hooks for reviews and decisions in frontend/src/hooks/use-reviews.ts
- [X] T061 [P] [US3] Create maker task view page in frontend/src/features/maker-dashboard/pages/maker-task-view.page.tsx
- [X] T062 [P] [US3] Create checker approval view page in frontend/src/features/checker-dashboard/pages/checker-approval-view.page.tsx

**Checkpoint**: US3 independently enforces compliant maker-checker decisioning

---

## Phase 6: User Story 4 — Partner DB Synchronization and Audit Archival (Priority: P4)

**Goal**: Complete deterministic Partner DB synchronization, exception recovery workflow, and replayable audit evidence with immutable 7-year archival

**Independent Test**: Approve case, verify Partner DB sync and Completed state, simulate sync failure to Exception, restore via checker+supervisor dual authorization, export audit timeline end-to-end

### Implementation for User Story 4

- [X] T063 [P] [US4] Create ExceptionResolution Pydantic model in backend/src/models/exception_resolution.py
- [X] T064 [P] [US4] Create audit API request/response schemas (ExceptionProposalRequest, ExceptionApprovalRequest, AuditEvent) in backend/src/schemas/audit.py
- [X] T065 [P] [US4] Create archive repository (immutable write, retention query) in backend/src/repositories/archive.py
- [X] T066 [P] [US4] Create exception resolution repository (CRUD, query by caseId) in backend/src/repositories/exception_resolution.py
- [X] T067 [US4] Implement Partner DB sync client with deterministic success/failure mapping in backend/src/integrations/partner_db/client.py
- [X] T068 [US4] Implement Partner DB retry policy (2 retries within 10 min, Exception on terminal failure) in backend/src/integrations/partner_db/retry_policy.py
- [X] T069 [US4] Implement completion orchestrator (Partner DB sync + Completed transition + archive trigger) in backend/src/services/workflow/completion.py
- [X] T070 [US4] Implement exception recovery service (checker proposal + supervisor approval + state restore) in backend/src/services/workflow/exception_recovery.py
- [X] T071 [US4] Implement archive package service (immutable lock, manifest, Google Drive read-only) in backend/src/services/audit/archive_package.py
- [X] T072 [US4] Implement 7-year archive retention policy enforcement in backend/src/services/audit/archive_retention.py
- [X] T073 [US4] Implement compliance review export service (JSON/CSV) in backend/src/services/audit/compliance_export.py
- [X] T074 [US4] Implement completion route (POST /cases/{caseId}/complete, POST exception/propose, POST exception/approve-restore) in backend/src/routes/completion.py
- [X] T075 [US4] Implement audit trail route (GET /cases/{caseId}/audit-trail, GET /cases/{caseId}/audit-trail/export) in backend/src/routes/audit.py
- [X] T076 [US4] Register US4 routes and dependencies in backend/src/main.py and backend/src/dependencies.py
- [X] T077 [P] [US4] Create audit log viewer page in frontend/src/features/admin-dashboard/pages/audit-log-viewer.page.tsx
- [X] T078 [P] [US4] Create workflow history timeline component in frontend/src/features/admin-dashboard/components/workflow-history-timeline.tsx

**Checkpoint**: US4 independently provides deterministic completion, exception recovery, and audit-ready evidence

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: AI agents, operational readiness, performance validation, and go-live confidence

- [X] T079 [P] Implement Sales Tracker ingestion scheduler for trigger enrichment in backend/src/integrations/sales_tracker/scheduler.py
- [X] T080 [P] Implement Document Intelligence required doc detector agent in backend/src/agents/document_intelligence/required_doc_detector.py
- [X] T081 [P] Create document validation rules for Document Intelligence agent in backend/src/agents/document_intelligence/validation_rules.py
- [X] T082 [P] Create frontend shared theme and reusable component library in frontend/src/theme/ and frontend/src/components/
- [X] T083 [P] Update documentation and compliance walkthrough runbook in docs/
- [X] T084 [P] Create performance validation suite for SC-002, SC-005, and dashboard p95 targets in backend/tests/performance/
- [X] T085 Run quickstart.md validation scenarios end-to-end
- [X] T086 Verify all state transitions use explicit transition handlers and emit auditor-readable events

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — starts immediately
- **Phase 2 (Foundational)**: Depends on Phase 1 — BLOCKS all user stories
- **Phase 3–6 (User Stories)**: All depend on Phase 2 completion
- **Phase 7 (Polish)**: Depends on all targeted user stories being complete

### User Story Dependencies

- **US1 (P1)**: Can start after Phase 2 — no dependencies on other stories
- **US2 (P2)**: Can start after Phase 2 — integrates with US1 case lifecycle but independently testable
- **US3 (P3)**: Can start after Phase 2 — integrates with US1/US2 case context but independently testable
- **US4 (P4)**: Can start after Phase 2 — integrates with US1/US2/US3 for full workflow but independently testable

### Within Each User Story

- Models before repositories
- Repositories before services
- Services before routes
- Backend before frontend pages
- Register routes and dependencies after implementation
- Commit after each task or logical group

---

## Parallel Execution Examples

### Phase 2: Foundational

```
# Group 1 (all [P], no cross-file deps):
T006, T007, T008, T009, T010 — Config, Cosmos client, base repo, exceptions, state machine

# Group 2 (after Group 1):
T011 — Transition guard (depends on T010)
T012, T013 — Audit model, case model (parallel, different files)
T018, T019, T020, T021, T022 — Auth, tenant, rate limit, MFA lockout (parallel, different files)

# Group 3 (after Group 2):
T014, T015, T016 — Case repo, audit repo, merchant profile repo (parallel, different files)

# Group 4 (after Group 3):
T017 — Audit writer (depends on T015)
T023 — Dependencies (depends on repos + middleware)

# Group 5 (after Group 4):
T024 — Main app entry point
T025, T026, T027 — Health route, merchant route, frontend shell (parallel)
```

### User Story 1

```
# Parallel: T028, T029, T032 — Case schemas, communication model, email adapter
# Sequential: T030 (comm repo) → T031 → T033 → T034 → T035 → T036
# Parallel: T037, T038, T039 — Frontend hooks + pages
```

### User Story 2

```
# Parallel: T040, T041 — Document model + schemas
# Sequential: T042 → T043 → T044 → T045 → T046 → T047 → T048 → T049
# Parallel: T050, T051 — Frontend pages
```

### User Story 3

```
# Parallel: T052, T053 — Review models + schemas
# Sequential: T054 → T055 → T056 → T057 → T058 → T059
# Parallel: T060, T061, T062 — Frontend hooks + pages
```

### User Story 4

```
# Parallel: T063, T064, T065, T066 — Exception model, audit schemas, archive repo, exception resolution repo
# Sequential: T067 → T068 → T069 → T070 → T071 → T072 → T073 → T074 → T075 → T076
# Parallel: T077, T078 — Frontend pages
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories; includes security controls)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test US1 independently (trigger → assign → remind → escalate → dashboard)
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → Foundation ready (security controls included from day one)
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Deploy/Demo
4. Add User Story 3 → Test independently → Deploy/Demo
5. Add User Story 4 → Test independently → Deploy/Demo
6. Complete Phase 7 → Go-live readiness

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. After foundational checkpoint:
   - Engineer A: US1 + US2 backend (cases, documents, Google Drive)
   - Engineer B: US3 + US4 backend (review, completion, Partner DB, audit)
   - Engineer C: Frontend (dashboard, merchant portal, maker/checker views)
3. Stories complete and integrate independently
4. Phase 7 polish as team effort

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- Each user story is independently completable and testable
- All file paths follow app-template flat layout conventions (no nested modules/)
- Backend: Python snake_case files, FastAPI routers, Pydantic models, async Cosmos DB SDK
- Frontend: TypeScript kebab-case files, React components, TanStack Query hooks
- Rate limiting and MFA lockout are foundational (Phase 2) per constitution — not deferrable to Polish
- Checker decision supports three outcomes: approve (→ Approved), reject (→ NeedsCorrection), reject_terminal (→ Rejected)
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
