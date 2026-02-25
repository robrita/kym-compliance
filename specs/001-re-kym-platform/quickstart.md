# Quickstart — GCash Re-KYM Platform

## Purpose
Validate end-to-end workflow behavior for core compliance controls before implementation scaling.

## Tech Stack
- **Backend**: FastAPI (Python 3.11+), Azure Cosmos DB NoSQL (async SDK), Google Drive API
- **Frontend**: Vite + React 18 + TypeScript + Tailwind CSS + TanStack Query
- **Testing**: pytest + pytest-asyncio (backend), Vitest (frontend unit), Playwright (frontend e2e)
- **Infrastructure**: Docker Compose (local dev), Azure hosting (production)

## Prerequisites
- Feature branch: `001-re-kym-platform`
- Spec + plan + contracts available under `specs/001-re-kym-platform/`
- Python 3.11+ with `uv` package manager
- Node.js 18+ with `npm`
- Azure Cosmos DB Emulator running locally (or Cosmos DB connection string)
- Google Cloud service account with Drive API enabled and credentials JSON
- Test identities:
  - Internal Maker account (enterprise SSO)
  - Internal Checker account (enterprise SSO)
  - Compliance Supervisor account (enterprise SSO)
  - Merchant portal account (MFA)

## Local Development Setup

### Backend
```bash
cd backend
uv sync                              # Install Python dependencies
cp .env.example .env                  # Configure Cosmos DB + Google Drive credentials
uvicorn src.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev                           # Vite dev server on port 5173
```

### Docker Compose (full stack)
```bash
docker-compose up --build             # Backend + Frontend + Cosmos Emulator
```

## Scenario 1 — Core Workflow + Dashboard (Rollout Phase 1)
1. Trigger a case via schedule (`POST /cases/trigger`).
2. Confirm case appears in internal dashboard with state `Due`/`Notified`.
3. Send initial notice and reminder (`/cases/{caseId}/notifications/initial`, `/cases/{caseId}/notifications/reminder`).
4. Submit merchant documents via Google Drive secure upload link (`POST /cases/{caseId}/documents/upload-link`).
5. Execute maker review, then checker decision approval.
6. Execute completion and verify synchronous Partner DB update succeeded.
7. Verify archive package is locked and audit timeline is replayable.

Expected outcomes:
- No manual tracker dependency.
- No self-approval path available.
- `Completed` reached only after Partner DB sync success.
- Documents stored in Google Drive with file IDs tracked in Cosmos DB.

## Scenario 2 — AI Validation + Email Automation (Rollout Phase 2)
1. Submit incomplete and inconsistent document set via Google Drive upload.
2. Run document validation endpoint (`POST /cases/{caseId}/documents/validate`) and inspect findings.
3. Confirm Email Agent selects approved templates and dispatches correction reminders.
4. Resubmit corrected documents and verify version history preservation in both Cosmos DB and Google Drive revisions.

Expected outcomes:
- AI outputs are assistive (validation/recommendation only).
- Human Maker/Checker decisions remain authoritative.
- All communication events are visible in case timeline.
- Document version history is monotonic and auditable.

## Scenario 3 — Exception and Recovery Controls
1. Simulate Partner DB sync failure during `POST /cases/{caseId}/complete`.
2. Verify case transitions to `Exception` with recorded failure reason.
3. Submit exception restoration proposal as assigned Checker (`POST /cases/{caseId}/exception/propose`).
4. Approve restoration as Compliance Supervisor (`POST /cases/{caseId}/exception/approve-restore`).
5. Verify case returns to prior valid state and can reattempt completion.

Expected outcomes:
- Dual authorization enforced for exception recovery.
- All proposal/approval events are attributable and time-stamped.
- Audit timeline remains contiguous and human-readable.

## Security Validation Checklist
- Merchant user can access only own cases and documents (Cosmos DB `merchantId` partition + Google Drive folder isolation).
- Internal users authenticate only through enterprise SSO.
- Merchant login requires MFA.
- Direct Cosmos DB or Google Drive access is blocked for end users.
- API and UI enforce RBAC and tenant checks consistently.
- Rate limiting returns 429 and logs throttle events.

## Evidence to Capture
- Case timeline export from trigger to completion (`GET /cases/{caseId}/audit-trail/export`).
- Partner DB sync request/response record for approved completion.
- Audit log entries for maker review, checker decision, and exception recovery approvals.
- Archive lock timestamp and retention metadata (7-year policy).
- Google Drive file IDs and revision history for document submissions.

## Compliance Walkthrough Runbook

### Walkthrough Steps
1. Select one case in `Completed` and one case in `Exception` state.
2. Replay audit timeline end-to-end for each selected case.
3. Verify maker-checker separation and denied self-approval evidence where applicable.
4. Validate completion retry/exception behavior against recorded timestamps.
5. Export compliance timeline and archive metadata for reviewer sign-off.

### Required Outputs
- Human-readable timeline export for each walkthrough case.
- Partner DB completion synchronization evidence with correlation IDs.
- Exception restoration evidence showing checker proposal and supervisor approval.
- Archive retention metadata proving immutable lock and 7-year policy.
- Google Drive archive folder permissions confirming read-only lock.

### Review Roles
- Maker: validates review and correction evidence completeness.
- Checker: validates decision rationale and transition integrity.
- Compliance Supervisor: validates exception controls and approval chain.
- Auditor/Operations Reviewer: validates readability and evidence sufficiency.
