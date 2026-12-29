# Azarakhsh, Car Dealership Backend

**Azarakhsh** is a back-end platform for a car dealership. It handles vehicle discovery, inventory-safe order placement, multi-stage online and bank-transfer payments, settlement verification, and a complete audit trail.

The project is a production-grade **Django + Django REST Framework** back-end built around a domain-oriented modular monolith. The finished system lets customers browse vehicles, place orders against real inventory, and complete payments through verified online gateways or finance-approved bank transfers, while sales and finance staff act only within their authority.

## What the Platform Does

- **Identity and access control**: custom mobile-based `User`, customer profiles, and role-based
- **Vehicle catalog**: brands, models, variants, structured specifications, and variant images with controlled administration APIs.
- **Offers and inventory**: sellable offers with validity windows, capacity tracking, and concurrency-safe reservations. Capacity can never be oversold.
- **Sale plans**: versioned plans with installment stages. Published plans are immutable, and invalid plans cannot be activated.
- **Orders**: order creation with frozen price and payment schedule snapshots, status history, capacity reservations, and `IdempotencyKey` support.
- **Online payments**: gateway adapter flow where redirects and callbacks are treated as signals only; funds are credited after trusted server-side verification. Uncertain outcomes remain `UNKNOWN` until reconciled.
- **Bank-transfer receipts**: private receipt uploads, finance review, rejection reasons, duplicate protection, and approval that creates exactly one confirmed payment.
- **Payments and allocation**: confirmed payments only, stage-level allocations, derived balances, overpayment/over-allocation prevention, and no hard deletion of financial records.
- **Delivery and cancellation**: controlled order transitions that preserve financial history and never auto-release partially paid orders.
- **Audit trail**: append-only audit records written in the same transaction as sensitive catalog, inventory, order, payment, receipt, and role changes.
- **Background processing**: Celery jobs for reservation expiry/release and reconciliation of uncertain gateway attempts, with recoverable and idempotent execution.
- **API contract**: versioned REST endpoints under `/api/v1/`, stable error codes, request IDs, pagination, and an OpenAPI schema generated with `drf-spectacular`.

## Why This Is a Professional Django/DRF Back-end

This is not a collection of CRUD endpoints around models. It is an API-first, domain-driven back-end where business correctness is enforced by the server and verified by automated tests:

- **Financial data is protected.** Payments and allocations are append-only in normal operation, database constraints protect row-local rules, and multi-row invariants are enforced inside transactions.
- **Concurrency is treated as a first-class concern.** `transaction.atomic()` and `select_for_update()` protect inventory capacity and settlement flows. Locks use a documented, consistent order, and slow gateway calls are never made while holding row locks.
- **Idempotency is built in.** Duplicate callbacks, repeated receipt approvals, retried verification, and repeated order requests have at most one financial or inventory effect.
- **Security is layered.** Role and object-level permissions, ownership checks, CSRF protection, secure cookies, throttling on abuse-sensitive endpoints, private receipt storage, and non-sensitive audit metadata are enforced throughout.
- **Operations are production-ready.** Docker Compose environments, Gunicorn, Redis, Celery worker/beat, Flower, PostgreSQL, structured request IDs, migration-managed schema, and environment-based secrets support staging and production deployment.
- **The contract is documented.** Every endpoint is described in OpenAPI, errors use a stable envelope, and schema generation is part of the delivery workflow.

## Architecture

Azarakhsh is a **modular monolith**: one deployable Django application, one PostgreSQL database, and clear module boundaries. Each domain owns its models, services, selectors, permissions, serializers, APIs, migrations, and tests.

```text
                 Web / API clients
                        │
                        ▼
        ┌──────────────────────────────────┐
        │        Django + DRF API          │
        │  Views → Serializers → Services  │
        │       Selectors · Permissions    │
        │   Error envelope · Request IDs   │
        └───────┬───────────────┬──────────┘
                │               │
                ▼               ▼
          PostgreSQL      Redis + Celery
          (source of      (expiry/release,
           truth)          reconciliation)
                │
                ▼
        Object storage          Payment gateway adapter
     (private receipts,          (server-side verification,
       vehicle media)             sandbox/fake for tests)
```

### Domain Modules

| Module | Responsibility |
|---|---|
| `core/users` | Custom `User`, mobile identifier, roles, authentication, customer profile |
| `core/vehicles` | `VehicleBrand`, `VehicleModel`, `VehicleVariant`, `VehicleImage`, vehicle specifications |
| `core/inventory` | `VehicleOffer`, capacity coordination, `InventoryReservation`, sellability rules |
| `core/sales` | `SalePlan`, installments, `Order`, payment schedules, status history, idempotency records |
| `core/payments` | Payment attempts, gateway adapters, bank receipts, confirmed `Payment`, `PaymentAllocation`, reconciliation |
| `core/audit` | Append-only `AuditLog` and redaction guards |
| `core/common` | Shared permissions, exception handling, storage, middleware, and small cross-cutting helpers |
| `config` | Settings, root URLs, API router, Celery app, WSGI entry point |

Cross-module mutations go through service functions and, where consistency requires it, run in a single PostgreSQL transaction. Modules do not reach into each other's internals for write operations.

### Layering: Django Styleguide

The codebase follows the [HackSoftware Django Styleguide](https://github.com/HackSoftware/Django-Styleguide). Business logic lives in services and selectors, not in views or serializers.

| Layer | Responsibility | Avoids |
|---|---|---|
| **Models** | Persistence, relationships, constraints, indexes, simple state | Side effects, multi-model workflows, gateway calls |
| **Services** | Business rules, transactional mutations, locking, idempotency, state transitions, audit writes | HTTP concerns, request/response parsing |
| **Selectors** | Read queries, filtering, annotations, `select_related` / `prefetch_related` | Mutations |
| **Serializers** | Transport validation, input/output shaping, API schema annotations | Core business decisions or balance calculations |
| **API views** | HTTP orchestration, authentication, permissions, status codes, service calls | Business logic, ORM-heavy logic |
| **Permissions** | Role checks, object ownership, finance-only operations | Hidden checks inside unrelated modules |
| **Tasks** | Thin Celery entry points around idempotent service operations | Unrecoverable or non-idempotent work |
| **Migrations** | Every schema change, constraints, and indexes | Hand-edited database state |

### Data Integrity and Concurrency

- Orders freeze their **price, currency, and payment schedule** at creation; order creation and inventory reservation are atomic, and capacity can never be oversold.
- Online payments are credited only after server-side verification, and bank receipts only after finance approval. Duplicate or concurrent settlement attempts have at most one financial effect; uncertain outcomes remain `UNKNOWN`.
- Balances are derived from confirmed payments and allocations. Overpayment, over-allocation, and hard deletion of funds are blocked, and partially paid orders are never auto-released.
- Mutations use `transaction.atomic()` and `select_for_update()` in a consistent lock order, with slow gateway calls kept outside locks and audit records written in the same transaction.

### Test-Driven Development

Development follows a **TDD** workflow: tests describe the business rule or acceptance criterion first, the implementation is written to make the test pass, and the code is then refactored without changing behavior.

Testing is organized around the risks that matter most in a dealership payment system:

- **Unit and business-rule tests**: plan installment totals, schedule generation, sellability rules, capacity arithmetic, balance derivation, and state transitions.
- **Service tests**: transactional behavior, idempotency, duplicate prevention, rollback, audit writes, and lock ordering.
- **API acceptance tests**: catalog administration, order placement, payment verification, receipt submission/review and permissions.
- **PostgreSQL integration and concurrency tests**: simultaneous orders for the last unit, duplicate gateway callbacks, concurrent receipt approvals, overpayment prevention and idempotency conflicts.
- **Security tests**: role/ownership denial, foreign-order access, self-approval prevention, private receipt access, and endpoint permission coverage.

Tests run against PostgreSQL, not SQLite, so row-locking behavior matches production. The suite uses `pytest`, `pytest-django` with coverage focused on financial and access-control paths.

## Tech Stack

| Concern | Technology |
|---|---|
| Language | Python 3.14 |
| Web framework | Django 6.0 |
| API | Django REST Framework |
| API documentation | drf-spectacular / OpenAPI |
| Database | PostgreSQL |
| Cache and broker | Redis |
| Background jobs | Celery, django-celery-beat, Flower |
| Authentication | Custom Django user, session authentication, SimpleJWT endpoints for API clients |
| File storage | Private/public object storage model for receipts and vehicle media |
| Runtime | Gunicorn, Docker, Docker Compose, reverse proxy |
| Testing | pytest, pytest-django, factory-boy, coverage |
| Code quality | Ruff, mypy with django-stubs/DRF stubs, pre-commit, djLint |

## Project Layout

```text
.
├── config/
│   ├── settings/            # base, local, production, test
│   ├── api_router.py        # /api/v1/ routing
│   ├── celery_app.py
│   ├── urls.py
│   └── wsgi.py
├── core/
│   ├── users/               # custom User, roles, Customer, auth APIs
│   ├── vehicles/            # catalog models, admin APIs, public catalog
│   ├── inventory/           # offers, capacity, reservations
│   ├── sales/               # sale plans, orders, schedules, idempotency
│   ├── payments/            # gateway adapter, receipts, payments, allocations
│   ├── audit/               # append-only audit trail
│   └── common/              # shared permissions, exceptions, storage, middleware
├── compose/                 # local and production Dockerfiles and start scripts
├── tests/                   # project-level tests
├── .envs/                   # environment files (never commit real secrets)
├── docker-compose.local.yml
├── docker-compose.production.yml
├── justfile                 # common local commands
└── pyproject.toml
```

Each domain app keeps the same internal shape where applicable: `models.py`, `services.py`, `selectors.py`, `permissions.py`, `serializers/`, `api/`, `migrations/`, and focused tests.

## Getting Started

### Prerequisites

- Docker and Docker Compose
- [`just`](https://github.com/casey/just) (optional, for shorthand commands)
- `uv` for local tooling outside Docker (optional)

### Local Development

From the repository root:

```bash
# Build the images
docker compose build

# Start Django, PostgreSQL, Redis, Celery worker/beat, and Flower
docker compose up -d

# Apply migrations (the local start script also runs migrate)
docker compose exec django python manage.py migrate

# Create an internal superuser
docker compose exec django python manage.py createsuperuser
```

The Compose stack reads environment configuration from `.envs/.local/.django` and `.envs/.local/.postgres`. Keep real credentials out of version control.

Useful commands:

```bash
# View logs
docker compose logs -f django

# Run any management command
docker compose exec django python manage.py <command>

# Stop the stack
docker compose down

# Stop and remove volumes
docker compose down -v
```

With `just`, the same workflow is available as `just build`, `just up`, `just logs`, `just manage <command>`, and `just down`.

### Local Endpoints

| Endpoint | URL |
|---|---|
| API base | `http://localhost:8000/api/v1/` |
| Swagger UI | `http://localhost:8000/api/docs/` |
| OpenAPI schema | `http://localhost:8000/api/schema/` |
| JWT obtain / refresh | `/api/token/`, `/api/token/refresh/` |
| Flower | `http://localhost:5555/` |
| Django Admin | configured `ADMIN_URL` |

The Django Admin is intended for internal maintenance only. It does not bypass transactional service flows or allow direct editing of confirmed payments and allocations.

## API Overview

All business endpoints live under `/api/v1/` and use JSON. Errors return a stable machine-readable envelope with a request ID:

```json
{
  "error": {
    "code": "INSUFFICIENT_INVENTORY",
    "message": "Not enough inventory is available for this offer",
    "details": {}
  },
  "request_id": "req-uuid"
}
```

Pagination is applied to list endpoints, and read queries use `select_related` / `prefetch_related` / annotations to avoid N+1 queries.

## Background Jobs

Celery and Redis handle work that must not block HTTP requests or that needs safe retries:

- Expire eligible inventory reservations and release capacity.
- Reconcile `UNKNOWN` online payment attempts by re-verifying with the gateway.
- Never auto-release orders with confirmed payments.

Jobs are idempotent, recoverable, and safe to rerun. PostgreSQL remains the source of truth for order, inventory, and financial state; Redis is the transport, not the ledger.

Celery services run inside the Compose stack as `celeryworker`, `celerybeat`, and `flower`.

## Testing and Quality Checks

Run tests through Docker Compose against PostgreSQL:

```bash
docker compose exec django pytest
docker compose exec django coverage run -m pytest && docker compose exec django coverage html

# Optional checks
docker compose exec django mypy core
docker compose exec django ruff check .
docker compose exec django ruff format --check .
```

Before finishing a change:

```bash
pre-commit run --all-files
docker compose exec django python manage.py makemigrations --check
docker compose exec django pytest
```

All model changes must ship with migrations.

## Deployment

Production uses `docker-compose.production.yml`, which runs:

- Django behind **Gunicorn**
- **PostgreSQL** with persistent storage and backups
- **Redis** for caching, throttling, and Celery
- **Celery worker and beat**
- **Traefik** as reverse proxy with HTTPS
- **Nginx** for static/media serving
- **Flower** for Celery monitoring

Production configuration requirements:

- Provide environment files under `.envs/.production/` or inject secrets through a managed secret store.
- Use HTTPS with secure cookies, HSTS, and trusted origins.
- Keep payment-gateway credentials and private storage keys out of the repository and out of logs.
- Store bank-transfer receipts privately and serve them only through permission-gated access.
- Enable health checks, database backups, and a tested restore procedure.
- Run `python manage.py migrate` as part of the release process and `collectstatic` during deployment.

Staging should mirror production configuration closely enough to run payment flows against the payment gateway sandbox.

## Documentation

- `/api/docs/`: interactive Swagger UI generated from the live OpenAPI schema
- `/api/schema/`: OpenAPI schema for client generation and contract testing
- [HackSoftware Django Styleguide](https://github.com/HackSoftware/Django-Styleguide): architecture and coding conventions followed by this project
