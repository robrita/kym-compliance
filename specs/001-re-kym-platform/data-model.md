# Data Model — GCash Re-KYM Platform

> **Database**: Azure Cosmos DB NoSQL API
> **Document Storage**: Google Drive API
> **Conventions**: `camelCase` field names; `id` is Cosmos DB-required unique identifier per container; partition keys chosen for query co-location and tenant isolation.

---

## Container: `merchant-profiles`

**Partition Key**: `/merchantId`

### Document: MerchantProfile
- Fields:
  - `id` (string, unique, Cosmos DB document ID = `merchantId`)
  - `merchantId` (string, unique, immutable, partition key)
  - `legalName` (string, required)
  - `contactEmail` (string, required, validated)
  - `status` (string, enum: `active`, `suspended`, `closed`)
  - `riskTier` (string, enum: `low`, `medium`, `high`)
  - `lastReKymCompletedAt` (string, ISO 8601 datetime, nullable)
  - `_ts` (number, Cosmos DB system timestamp)
- Relationships:
  - One `MerchantProfile` → many `ReKymCase` (via `merchantId` in `rekym-cases` container)
- Notes:
  - Small document; no embedding needed. Referenced by `merchantId` from cases.

---

## Container: `rekym-cases`

**Partition Key**: `/merchantId`

### Document: ReKymCase
- Fields:
  - `id` (string, unique, Cosmos DB document ID = `caseId`)
  - `caseId` (string, unique)
  - `merchantId` (string, partition key, foreign reference to `merchant-profiles`)
  - `triggerType` (string, enum: `schedule`, `data_change`)
  - `currentState` (string, enum: `Due`, `Notified`, `AwaitingSubmission`, `UnderMakerReview`, `PendingCheckerReview`, `NeedsCorrection`, `Approved`, `Rejected`, `Completed`, `Exception`)
  - `ownerUserId` (string, required)
  - `dueAt` (string, ISO 8601 datetime, required)
  - `priority` (string, enum: `normal`, `elevated`, `critical`)
  - `createdAt` (string, ISO 8601 datetime, required)
  - `completedAt` (string, ISO 8601 datetime, nullable)
  - `latestReview` (embedded object, nullable) — denormalized summary:
    - `makerUserId` (string)
    - `riskTags` (array of strings)
    - `remarksSummary` (string, truncated to 500 chars)
    - `submittedForCheckAt` (string, ISO 8601 datetime)
  - `latestDecision` (embedded object, nullable) — denormalized summary:
    - `checkerUserId` (string)
    - `decision` (string, enum: `approve`, `reject`, `reject_terminal`)
    - `reason` (string, truncated to 500 chars)
    - `decidedAt` (string, ISO 8601 datetime)
  - `communicationStatus` (string, nullable) — latest delivery status summary
  - `_ts` (number, Cosmos DB system timestamp)
- Relationships:
  - One `ReKymCase` → many `DocumentSubmission` (via `caseId` in `documents` container)
  - One `ReKymCase` → many `CommunicationEvent` (via `caseId` in `communication-events` container)
  - One `ReKymCase` → many `AuditEvent` (via `caseId` in `audit-events` container)
- Validation rules:
  - State transitions must match transition policy (enforced by `TransitionGuardService`).
  - `Completed` requires successful synchronous Partner DB update response.
  - Duplicate active case for same `merchantId` + `triggerType` is rejected.
- Notes:
  - `latestReview` and `latestDecision` are embedded for dashboard read optimization (avoids cross-container queries). Full records live in dedicated containers.
  - Partitioned by `merchantId` to co-locate all cases for a merchant and enable tenant-scoped queries.

---

## Container: `documents`

**Partition Key**: `/caseId`

### Document: DocumentSubmission
- Fields:
  - `id` (string, unique, Cosmos DB document ID = `submissionId`)
  - `submissionId` (string, unique)
  - `caseId` (string, partition key, foreign reference to `rekym-cases`)
  - `merchantId` (string, required, for tenant isolation validation)
  - `submittedByMerchantId` (string, required)
  - `versionNumber` (number, required, monotonic per case)
  - `completenessStatus` (string, enum: `complete`, `incomplete`, `invalid`)
  - `storageObjectRef` (string, required) — Google Drive file ID
  - `googleDriveRevisionId` (string, nullable) — Google Drive revision ID for version tracking
  - `fileName` (string, required)
  - `mimeType` (string, required)
  - `fileSizeBytes` (number, required)
  - `submittedAt` (string, ISO 8601 datetime, required)
  - `validationFindings` (array of strings, nullable) — AI validation findings
  - `_ts` (number, Cosmos DB system timestamp)
- Validation rules:
  - Merchant can access only own submissions (enforced by `merchantId` check).
  - New versions cannot overwrite prior document versions (append-only with monotonic `versionNumber`).
  - `storageObjectRef` must be a valid Google Drive file ID in the merchant's designated folder.
- Notes:
  - Partitioned by `caseId` to co-locate all document versions for a case (version timeline queries).
  - Google Drive file revisions API used for file-level versioning; `versionNumber` provides application-level ordering.

---

## Container: `review-records`

**Partition Key**: `/caseId`

### Document: ReviewRecord
- Fields:
  - `id` (string, unique, Cosmos DB document ID = `reviewId`)
  - `reviewId` (string, unique)
  - `caseId` (string, partition key, foreign reference to `rekym-cases`)
  - `makerUserId` (string, required)
  - `riskTags` (array of strings, required)
  - `remarks` (string, required)
  - `submittedForCheckAt` (string, ISO 8601 datetime, required)
  - `_ts` (number, Cosmos DB system timestamp)
- Validation rules:
  - Maker cannot be checker approver on same case.

---

## Container: `approval-decisions`

**Partition Key**: `/caseId`

### Document: ApprovalDecision
- Fields:
  - `id` (string, unique, Cosmos DB document ID = `decisionId`)
  - `decisionId` (string, unique)
  - `caseId` (string, partition key, foreign reference to `rekym-cases`)
  - `checkerUserId` (string, required)
  - `decision` (string, enum: `approve`, `reject`, `reject_terminal`)
  - `reason` (string, required)
  - `decidedAt` (string, ISO 8601 datetime, required)
  - `_ts` (number, Cosmos DB system timestamp)
- Validation rules:
  - Reject requires actionable reason.
  - Approve forbidden if checker equals maker of active review.

---

## Container: `exception-resolutions`

**Partition Key**: `/caseId`

### Document: ExceptionResolution
- Fields:
  - `id` (string, unique, Cosmos DB document ID = `resolutionId`)
  - `resolutionId` (string, unique)
  - `caseId` (string, partition key, foreign reference to `rekym-cases`)
  - `proposedByCheckerUserId` (string, required)
  - `approvedBySupervisorUserId` (string, required)
  - `proposalReason` (string, required)
  - `approvedAt` (string, ISO 8601 datetime, required)
  - `targetState` (string, enum from allowed prior states)
  - `_ts` (number, Cosmos DB system timestamp)
- Validation rules:
  - Proposal and approval actors must be distinct.
  - Restore transition cannot execute without approved resolution record.

---

## Container: `communication-events`

**Partition Key**: `/caseId`

### Document: CommunicationEvent
- Fields:
  - `id` (string, unique, Cosmos DB document ID = `eventId`)
  - `eventId` (string, unique)
  - `caseId` (string, partition key, foreign reference to `rekym-cases`)
  - `templateId` (string, required)
  - `recipient` (string, required)
  - `channel` (string, enum: `email`)
  - `deliveryStatus` (string, enum: `queued`, `sent`, `delivered`, `failed`)
  - `retryCount` (number, default 0)
  - `lastRetryAt` (string, ISO 8601 datetime, nullable)
  - `failureReason` (string, nullable)
  - `occurredAt` (string, ISO 8601 datetime, required)
  - `_ts` (number, Cosmos DB system timestamp)

---

## Container: `audit-events`

**Partition Key**: `/caseId`

### Document: AuditEvent
- Fields:
  - `id` (string, unique, Cosmos DB document ID = `auditEventId`)
  - `auditEventId` (string, unique)
  - `caseId` (string, partition key, foreign reference to `rekym-cases`)
  - `actorType` (string, enum: `user`, `system_agent`)
  - `actorId` (string, required)
  - `action` (string, required)
  - `fromState` (string, nullable)
  - `toState` (string, nullable)
  - `reason` (string, nullable)
  - `metadata` (object, nullable) — additional context (throttle details, MFA event info, etc.)
  - `occurredAt` (string, ISO 8601 datetime, required)
  - `hash` (string, required) — integrity hash for append-only verification
  - `_ts` (number, Cosmos DB system timestamp)
- Validation rules:
  - Append-only writes (no updates or deletes).
  - Event ordering preserved per case (ordered by `occurredAt`).
  - Hash chain links to previous event for tamper detection.
- Notes:
  - Partitioned by `caseId` for efficient timeline replay queries.
  - No TTL — retained indefinitely (7-year policy enforced at application level via archive).

---

## Container: `archive-packages`

**Partition Key**: `/caseId`

### Document: ArchivePackage
- Fields:
  - `id` (string, unique, Cosmos DB document ID = `archiveId`)
  - `archiveId` (string, unique)
  - `caseId` (string, partition key, foreign reference to `rekym-cases`)
  - `lockedAt` (string, ISO 8601 datetime, required)
  - `retentionUntil` (string, ISO 8601 datetime, required)
  - `artifactManifestRef` (string, required) — Google Drive folder ID containing archived files
  - `auditEventCount` (number, required) — count of audit events at archive time
  - `documentVersionCount` (number, required) — count of document versions at archive time
  - `_ts` (number, Cosmos DB system timestamp)
- Validation rules:
  - `retentionUntil` = `lockedAt` + 7 years.
  - Locked artifacts are immutable (Google Drive files marked read-only; Cosmos DB items protected by application-level write guard).
  - No TTL set — retention enforced by application policy.

---

## Google Drive Folder Structure

```
Re-KYM Documents/                      # Shared Drive root
├── merchants/
│   ├── {merchantId}/                   # Per-merchant isolation folder
│   │   ├── active/                     # Current submissions
│   │   │   └── {caseId}/              # Per-case folder
│   │   │       ├── doc-v1.pdf
│   │   │       └── doc-v2.pdf
│   │   └── archive/                    # Completed case archives (read-only)
│   │       └── {caseId}/
│   │           └── ... (locked files)
```

- Service account owns the Shared Drive; per-merchant folders enforce tenant isolation.
- Archive folders are set to read-only via Google Drive permissions API after case completion.
- File IDs stored as `storageObjectRef` in `DocumentSubmission` documents.

---

## State Transition Rules

- Allowed transitions:
  - `Due` → `Notified`
  - `Notified` → `AwaitingSubmission`
  - `AwaitingSubmission` → `UnderMakerReview`
  - `UnderMakerReview` → `PendingCheckerReview`
  - `PendingCheckerReview` → `Approved`
  - `PendingCheckerReview` → `NeedsCorrection`
  - `PendingCheckerReview` → `Rejected` (terminal — permanent non-compliance)
  - `NeedsCorrection` → `UnderMakerReview`
  - `Approved` → `Completed` (only after synchronous Partner DB success)
  - Any active state → `Exception`
  - `Exception` → prior valid state (Checker proposal + Supervisor approval)
- Prohibited transitions:
  - Any transition to `Completed` without `Approved`
  - Any transition from `Rejected` (terminal state)
  - Any maker-authored case approval by same user
  - Any direct status mutation outside workflow service

---

## Cosmos DB Design Notes

- **Partition key strategy**: `merchantId` for cases/profiles (tenant queries); `caseId` for everything else (timeline/lifecycle queries per case).
- **Embedding vs referencing**: Latest review/decision summaries embedded in case document for dashboard reads; full records in separate containers for audit completeness.
- **Item size**: All documents well under 2 MB limit. Document files stored in Google Drive, only metadata in Cosmos DB.
- **Indexing**: Default indexing policy; consider composite indexes on `currentState` + `dueAt` for dashboard queries.
- **No cross-partition joins**: All queries designed to target single partition key or use change feed for cross-container correlation.
