# Re-KYM Compliance Walkthrough Runbook

## Purpose

Step-by-step guide for validating the Re-KYM platform compliance controls in a test environment.

## Prerequisites

- Backend running on `http://localhost:8000`
- Frontend running on `http://localhost:5173`
- Cosmos DB cloud account accessible (COSMOS_ENDPOINT configured)

## Scenario 1: Full Case Lifecycle (Happy Path)

### Step 1: Create Case Trigger

```bash
curl -X POST http://localhost:8000/api/v1/cases/trigger \
  -H "Content-Type: application/json" \
  -H "X-User-Id: system-scheduler" \
  -H "X-User-Type: internal" \
  -d '{"merchantId": "M-001", "triggerType": "schedule"}'
```

Expected: 201 with `currentState: "Due"`

### Step 2: Send Initial Notification

```bash
curl -X POST http://localhost:8000/api/v1/cases/{caseId}/notifications/initial \
  -H "X-User-Id: system-scheduler" \
  -H "X-User-Type: internal"
```

Expected: 202 accepted

### Step 3: Generate Upload Link (Merchant)

```bash
curl -X POST http://localhost:8000/api/v1/cases/{caseId}/documents/upload-link \
  -H "Content-Type: application/json" \
  -H "X-User-Id: maker-user-1" \
  -H "X-User-Type: internal" \
  -d '{"fileName": "kyc-docs.pdf", "mimeType": "application/pdf"}'
```

Expected: 200 with `uploadUrl`, `googleDriveFileId`, `expiresAt`

### Step 4: Maker Review

```bash
curl -X POST http://localhost:8000/api/v1/cases/{caseId}/maker-review \
  -H "Content-Type: application/json" \
  -H "X-User-Id: maker-user-1" \
  -H "X-User-Type: internal" \
  -d '{"riskTags": ["standard"], "remarks": "Documents complete and verified"}'
```

Expected: 200, state → `PendingCheckerReview`

### Step 5: Checker Decision (Approve)

```bash
curl -X POST http://localhost:8000/api/v1/cases/{caseId}/checker-decision \
  -H "Content-Type: application/json" \
  -H "X-User-Id: checker-user-1" \
  -H "X-User-Type: internal" \
  -d '{"decision": "approve", "reason": "All documents verified and complete"}'
```

Expected: 200, state → `Approved`

### Step 6: Complete Case

```bash
curl -X POST http://localhost:8000/api/v1/cases/{caseId}/complete \
  -H "X-User-Id: system" \
  -H "X-User-Type: internal"
```

Expected: 200, state → `Completed`, `partnerDbRef` returned

### Step 7: View Audit Trail

```bash
curl http://localhost:8000/api/v1/cases/{caseId}/audit-trail \
  -H "X-User-Id: compliance-officer" \
  -H "X-User-Type: internal"
```

Expected: Ordered array of all audit events with hash chain

## Scenario 2: Self-Approval Prevention

Submit maker review as "user-A", then attempt checker decision as "user-A".

Expected: 409 Policy Violation — self-approval blocked and logged as audit event.

## Scenario 3: Correction Loop

1. Maker submits review
2. Checker rejects with `decision: "reject"` and actionable reason
3. State → `NeedsCorrection`
4. Internal operations team updates and re-uploads required documents
5. Maker reviews again → Checker approves

## Scenario 4: Exception Recovery

1. Complete steps 1-5 (get to Approved)
2. Simulate Partner DB failure → state = `Exception`
3. Checker proposes restoration:

```bash
curl -X POST http://localhost:8000/api/v1/cases/{caseId}/exception/propose \
  -H "Content-Type: application/json" \
  -H "X-User-Id: checker-user-1" \
  -H "X-User-Type: internal" \
  -d '{"reason": "Partner DB was temporarily down", "targetState": "Approved"}'
```

4. Supervisor approves (must be different user):

```bash
curl -X POST http://localhost:8000/api/v1/cases/{caseId}/exception/approve-restore \
  -H "Content-Type: application/json" \
  -H "X-User-Id: supervisor-user-1" \
  -H "X-User-Type: internal" \
  -d '{"approvalReason": "Confirmed Partner DB is back online"}'
```

Expected: State restored to `Approved`, audit trail records both proposal and approval.

## Scenario 5: Audit Export

```bash
# JSON export
curl http://localhost:8000/api/v1/cases/{caseId}/audit-trail/export?format=json \
  -H "X-User-Id: compliance-officer" -H "X-User-Type: internal"

# CSV export
curl http://localhost:8000/api/v1/cases/{caseId}/audit-trail/export?format=csv \
  -H "X-User-Id: compliance-officer" -H "X-User-Type: internal"
```

## Validation Checklist

- [ ] All state transitions logged with actor attribution
- [ ] Self-approval blocked with policy violation audit event
- [ ] Internal-only authentication enforced
- [ ] Rate limiting returns 429 with Retry-After header
- [ ] Hash chain is continuous (each event hashes with previous)
- [ ] Correction loop maintains version history
- [ ] Exception recovery requires two distinct actors
- [ ] Archive packages set Google Drive files to read-only
