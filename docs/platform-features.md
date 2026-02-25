# Re-KYM Compliance Platform — Features & Functionalities

GCash Re-KYM centralized compliance platform for merchant KYM (Know Your Merchant) re-verification. Maker-Checker workflow with full audit trail.

---

## Core Features

### 1. Case Management

#### Overview

Case management is the control point for the entire Re-KYM compliance workflow. Every merchant re-verification begins with a case and all downstream actions — notifications, document collection, review, approval, and archival — are scoped to that case.

#### Case Lifecycle — 10-State Workflow

Cases progress through a strict state machine with guarded transitions. No state can be skipped. Every state (except `Rejected`, `Completed`, and `Exception` itself) can transition to `Exception` for error recovery.

```
Due → Notified → AwaitingSubmission → UnderMakerReview → PendingCheckerReview
                                                              ↓           ↓
                                                      NeedsCorrection   Approved → Completed
                                                        (loops back       ↓
                                                       to Maker Review) Rejected (terminal)

Any non-terminal state → Exception (recoverable via two-step approval)
```

| State | Description | Next States |
|-------|-------------|-------------|
| **Due** | Case created, awaiting initial compliance notice | Notified, Exception |
| **Notified** | Merchant has been notified, awaiting submission window | AwaitingSubmission, Exception |
| **AwaitingSubmission** | Merchant is expected to submit documents | UnderMakerReview, Exception |
| **UnderMakerReview** | Maker is reviewing documents and assessing risk | PendingCheckerReview, Exception |
| **PendingCheckerReview** | Maker review complete, awaiting checker decision | Approved, NeedsCorrection, Rejected, Exception |
| **NeedsCorrection** | Checker sent case back for corrections | UnderMakerReview, Exception |
| **Approved** | Checker approved; ready for Partner DB sync | Completed, Exception |
| **Rejected** | Terminal rejection — case permanently closed | *(none — terminal)* |
| **Completed** | Partner DB synced, case finalized and archived | *(none — final)* |
| **Exception** | Error state (sync failure, delivery failure, etc.) | Restored to any non-terminal state via two-step recovery |

#### Case Creation & Triggers

Cases are created via `POST /cases/trigger` with two trigger types:

- **`schedule`** — merchant is due for periodic Re-KYM re-verification
- **`data_change`** — a merchant data change requires re-validation

**Duplicate prevention**: Before creating a case, the system checks for any existing active (non-terminal) case for the same merchant and trigger type. If one exists, the request returns `409 Conflict`.

On creation, the case receives:

| Field | Value |
|-------|-------|
| `caseId` | UUID v4 |
| `currentState` | `Due` |
| `ownerUserId` | Auto-assigned via `CaseAssignmentService` (currently `"system-auto-assign"`, extensible to round-robin or workload-based) |
| `dueAt` | Creation time + 30 days |
| `priority` | `"normal"` (upgradable to `"elevated"` or `"critical"`) |

An audit event is written immediately for the case creation.

#### Case Data Model

Each case is stored as a document in the `rekym-cases` Cosmos DB container, partitioned by `merchantId`:

| Field | Type | Description |
|-------|------|-------------|
| `caseId` | string | Unique case identifier |
| `merchantId` | string | Associated merchant (partition key) |
| `triggerType` | string | `"schedule"` or `"data_change"` |
| `currentState` | string | One of the 10 case states |
| `ownerUserId` | string | Assigned case owner |
| `dueAt` | datetime | Due date for completion |
| `priority` | string | `"normal"`, `"elevated"`, or `"critical"` |
| `createdAt` | datetime | When the case was created |
| `completedAt` | datetime? | When the case was completed (null until completion) |
| `latestReview` | object? | Denormalized maker review summary (makerUserId, riskTags, remarksSummary, submittedForCheckAt) |
| `latestDecision` | object? | Denormalized checker decision summary (checkerUserId, decision, reason, decidedAt) |
| `communicationStatus` | string? | Current notification delivery status |

The `latestReview` and `latestDecision` fields are **denormalized embeddings** — kept in sync on the case document for efficient reads, while full records are stored separately in `review-records` and `approval-decisions` containers.

#### Querying & Filtering

| Operation | Strategy |
|-----------|----------|
| Get case by ID + merchant | Point read within partition (most efficient) |
| List cases for a merchant | Partition-scoped query, ordered by `createdAt DESC` |
| List cases by state | Cross-partition query, ordered by `dueAt ASC` |
| Filtered list (state + merchant) | Dynamic WHERE clause — uses partition key when `merchantId` is provided |
| Check for active duplicates | Count query for non-terminal cases within partition |

#### Transition Guards & Business Rules

All state transitions are validated by the `TransitionGuardService` before execution:

| Rule | Enforcement | Error |
|------|-------------|-------|
| Only valid transitions allowed | Checked against `TRANSITION_MAP` | `422 Invalid Transition` |
| No transitions from terminal states | `Rejected` and `Completed` block all exits | `422 Invalid Transition` |
| No duplicate active cases | `has_active_case()` count check before creation | `409 Conflict` |
| Tenant isolation | `TenantScopeGuard` on every endpoint — merchant users see only their own data | `403 Forbidden` |

#### Exception Recovery (Two-Step)

When a case enters `Exception` (e.g., Partner DB sync failure or notification delivery failure), recovery requires dual authorization:

1. **Checker proposes** — specifies a `targetState` from the allowed restore targets (`Due` through `Approved`) with a written reason
2. **Supervisor approves** — must be a different person than the proposing checker; stamps the approval and restores the case to the proposed state

Both actions are recorded as audit events with full actor/reason/timestamp attribution.

#### API Endpoints

| Method | Path | Status | Description |
|--------|------|--------|-------------|
| `POST` | `/cases/trigger` | 201 / 409 | Create a new case |
| `GET` | `/cases` | 200 | List cases (optional `?state=` and `?merchantId=` filters) |
| `GET` | `/cases/{caseId}` | 200 | Get a single case with review/decision details |
| `POST` | `/cases/{caseId}/complete` | 200 / 502 | Complete case with Partner DB sync |
| `POST` | `/cases/{caseId}/exception/propose` | 200 | Propose exception restoration |
| `POST` | `/cases/{caseId}/exception/approve-restore` | 200 | Approve exception restoration |

### 2. Maker-Checker Review (Four-Eyes Principle)

- **Maker review** — submits risk tags + remarks, transitions case to `PendingCheckerReview`
- **Checker decision** — approve, reject (correction loop), or terminal reject
- **Self-approval prevention** — if the checker is the same as the maker, the action is denied and logged as a policy violation
- Strict state machine with guarded transitions; no state can be skipped

### 3. Document Handling

- Secure **Google Drive upload link** generation with 1-hour expiry and per-case folder isolation
- **Document validation** — checks completeness, zero-byte files, MIME types (PDF/JPEG/PNG only)
- **Version history** — monotonic versioning with Google Drive revision tracking

### 4. Notifications & Reminders

- **Initial notice** and **reminder emails** to merchants via email provider (SendGrid/SES in prod, log-only in dev)
- Retry with exponential backoff (5/10/15 min, max 3 attempts)
- Persistent failure moves case to `Exception` and alerts Maker + Supervisor

### 5. Completion & Partner DB Sync

- On checker approval, orchestrates **synchronous Partner DB update** with the validated Re-KYM status
- Retry policy: 2 retries within 10 min (1 min + 5 min backoff)
- On unresolved failure, case stays in `Exception` state

### 6. Exception Recovery

- Two-step process: **Checker proposes** restoring to a prior valid state → **Supervisor approves** (must be a different person)
- Full auditability of proposal reason, target state, and approval timestamps

### 7. Audit Trail

- **Append-only, SHA-256 hash-chained** audit events — each event's hash includes the previous event's hash for tamper evidence
- Records every state transition, actor, timestamp, action reason
- **Replayable timeline** view and **compliance export** (JSON or CSV)

### 8. Archival & Retention

- On completion, creates an **immutable archive package**: locks Google Drive docs to read-only, records artifact manifest
- **7-year retention** policy with expiration tracking

---

## Security & Cross-Cutting Concerns

| Concern | Implementation |
|---------|---------------|
| **Authentication** | JWT/SSO for internal users; header-based dev mode (`X-User-Id`, `X-User-Type`, etc.) |
| **Tenant Isolation** | Merchant users can only access their own `merchantId`'s data; enforced at middleware layer |
| **Rate Limiting** | ASGI middleware with sliding window — tenant: 120/min, 3000/hr; user: 30/min, 600/hr; returns `429 + Retry-After` |
| **MFA Lockout** | 5 failed attempts → 30-minute lock for merchant accounts |
| **CORS** | Configurable origins from settings |

---

## External Integrations

| Integration | Purpose |
|-------------|---------|
| **Google Drive** | Document storage with per-merchant folder isolation, file metadata, revision tracking, read-only locking for archival |
| **Email (SendGrid/SES)** | Sending compliance notices and reminders |
| **Partner DB** | Synchronizing approved Re-KYM status as the source of truth |
| **Sales Tracker** | Ingesting merchant data to detect Re-KYM triggers (currently stubbed) |

---

## API Endpoints

### Health

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Basic health check |

### Cases

| Method | Path | Description |
|--------|------|-------------|
| POST | `/cases/trigger` | Create a Re-KYM case from schedule or data-change trigger |
| GET | `/cases` | List cases with optional `state` and `merchantId` filters |
| GET | `/cases/{caseId}` | Get a single case by ID |

### Merchants

| Method | Path | Description |
|--------|------|-------------|
| GET | `/merchants` | List merchant profiles (tenant-scoped for merchants) |
| GET | `/merchants/{merchantId}` | Get a specific merchant profile |

### Notifications

| Method | Path | Description |
|--------|------|-------------|
| POST | `/cases/{caseId}/notifications/initial` | Send initial Re-KYM compliance notice |
| POST | `/cases/{caseId}/notifications/reminder` | Send reminder/escalation email |

### Documents

| Method | Path | Description |
|--------|------|-------------|
| POST | `/cases/{caseId}/documents/upload-link` | Generate a scoped Google Drive upload URL |
| GET | `/cases/{caseId}/documents` | List all document submissions with version history |
| POST | `/cases/{caseId}/documents/validate` | Run document completeness/consistency validation |

### Review

| Method | Path | Description |
|--------|------|-------------|
| POST | `/cases/{caseId}/maker-review` | Maker submits review package (risk tags + remarks) |
| POST | `/cases/{caseId}/checker-decision` | Checker approves, rejects, or terminally rejects |

### Completion & Exception Recovery

| Method | Path | Description |
|--------|------|-------------|
| POST | `/cases/{caseId}/complete` | Orchestrate completion with Partner DB sync |
| POST | `/cases/{caseId}/exception/propose` | Checker proposes exception restoration |
| POST | `/cases/{caseId}/exception/approve-restore` | Supervisor approves exception restoration |

### Audit Trail

| Method | Path | Description |
|--------|------|-------------|
| GET | `/cases/{caseId}/audit-trail` | Retrieve replayable audit event timeline |
| GET | `/cases/{caseId}/audit-trail/export` | Export audit timeline as JSON or CSV |

---

## Domain Models (Cosmos DB)

| Model | Partition Key | Description |
|-------|--------------|-------------|
| **MerchantProfile** | `merchantId` | Legal name, contact email, status, risk tier, last Re-KYM completion date |
| **ReKymCase** | `merchantId` | Case lifecycle: trigger type, current state, owner, due date, priority, embedded latest review + decision |
| **ReviewRecord** | `caseId` | Maker's risk tags, remarks, submission timestamp |
| **ApprovalDecision** | `caseId` | Checker's decision (approve/reject/reject_terminal), reason, timestamp |
| **AuditEvent** | `caseId` | Actor, action, state transition, metadata, SHA-256 hash chain |
| **DocumentSubmission** | `caseId` | File metadata, version number, completeness status, Google Drive reference, validation findings |
| **CommunicationEvent** | `caseId` | Template, recipient, channel, delivery status, retry count, failure reason |
| **ArchivePackage** | `caseId` | Lock timestamp, 7-year retention date, artifact manifest, event/document counts |
| **ExceptionResolution** | `caseId` | Proposer, approver, proposal reason, target state, approval timestamp |

---

## Frontend (React + TypeScript)

| Route | Page | Description |
|-------|------|-------------|
| `/` | **Dashboard** | Stat cards (active, pending, completed, exceptions), cases-by-state badges, recent cases table |
| `/cases` | **Cases** | Live workflow status board (kanban-style) grouped by state |
| `/maker` | **Maker View** | Form for risk tag + remarks submission |
| `/checker` | **Checker View** | Review summary + approve/reject/terminal-reject decision form |
| `/submissions` | **Document Submission** | Merchant-facing form for generating upload links |
| `/audit` | **Audit Log** | Case ID search → vertical timeline of all audit events with JSON/CSV export |

### Frontend Stack

- **React 18 + TypeScript** with Vite
- **TanStack Query** for server-state management (30s stale time)
- **Tailwind CSS** with GCash theme tokens and light/dark mode
- **React Router** for client-side routing
- Centralized `apiFetch<T>()` API client

---

## Infrastructure

- **Azure Cosmos DB** — Primary NoSQL datastore, partitioned by `merchantId` or `caseId`, singleton async client
- **Docker Compose** — FastAPI + React + Cosmos Emulator containerized deployment
- **Azure Functions** — Scheduled function support via `function_app.py`
- **Layered architecture** — Route → Service → Repository → Cosmos DB (no layer skipping)
