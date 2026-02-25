# Phase 0 Research — GCash Re-KYM Platform

## Decision 1: Architecture split into web frontend + backend services
- Decision: Use separate frontend and backend service layers with role-specific dashboards and a workflow-centric API.
- Rationale: Supports strong role separation, clearer security boundaries, and independent scaling of UI vs orchestration paths.
- Alternatives considered:
  - Monolith-only app: simpler start but weaker bounded contexts for compliance controls.
  - Backend-for-frontend per role: stronger isolation but unnecessary complexity for initial rollout.

## Decision 2: Backend framework — FastAPI (Python)
- Decision: Use FastAPI (Python 3.11+) as the backend framework with async support.
- Rationale: Already used in the existing app-template; proven async Cosmos DB integration via `azure-cosmos` SDK; native Pydantic validation aligns with strong typing for compliance domain models; well-suited for workflow orchestration services.
- Alternatives considered:
  - Node.js/Express: viable but switches language ecosystem and loses existing Python infrastructure.
  - Django REST Framework: heavier, synchronous by default, less natural for async Cosmos DB patterns.
  - .NET/ASP.NET: stronger enterprise story but higher team ramp-up cost.

## Decision 3: Frontend framework — Vite + React + TypeScript
- Decision: Use Vite as the build tool with React 18, TypeScript, Tailwind CSS, and TanStack Query for data fetching.
- Rationale: Already established in the app-template frontend; fast HMR for development; TypeScript provides compile-time safety for role-based UI logic; Playwright for e2e testing.
- Alternatives considered:
  - Next.js: SSR unnecessary for internal/merchant portal SPA.
  - Angular: higher boilerplate, existing team velocity with React.
  - Vue: viable but React + existing project structure preferred.

## Decision 4: Database — Azure Cosmos DB NoSQL
- Decision: Use Azure Cosmos DB NoSQL API as the primary database for all case, document, audit, and workflow data.
- Rationale: Already integrated in app-template; schemaless document model suits heterogeneous compliance entities; hierarchical partition keys enable tenant isolation at the data layer; built-in TTL for retention policies.
- Partition strategy:
  - `rekym-cases` container: partition key `/merchantId` — co-locates all cases for a merchant.
  - `audit-events` container: partition key `/caseId` — co-locates all audit events for timeline replay.
  - `documents` container: partition key `/caseId` — co-locates submission versions per case.
  - `archive-packages` container: partition key `/caseId` — immutable locked artifacts per case.
- Cosmos DB best practices applied:
  - Singleton `CosmosClient` via lifespan manager (existing pattern).
  - Async SDK for all database operations.
  - Embed small related data (e.g., latest review summary in case document) to minimize cross-partition reads.
  - Reference large/versioned data (documents, audit trails) via separate containers.
  - Avoid low-cardinality partition keys (never partition by `state` or `priority`).
  - Handle 429 responses with built-in retry-after logic.
- Alternatives considered:
  - PostgreSQL: strong relational model but requires schema migrations; less natural for heterogeneous audit/document payloads.
  - MongoDB Atlas: viable NoSQL but loses Azure-native integration, diagnostics, and existing infra.
  - DynamoDB: AWS-native; adds cross-cloud complexity.

## Decision 5: Document storage — Google Drive API
- Decision: Use Google Drive API for merchant document storage, upload, versioning, and retrieval.
- Rationale: User requirement specifies Google Drive as the storage backend. Google Drive provides built-in file versioning, shared drive isolation for tenant separation, and OAuth 2.0 for secure access.
- Integration pattern:
  - Backend generates scoped upload URLs or uses service account to manage files on behalf of merchants.
  - Files organized by shared drive or folder-per-merchant for tenant isolation.
  - Google Drive file IDs stored as `storageObjectRef` in Cosmos DB `DocumentSubmission` items.
  - Version history tracked via Google Drive file revisions API + monotonic version counter in Cosmos DB.
  - Service account with domain-wide delegation for server-side operations; merchant-facing upload via short-lived signed/scoped tokens.
- Alternatives considered:
  - Azure Blob Storage: native Azure integration, simpler SAS tokens, but user explicitly chose Google Drive.
  - AWS S3: adds cross-cloud complexity.
  - SharePoint/OneDrive: Microsoft ecosystem but more complex API surface for programmatic file management.

## Decision 6: Workflow orchestration via explicit state machine
- Decision: Model each Re-KYM case as a workflow instance with guarded transitions and invalid transition rejection.
- Rationale: Constitution requires explicit state transitions and non-bypassable process controls.
- Alternatives considered:
  - Status updates via ad hoc service calls: rejected due to implicit side effects.
  - Human SOP-driven transitions: rejected due to manual compliance risk.

## Decision 7: Partner DB completion sync is synchronous and blocking
- Decision: Use direct synchronous Partner DB API update during completion processing; keep case out of `Completed` on failure.
- Rationale: Clarified requirement mandates deterministic success/failure before completion.
- Alternatives considered:
  - Event-driven async update: better throughput but breaks deterministic completion semantics.
  - Batch reconciliation-only update: unacceptable staleness for compliance state.

## Decision 8: Merchant and internal identity model
- Decision: Internal users authenticate via enterprise SSO; merchants use portal accounts with mandatory MFA.
- Rationale: Balances enterprise identity controls with secure external user access.
- Alternatives considered:
  - SSO for all actors: not feasible for external merchant populations.
  - Password-only merchant auth: rejected for insufficient security posture.

## Decision 9: Authorization and tenant isolation
- Decision: Enforce strict tenant isolation in merchant surfaces; no cross-merchant visibility across APIs, UI, and downloads. Google Drive folders enforce per-merchant file isolation.
- Rationale: Required for secure-by-default and confidentiality compliance.
- Alternatives considered:
  - Parent-group visibility: increases data exposure and complexity of entitlement proofs.
  - Manual access grants per case: operationally brittle and manual-heavy.

## Decision 10: Exception restoration control
- Decision: `Exception` recovery requires assigned Checker proposal and Compliance Supervisor approval.
- Rationale: Preserves maker-checker style separation for high-risk rollback operations.
- Alternatives considered:
  - Checker-only recovery: insufficient independent oversight.
  - Auto-recovery without human controls: incompatible with compliance accountability.

## Decision 11: Retention and immutable evidence strategy
- Decision: Retain immutable archived artifacts and audit events for 7 years. Use Cosmos DB TTL or manual retention enforcement on archive containers. Google Drive files in archive folders are marked read-only with retention metadata.
- Rationale: Aligns with clarified retention requirement and audit replay obligations.
- Alternatives considered:
  - 3–5 years: potentially under-retentive for regulatory scrutiny.
  - 10 years: higher cost without current requirement basis.

## Decision 12: AI services constrained to assistive roles
- Decision: Document Intelligence and Email agents provide extraction/validation/recommendation and template orchestration only.
- Rationale: Constitution prohibits AI from being final authority in compliance decisions.
- Alternatives considered:
  - AI auto-approval: rejected by policy.
  - No AI: increases manual workload and slows throughput.

## Decision 13: Sales Tracker integration cadence
- Decision: Scheduled synchronization with Sales Tracker for trigger enrichment and reconciliation.
- Rationale: Source system constraints are better handled with periodic pull and reconciliation logic.
- Alternatives considered:
  - Real-time push dependency: unnecessary coupling and higher integration fragility.
  - Manual import: violates automation-over-manual principle.

## Decision 14: Testing strategy
- Decision: pytest for backend (unit + integration + contract tests); Vitest for frontend unit tests; Playwright for frontend e2e tests.
- Rationale: pytest is the standard for FastAPI projects; Vitest is native to the Vite ecosystem; Playwright already configured in the app-template.
- Alternatives considered:
  - Jest for backend: wrong ecosystem (Python backend).
  - Cypress for e2e: viable but Playwright already established.
