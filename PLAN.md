# PLAN.md — Azarakhshi Motor Backend, Phase 01

Source of truth: `DD.md` (DD-01-BE v1.0). This plan is the execution order for agents. Read `DD.md` sections referenced in each phase before starting it.

## Ground rules for all agents

- Do not encode unresolved business decisions (DD #18) into behavior. If a task depends on one, stop and ask.
- Money: integer minor units only (IRR proposed, pending approval). Never `float`.
- All schema changes go through migrations. Never hard-delete financial records.
- Business logic lives in `services.py` / `selectors.py`, never in views or serializers.
- Concurrency-sensitive tests run against PostgreSQL, not SQLite.
- Each phase ends with: migrations applied, tests passing (`just pytest`), `ruff check`, `mypy` clean for touched code, and an updated OpenAPI schema.
- Do not log passwords, tokens, card data, or private file contents.

## Current project baseline

- Generated from cookiecutter-django. Settings in `config/settings/`, a `core` app, `compose/` for Docker, `justfile` for commands.
- Python 3.14, Django 6.0, DRF, Celery, Redis, PostgreSQL, pytest-django already in `pyproject.toml`.
- Not yet present: `drf-spectacular` wiring, custom User, domain apps, payment gateway adapter, S3 storage.

---

## Phase 0 — Alignment and layout

**Goal:** Lock the decisions that block implementation, and align the cookiecutter layout with DD #2.

Tasks:
1. Confirm with the user the open items in DD #18 that block Phase 1–3 (at minimum: inventory model, currency unit, login method, gateway provider, reservation hold duration).
2. Decide app layout. Either:
   - (a) create `apps/` with `identity`, `customers`, `vehicles`, `inventory`, `sales`, `payments`, `audit` per DD #2, keeping `core` for shared code, or
   - (b) keep all apps top-level next to `core`.
   Record the choice in `docs/adr/0001-app-layout.md`.
3. Create `common/{permissions,exceptions,storage}/` packages.
4. Record the decisions in `docs/adr/`.

**Done when:** ADRs exist for layout, and open decisions are either resolved or explicitly marked as blocking.

---

## Phase 1 — Identity and base settings

**Goal:** Custom user model and authentication foundation. Covers DD #3.1, #10 (session auth parts).

Tasks:
1. Create `identity` app with custom `User` (`mobile` unique, `is_active`, `created_at`, role field). Set `AUTH_USER_MODEL` before the first migration. If the project already has migrations against the default user, reset the DB and regenerate.
2. Roles enum: `CUSTOMER`, `SALES_OPERATOR`, `SALES_MANAGER`, `FINANCE_OPERATOR`, `SYSTEM_ADMIN`.
3. Session auth config: `HttpOnly`, `Secure` (prod), `SameSite`, CSRF for mutations.
4. Rate limiting for auth routes (DRF throttling with Redis cache).
5. Tests: user creation, unique mobile, role checks.

**Done when:** `AUTH_USER_MODEL` is custom, migrations clean, auth tests pass.

**Blocked by:** login method decision (DD #18). Build the model now; defer the login endpoint mechanism until decided.

---

## Phase 2 — Customers and vehicle catalog

**Goal:** Minimum buyer records and catalog administration. Covers DD #3.1 (`Customer`), #3.2, #9 admin catalog endpoints.

Tasks:
1. `customers` app: `Customer` (`user` 1:1, names, optional `national_id` unique when present, `mobile`).
2. `vehicles` app: `VehicleBrand`, `VehicleModel`, `VehicleVariant` (`specifications` JSONB, with structured indexed fields for commonly queried attributes), `VehicleImage` (`storage_key`, `sort_order`, `is_primary`).
3. Constraints: unique slugs per parent; at most one primary image per variant (partial unique index).
4. Services for create/update of catalog entries; permission: `SALES_MANAGER` / `SYSTEM_ADMIN`.
5. Endpoints:
   - `POST /api/v1/admin/brands`, `POST /api/v1/admin/models`, `POST /api/v1/admin/vehicles`, `PATCH /api/v1/admin/vehicles/{id}`
   - `GET /api/v1/vehicles`, `GET /api/v1/vehicles/{id}` (public, paginated, `select_related`/`prefetch_related`)
6. Public catalog caching is optional; skip unless measured as needed.
7. Tests: catalog CRUD, permission denial for customers, pagination, N+1 check.

**Done when:** Acceptance criterion 1 (DD #15) passes.

---

## Phase 3 — Audit foundation

**Goal:** Shared audit trail used by all later phases. Covers DD #3.7, BR-13.

Tasks:
1. `audit` app: `AuditLog` (`actor`, `action`, `entity_type`, `entity_id`, `metadata` JSON non-sensitive, `created_at`). Append-only: no update/delete via service layer.
2. `audit.services.record(...)` helper; must be called inside the same transaction as the audited change.
3. Redaction guard: reject metadata keys matching secret/password/token/card patterns.
4. Tests: write, redaction, append-only.

**Done when:** helper exists and is used by at least the catalog admin actions.

---

## Phase 4 — Offers, inventory and sale plans

**Goal:** Sellable offers with capacity, and versioned sale plans. Covers DD #3.3, #3.4, BR-01, BR-03, BR-05.

**Blocked by:** inventory model (quantity vs VIN) — DD #18. Do not start the capacity model until resolved.

Tasks:
1. `inventory` app: `VehicleOffer` (`status` DRAFT/ACTIVE/PAUSED/CLOSED, `total_quantity` ≥ 0 CHECK, validity window CHECK `starts_at < ends_at`), `InventoryReservation` (`order_id` unique, `quantity` > 0, status RESERVED/COMMITTED/RELEASED, `expires_at`).
2. Capacity coordination row per offer, locked with `select_for_update()`.
3. `sales` app: `SalePlan` (`version`, `status` DRAFT/ACTIVE/INACTIVE, `total_price`, currency), `SalePlanInstallment` (`sequence` unique per plan, `amount` > 0, `due_offset_days`, `allowed_methods` JSON).
4. Publish service: validate sum(installments) == total_price, positive amounts, unique sequences; otherwise raise `INVALID_SALE_PLAN`. Publishing a plan creates a new immutable version; edits to published versions are rejected.
5. Offer status transitions with audit entries.
6. Endpoints: `POST /admin/offers`, `PATCH /admin/offers/{id}`, `POST /admin/sale-plans`, `POST /admin/sale-plans/{id}/publish`, `GET /vehicles/{id}/offers`.
7. Tests: installment sum rule, publish rejection, versioning immutability, offer status transitions, capacity check.

**Done when:** Acceptance criterion 2 (DD #15) passes.

---

## Phase 5 — Orders and capacity-safe creation

**Goal:** Customers place orders safely. Covers DD #3.5, #6, BR-01, BR-02, BR-03, BR-16, acceptance criteria 3–4.

**Blocked by:** reservation hold duration and expiry policy (DD #18). Implement the mechanics with the duration as configuration, not a hardcoded value.

Tasks:
1. `Order`, `OrderPaymentSchedule`, `OrderStatusHistory` models with the states in DD #3.5. Snapshot `total_amount`, currency, and schedule at creation.
2. Idempotency: `Idempotency-Key` table scoped by (customer, operation), storing request hash and response. Same key + same payload → prior response; same key + different payload → `IDEMPOTENCY_CONFLICT`.
3. `OrderService.create_order`:
   - validate active offer and plan (`OFFER_NOT_ACTIVE`, `INVALID_SALE_PLAN`)
   - in `transaction.atomic()`, lock the offer capacity row
   - recheck RESERVED + COMMITTED quantity against `total_quantity`; reject with `INSUFFICIENT_INVENTORY`
   - create order, schedule, reservation, status history, audit
4. Lock ordering documented in `docs/`: offer → order → payment.
5. Endpoints: `POST /api/v1/orders`, `GET /api/v1/orders/me`, `GET /api/v1/orders/{id}`, `GET /api/v1/orders/{id}/schedules`, `GET /api/v1/admin/orders`, `GET /api/v1/admin/orders/{id}`.
6. Object permissions: customers see only their orders; `BR-16` — no ownership change endpoint.
7. Tests:
   - PostgreSQL concurrency: N parallel orders for last unit, exactly one succeeds.
   - idempotent replay and conflict
   - price/schedule frozen after plan version changes
   - foreign order → denied

**Done when:** Acceptance criteria 3 and 4 pass.

---

## Phase 6 — Online gateway adapter and verification

**Goal:** Gateway payments credited only after server-side verification. Covers DD #3.6, #7, BR-07, BR-09, BR-15.

**Blocked by:** gateway provider, merchant contract, verification semantics, transaction cap (DD #18). Build the adapter interface and a fake/sandbox implementation first.

Tasks:
1. `payments` app: `PaymentAttempt` (states CREATED/PENDING/SUCCEEDED/FAILED/UNKNOWN), `Payment` (`provider_reference` unique per provider scope, `source_type`/`source_id` unique together), `PaymentAllocation`.
2. Gateway adapter interface in `payments/gateways/base.py`: `initiate(...)`, `verify(...)`. Implement `FakeGateway` for tests. Real provider adapter added only after provider selection.
3. `POST /api/v1/orders/{id}/payment-attempts`: check ownership, order state, payable stage, outstanding amount; create attempt; call adapter **outside** any row lock; store authority; return redirect info.
4. Callback/return endpoint: treat as a signal only. Call provider verification (outside lock), then in a transaction lock the order, check uniqueness and prior confirmation, insert `Payment` + `PaymentAllocation` once, recompute order state, audit.
5. Uncertain responses → `UNKNOWN`; no credit.
6. Overpayment guard: if a concurrent verification would exceed balance, do not allocate; flag for manual resolution.
7. Tests (mocked provider): forged/unverified callback ignored, duplicate callback single effect, amount mismatch rejected, UNKNOWN stays pending, concurrent verification one effect.

**Done when:** Acceptance criteria 5, 6, 9 pass against the fake gateway.

---

## Phase 7 — Bank transfer receipts

**Goal:** Customer submission and finance review. Covers DD #3.6, #8, BR-08, BR-09, BR-11.

**Blocked by:** evidence fields, matching rules, approving roles (DD #18) for the approval logic. Submission can be built first.

Tasks:
1. `BankTransferReceipt` model (states PENDING_REVIEW/APPROVED/REJECTED, `submitted_by`, `reviewed_by`, `rejection_reason`).
2. Upload handling in `common/storage/`: private storage, validate type (allowlist), size limit, and content sniffing. Store under `storage_key`, never public.
3. `POST /api/v1/orders/{id}/bank-receipts` (customer, own order); `GET /api/v1/orders/{id}/bank-receipts`.
4. Admin: `GET /api/v1/admin/bank-receipts`, `POST .../approve`, `POST .../reject` (reason required).
5. Approve service in one transaction: lock order then receipt (fixed order), check FINANCE_OPERATOR role, `submitted_by != reviewer` (BR-11), status PENDING_REVIEW, reference uniqueness, available balance; create `Payment` (`source_type=BANK_RECEIPT`) + allocation; mark APPROVED; update order; audit.
6. Second approval returns `RECEIPT_ALREADY_REVIEWED` with no financial effect.
7. Protected file access: permission-gated temporary URL or authorized file endpoint.
8. Tests: concurrent approvals → one effect; self-approval denied; reject without credit; file type/size rejection; private file not publicly reachable.

**Done when:** Acceptance criterion 7 passes.

---

## Phase 8 — Settlement consistency and cancellation rules

**Goal:** Balances stay correct. Covers DD #5, BR-06, BR-10, BR-12, acceptance criterion 8.

**Blocked by:** cancellation after partial payment (DD #18). Implement non-cancel paths first.

Tasks:
1. Single service `recompute_order_state(order)` deriving status from `confirmed_paid`, enforcing `PAID` only when equal to total.
2. Stage balances derived from allocations; check constraints on allocation ≤ payment and ≤ stage balance.
3. Cancellation/expiry service: forbidden when funds were received without an approved resolution (BR-12); never delete payments.
4. Tests: property-style balance invariants, allocation over-limit rejected, cancellation with funds blocked.

**Done when:** acceptance criterion 8 passes.

---

## Phase 9 — Background jobs

**Goal:** Recoverable, idempotent jobs. Covers DD #11.

Tasks:
1. Celery + Redis wiring from the cookiecutter base; beat schedule via `django-celery-beat`.
2. Jobs: expire eligible reservations (never auto-release partially paid orders), reconcile `UNKNOWN` attempts (idempotent retries).
3. Each job takes a row lock or uses a claim column so reruns are safe.
4. Tests: rerun the same job twice → same outcome; job failure mid-run → recoverable.

**Done when:** acceptance criterion 12 passes.

---

## Phase 10 — Security, errors and API contract

**Goal:** Hardened, documented API. Covers DD #9, #10, #13, acceptance criteria 10, 13.

Tasks:
1. Stable error envelope `{error: {code, message, details}, request_id}` via a DRF exception handler in `common/exceptions/`. Add all codes from DD #9.
2. Request ID middleware; include in logs and responses.
3. drf-spectacular schema at `/api/v1/schema/`; document every endpoint with status codes.
4. Review Django admin: no direct edits to `Payment`, `PaymentAllocation`, `Order` financial fields.
5. Security settings for production: HTTPS, HSTS, secure cookies, secrets from environment only.
6. Permission matrix test: every endpoint × role.

**Done when:** acceptance criteria 10 and 13 pass.

---

## Phase 11 — Test hardening and deployment

**Goal:** Acceptance candidate. Covers DD #13, #14, #15, #19.

Tasks:
1. Run full integration suite on PostgreSQL in Docker (`just pytest`).
2. Confirm the DD #14 integration list is covered: last-unit concurrency, duplicate callback, simultaneous receipt approvals, overpayment, idempotency conflicts, rollback, ownership/role denial, UNKNOWN retry.
3. Coverage report for `apps/**` and `common/**`; focus on financial and permission paths.
4. Production compose: health checks, gunicorn, reverse proxy config, managed secrets.
5. Backup and restore procedure documented and tested once in staging.
6. Staging deployment and acceptance walkthrough from DD #14 API acceptance list.

**Done when:** all 14 acceptance criteria (DD #15) pass and the DD #19 definition of done is met.

---

## Blocking decisions tracker

| Decision (DD #18) | Blocks phase |
|---|---|
| Inventory model (quantity vs VIN) | 4, 5 |
| Reservation hold/expiry/partial-payment | 5, 9 |
| Currency unit | 4 (schema), 6 |
| Login method | 1 (endpoint), 10 |
| Gateway provider and semantics | 6 |
| Sale terms / deposit / due dates | 4, 5 |
| Bank receipt evidence and approvers | 7 |
| Cancellation rules | 8 |
| Delivery confirmation criteria | 5 (DELIVERED transition) |
| Contract acceptance | 5 |
