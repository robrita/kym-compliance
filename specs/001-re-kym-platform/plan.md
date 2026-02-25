# Implementation Plan: GCash Re-KYM Centralized Compliance Platform

**Branch**: `001-re-kym-platform` | **Date**: 2026-02-21 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-re-kym-platform/spec.md`

## Summary

Build a centralized Re-KYM compliance platform that automates the end-to-end workflow — from case creation and merchant document submission through maker-checker review to Partner DB synchronization and immutable audit archival. The backend uses FastAPI (Python 3.11+) with Azure Cosmos DB NoSQL for all case, workflow, and audit data, and Google Drive API for merchant document storage. The frontend is a Vite + React + TypeScript SPA with role-specific dashboards for internal users and a secure merchant portal.

## Technical Context

**Language/Version**: Python 3.11+ (backend), TypeScript 5.3+ (frontend)
**Primary Dependencies**: FastAPI, Pydantic, azure-cosmos (async), google-api-python-client, google-auth (backend); React 18, TanStack Query, React Router, Tailwind CSS (frontend)
**Storage**: Azure Cosmos DB NoSQL (cases, audit, workflow state); Google Drive API (merchant document files)
**Testing**: pytest + pytest-asyncio (backend unit/integration/contract); Vitest (frontend unit); Playwright (frontend e2e)
**Target Platform**: Linux containers (Docker), Azure hosting
**Project Type**: web (frontend + backend)
**Performance Goals**: 99% of Partner DB syncs within 5 minutes of approval (SC-002); 95% of submission confirmations within 1 minute (SC-005); dashboard p95 response <2s
**Constraints**: Cosmos DB 2 MB item limit; Google Drive API rate limits (per-user and per-project quotas); 7-year immutable retention for archive packages
**Scale/Scope**: Multi-tenant merchant portal; internal Re-KYM team dashboards; 10 workflow states with guarded transitions; 4 user stories across 7 implementation phases

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **Compliance First**: ✅ PASS — Plan enforces Maker-Checker workflow (FR-010, FR-012), audit logging on every state transition (CR-002), 7-year immutable retention (CR-006), and MFA for merchant portal (FR-017). All compliance decisions require human approvers.
- **Automation Over Manual Intervention**: ✅ PASS — Case creation is trigger-automated (FR-001); reminders/escalations are scheduler-driven (FR-004, FR-021); document validation uses AI agents (FR-007); Partner DB sync is system-initiated (FR-013). No spreadsheet/email dependencies (CR-005).
- **Single Source of Truth**: ✅ PASS — Partner Database is the authoritative source for merchant Re-KYM status (CR-003). All workflow state lives in Cosmos DB; documents in Google Drive referenced by `storageObjectRef`. No shadow state in spreadsheets or email.
- **Maker-Checker**: ✅ PASS — Self-approval blocked by system guard (FR-012); separate maker/checker actors enforced and recorded (CR-001); exception recovery requires checker proposal + supervisor approval (FR-019).
- **Auditability by Design**: ✅ PASS — Append-only `AuditEvent` container in Cosmos DB with actor attribution, timestamps, from/to state, and hash chain. Every state transition, policy violation, throttle event, MFA lockout, and notification retry is captured (CR-002, CR-014–CR-017). Timeline replay via `/cases/{caseId}/audit-trail`.
- **Explicit State Transitions**: ✅ PASS — 10 states with guarded transition map; invalid transitions rejected by `TransitionGuardService`; no out-of-band mutations (CR-004). `Completed` reachable only via `Approved` + successful Partner DB sync.
- **Secure by Default**: ✅ PASS — Enterprise SSO for internal users (FR-016); MFA for merchants with lockout policy (FR-017, FR-022); strict tenant isolation at API, UI, Cosmos DB partition, and Google Drive folder levels (FR-018, CR-011); per-tenant/per-user rate limiting (FR-024); no email attachments for document exchange (CR-008 via secure upload).
- **AI Assistant Boundary**: ✅ PASS — Document Intelligence agents provide validation/recommendation only (CR-009); Email agents handle template selection and dispatch; final compliance decisions always require human Checker approval.
- **Human-Readable First**: ✅ PASS — Dashboard and audit timeline designed for compliance/audit users (CR-008); case evidence views reconstruct full lifecycle without technical interpretation (FR-015); quickstart includes compliance walkthrough runbook.

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── main.py                        # FastAPI app entry point (lifespan, CORS, routers)
│   ├── config.py                      # Settings (Cosmos DB, Google Drive, SSO, env vars)
│   ├── dependencies.py                # FastAPI dependency injection
│   ├── exceptions.py                  # Global exception handlers
│   ├── cosmos/
│   │   └── client.py                  # Singleton CosmosClient manager (async)
│   ├── models/                        # Pydantic domain models
│   │   ├── case.py                    # ReKymCase, MerchantProfile
│   │   ├── document.py                # DocumentSubmission
│   │   ├── review.py                  # ReviewRecord, ApprovalDecision
│   │   ├── audit.py                   # AuditEvent, ArchivePackage
│   │   ├── communication.py           # CommunicationEvent
│   │   └── exception_resolution.py    # ExceptionResolution
│   ├── schemas/                       # API request/response schemas
│   │   ├── case.py
│   │   ├── document.py
│   │   ├── review.py
│   │   └── audit.py
│   ├── repositories/                  # Cosmos DB data access layer
│   │   ├── base.py                    # Base async repository
│   │   ├── case.py
│   │   ├── merchant_profile.py
│   │   ├── document.py
│   │   ├── review.py
│   │   ├── communication.py
│   │   ├── exception_resolution.py
│   │   ├── audit.py
│   │   └── archive.py
│   ├── services/                      # Business logic and workflow services
│   │   ├── workflow/
│   │   │   ├── state_machine.py       # State enum, transition map, guards
│   │   │   ├── transition_guard.py    # Transition validation service
│   │   │   ├── maker_checker.py       # Maker-checker enforcement policy
│   │   │   ├── case_assignment.py     # Case assignment policy
│   │   │   ├── maker_review.py        # Maker review service
│   │   │   ├── checker_decision.py    # Checker decision service
│   │   │   ├── completion.py          # Completion orchestrator (Partner DB sync)
│   │   │   └── exception_recovery.py  # Exception proposal/approval service
│   │   ├── documents/
│   │   │   ├── upload_link.py         # Google Drive upload link generation
│   │   │   ├── versioning.py          # Document versioning service
│   │   │   └── validation.py          # Document completeness validation
│   │   ├── communications/
│   │   │   └── reminder_scheduler.py  # Reminder/escalation scheduler
│   │   ├── audit/
│   │   │   ├── audit_writer.py        # Append-only audit event writer
│   │   │   ├── archive_package.py     # Archive package service (immutable lock)
│   │   │   ├── archive_retention.py   # 7-year retention policy
│   │   │   └── compliance_export.py   # Compliance review export
│   │   └── security/
│   │       ├── rate_limit.py          # Per-tenant/per-user rate limiting
│   │       └── mfa_lockout.py         # Merchant MFA lockout policy
│   ├── routes/                        # FastAPI routers (API controllers)
│   │   ├── cases.py                   # Case CRUD, trigger, list/detail
│   │   ├── merchants.py               # Merchant profile CRUD
│   │   ├── documents.py               # Upload, validate, versions
│   │   ├── review.py                  # Maker review, checker decision
│   │   ├── completion.py              # Complete, exception propose/approve
│   │   ├── notifications.py           # Initial/reminder notifications
│   │   ├── audit.py                   # Audit trail, export
│   │   └── health.py                  # Health check endpoints
│   ├── integrations/
│   │   ├── partner_db/
│   │   │   ├── client.py              # Partner DB sync client
│   │   │   └── retry_policy.py        # Completion-sync retry (2 retries/10 min)
│   │   ├── google_drive/
│   │   │   ├── client.py              # Google Drive API client (service account)
│   │   │   └── folder_manager.py      # Per-merchant folder isolation
│   │   ├── sales_tracker/
│   │   │   └── scheduler.py           # Sales tracker ingestion scheduler
│   │   └── email/
│   │       └── provider.py            # Email provider adapter
│   ├── agents/                        # AI assistive agents
│   │   └── document_intelligence/
│   │       ├── required_doc_detector.py
│   │       └── validation_rules.py
│   ├── middleware/
│   │   ├── auth_policy.py             # SSO + merchant MFA auth middleware
│   │   ├── tenant_scope.py            # Tenant isolation guard
│   │   └── rate_limit.py              # Rate limiting middleware
│   └── lib/                           # Shared utilities
├── tests/
│   ├── unit/
│   ├── integration/
│   │   ├── workflow/
│   │   ├── documents/
│   │   ├── partner_db/
│   │   ├── audit/
│   │   └── security/
│   ├── contract/
│   └── performance/
├── scripts/
└── Dockerfile

frontend/
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── index.css
│   ├── components/                    # Shared UI components
│   ├── hooks/                         # Shared hooks
│   ├── services/                      # API client services
│   ├── types/                         # TypeScript type definitions
│   ├── theme/                         # Tailwind theme config
│   ├── pages/                         # Route-level pages
│   └── features/
│       ├── admin-dashboard/
│       │   ├── pages/
│       │   │   ├── rekym-dashboard.page.tsx
│       │   │   └── audit-log-viewer.page.tsx
│       │   └── components/
│       │       ├── workflow-status-board.tsx
│       │       └── workflow-history-timeline.tsx
│       ├── merchant-submission/
│       │   ├── pages/
│       │   │   └── document-submission.page.tsx
│       │   └── components/
│       │       └── document-version-history.tsx
│       ├── maker-dashboard/
│       │   └── pages/
│       │       └── maker-task-view.page.tsx
│       └── checker-dashboard/
│           └── pages/
│               └── checker-approval-view.page.tsx
├── tests/
│   ├── unit/
│   └── e2e/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── tailwind.config.js
├── playwright.config.ts
└── Dockerfile
```

**Structure Decision**: Web application with separate FastAPI Python backend and Vite React TypeScript frontend. Matches the existing app-template structure. Backend uses modular service/repository layers with Cosmos DB async SDK and Google Drive API integration. Frontend uses feature-based folder organization with role-specific dashboards.

## Complexity Tracking

> No constitution violations identified. All gates pass.
