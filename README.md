# Re-KYM Compliance Platform

GCash Re-KYM centralized compliance platform. Maker-Checker workflow for merchant KYM re-verification.

## Overview

This platform provides:
- **Case management** — trigger, assign, and track Re-KYM verification cases
- **Maker-Checker review** — dual-control workflow for compliance decisions
- **Document handling** — upload links, validation, and version history
- **Notifications** — initial notices and configurable reminder scheduling
- **Audit trail** — replayable timeline and compliance CSV export
- **Exception recovery** — propose and approve exception resolutions
- **Internal operations** — internal-only personas for compliance workflows

## Tech Stack

- **Python 3.12+** — Backend runtime
- **FastAPI** — Async web framework
- **Pydantic v2** — Data validation and settings
- **Azure Cosmos DB** — NoSQL database (async SDK)
- **React 18 + TypeScript** — Frontend SPA
- **TanStack Query** — Server-state management
- **Tailwind CSS** — Utility-first styling (GCash theme)
- **Ruff** — Linting and formatting
- **Pytest** — Testing framework with pytest-asyncio
- **Playwright** — E2E testing

## Project Structure

```
├── pyproject.toml                # Project configuration (pinned deps)
├── Makefile                      # Development commands
├── docker-compose.yaml           # FastAPI + React
├── function_app.py               # Azure Functions v2 ASGI entrypoint
├── host.json                     # Azure Functions host config
├── requirements.txt              # Runtime deps for Azure Functions
├── AGENTS.md                     # Agent guidelines
├── backend/
│   ├── Dockerfile
│   ├── src/
│   │   ├── main.py               # FastAPI application entry
│   │   ├── config.py             # Configuration settings
│   │   ├── dependencies.py       # Dependency injection
│   │   ├── exceptions.py         # Custom exceptions
│   │   ├── cosmos/               # Async Cosmos DB client manager
│   │   ├── middleware/            # Auth, rate limiting, tenant scope
│   │   ├── models/               # Pydantic domain models
│   │   ├── repositories/         # Data access layer
│   │   ├── schemas/              # Request/Response DTOs
│   │   ├── services/             # Business logic (audit, comms, docs, security, workflow)
│   │   ├── integrations/         # External: email, Google Drive, partner DB, sales tracker
│   │   └── routes/               # API endpoints
│   └── tests/
│       ├── contract/             # API contract tests
│       ├── integration/          # Integration tests
│       ├── unit/                 # Unit tests
│       └── performance/          # Performance tests
├── frontend/
│   ├── Dockerfile
│   ├── src/                      # React + TypeScript source
│   └── tests/                    # Unit (Vitest) + E2E (Playwright)
├── docs/                          # Compliance runbooks and training
└── specs/                         # Platform specification and data model
```

## Quick Start

### Prerequisites

- Python 3.12+
- Node.js 18+
- Azure Cosmos DB account (cloud) with Entra ID RBAC or account key
- Azure CLI (`az login`) for local Entra ID authentication

### Backend Setup

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies (including dev dependencies)
pip install -e ".[dev]"

# Copy environment configuration
cp local.settings.example.json local.settings.json
# Edit local.settings.json with your settings

# Start development server
make dev
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### Docker Compose (full stack)

```bash
docker compose up -d   # Backend + Frontend
```

### Development Commands

```bash
# Run all tests
make test

# Run with coverage
make test-cov

# Run specific test type
make test-unit
make test-contract
make test-integration

# Code quality
make lint           # Check with ruff
make lint-fix       # Auto-fix lint issues
make format         # Format with ruff
make typecheck      # mypy type checking
make security       # bandit security scan

# Frontend
make frontend-dev   # Start Vite dev server
make frontend-lint  # ESLint
make frontend-build # tsc + vite build
make frontend-test  # Vitest unit tests

# Full CI pipeline
make ci
```

## API Endpoints

### Health
- `GET /health` — Service health status

### Cases
- `POST /cases/trigger` — Trigger a new Re-KYM case
- `GET /cases` — List cases (with filters)
- `GET /cases/{case_id}` — Get case details

### Documents
- `POST /cases/{case_id}/documents/upload-link` — Generate upload link
- `GET /cases/{case_id}/documents` — List documents for a case

### Review (Maker-Checker)
- `POST /cases/{case_id}/maker-review` — Submit maker review
- `POST /cases/{case_id}/checker-decision` — Submit checker decision

### Completion & Exceptions
- `POST /cases/{case_id}/complete` — Complete a case
- `POST /cases/{case_id}/exception-propose` — Propose exception resolution
- `POST /cases/{case_id}/exception-approve` — Approve/restore exception

### Notifications
- `POST /cases/{case_id}/notifications/initial` — Send initial notice
- `POST /cases/{case_id}/notifications/reminder` — Send reminder

### Audit
- `GET /cases/{case_id}/audit-trail` — Replayable audit timeline
- `GET /cases/{case_id}/compliance-export` — CSV compliance export

## Azure Functions Deployment (FastAPI ASGI)

The project runs FastAPI inside Azure Functions using the Python v2 programming model.

- Entry point: `function_app.py`
- FastAPI app: `backend/src/main.py`
- Route prefix: empty (`host.json`) to preserve paths (`/health`, `/cases/...`)
- Frontend hosting: React build output (`frontend/dist`) served by FastAPI

### Local Azure Functions Run

```bash
# Build frontend assets first
cd frontend && npm ci && npm run build && cd ..

# Install backend runtime dependencies
pip install -r requirements.txt

# Start Azure Functions host
func start
```

Smoke tests:
- `GET http://localhost:7071/health`
- `GET http://localhost:7071/cases`
- `GET http://localhost:7071/docs`

### CI/CD (Staging Slot Then Swap)

GitHub Actions workflow: `.github/workflows/deploy-functions.yml`

Flow:
1. Build frontend (`frontend/dist`)
2. Deploy Function App package to staging slot
3. Swap staging slot to production

Required GitHub secrets:
- `AZURE_CLIENT_ID`
- `AZURE_TENANT_ID`
- `AZURE_SUBSCRIPTION_ID`
- `AZURE_RESOURCE_GROUP`
- `AZURE_FUNCTIONAPP_NAME`
- `AZURE_FUNCTIONAPP_STAGING_SLOT`

## Configuration

Environment variables (see `local.settings.example.json`):

| Variable | Description | Default |
|----------|-------------|---------|
| `COSMOS_ENDPOINT` | Cosmos DB endpoint URL | (required) |
| `COSMOS_DATABASE` | Database name | `rekym` |
| `COSMOS_AUTH_MODE` | Auth mode: `entra` or `key` | `entra` |
| `COSMOS_KEY` | Account key (only when `COSMOS_AUTH_MODE=key`) | (empty) |
| `GOOGLE_DRIVE_CREDENTIALS_JSON` | Google Drive service account JSON | (empty) |
| `GOOGLE_DRIVE_SHARED_DRIVE_ID` | Shared Drive ID for documents | (empty) |
| `SSO_ISSUER` | SSO / JWT issuer URL | (empty) |
| `SSO_AUDIENCE` | SSO / JWT audience | (empty) |
| `AUTH_MODE` | Auth mode: `header` or `disabled` | `header` |
| `DEV_PERSONA` | Dev persona for auth bypass | `admin` |
| `APP_ENV` | Environment name | `development` |
| `APP_DEBUG` | Enable debug mode | `true` |
| `CORS_ORIGINS` | Allowed CORS origins | `http://localhost:5173` |
| `LOG_LEVEL` | Log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) | `INFO` |
| `LOG_JSON` | Emit JSON-formatted logs | `true` |
| `LOG_INCLUDE_UVICORN_ACCESS` | Include default uvicorn access logs | `false` |
| `CORRELATION_HEADER_NAME` | Request correlation header name | `X-Request-Id` |
| `APPLICATION_INSIGHTS_CONNECTION_STRING` | Azure Application Insights connection string (optional) | (empty) |

### Cosmos DB: Cloud with Entra ID (default)

The default auth mode uses `DefaultAzureCredential` (Entra ID RBAC). Ensure the
identity has the **Cosmos DB Built-in Data Contributor** role assigned:

```env
COSMOS_ENDPOINT=https://<your-account>.documents.azure.com:443/
COSMOS_DATABASE=rekym
COSMOS_AUTH_MODE=entra
```

For local development, run `az login` so the Azure CLI credential is available.

### Cosmos DB: Account Key

Alternatively, use account key auth (e.g. for CI pipelines):

```env
COSMOS_ENDPOINT=https://<your-account>.documents.azure.com:443/
COSMOS_DATABASE=rekym
COSMOS_AUTH_MODE=key
COSMOS_KEY=<your-cosmos-account-key>
```

## Architecture

### Data Access Pattern

```
Request → Route → Service → Repository → Cosmos DB
```

All handlers are async. Layers must not be skipped. See `AGENTS.md` and `.rules/ARCHITECTURE.md` for details.

### Domain Models

| Model | Purpose |
|-------|---------|
| Case | Re-KYM verification case lifecycle |
| Document | Uploaded merchant documents with validation |
| Review | Maker review records |
| Approval Decision | Checker approve/reject decisions |
| Audit Event | Immutable compliance audit trail |
| Communication | Email/notification records |
| Exception Resolution | Exception handling and recovery |

## Testing

### Unit Tests

Test business logic in isolation with mocked repositories.

```python
async def test_case_trigger_creates_case():
    service = CaseAssignmentService(mock_repo)
    result = await service.assign(case)
    assert result.state == "PENDING_DOCUMENTS"
```

### Contract Tests

Validate API responses match expected schemas.

### Integration Tests

End-to-end flows with Cosmos DB.

### Performance Tests

Benchmark critical operations under load.

## Contributing

1. Read `AGENTS.md` for project conventions
2. Write tests first (TDD)
3. Run `make check` (lint + format + tests)
4. Run `make ci` for the full pipeline
5. Submit PR with clear description

## License

Proprietary - Internal use only
