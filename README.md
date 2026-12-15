# AssetIQ — Smart IT Asset & Subscription Management System

An internal platform for tracking company IT assets, who holds them, and what the organisation spends on software subscriptions. It replaces spreadsheets with live dashboards, renewal alerts and cost recommendations, all in **INR** and dated in **IST**.

Built for the **PayAssured Full Stack Internship Assignment**.

| Layer    | Stack |
|----------|-------|
| Frontend | React 19 · TypeScript · Vite · Tailwind CSS v4 · TanStack Query · Recharts |
| Backend  | Python 3.11+ · FastAPI · SQLAlchemy 2.0 · Pydantic v2 |
| Database | PostgreSQL 14+ (`db/schema.sql` + `db/seed.sql`) |
| Quality  | 60 automated API and unit tests (pytest), run on SQLite **and** real PostgreSQL · GitHub Actions CI |
| Ops      | Docker Compose (one command) · Swagger / OpenAPI docs |

![Dashboard](screenshots/01-dashboard.png)

---

## Table of contents
1. [Features](#features)
2. [Architecture](#architecture)
3. [Project structure](#project-structure)
4. [Quick start with Docker (recommended)](#quick-start-with-docker-recommended)
5. [Manual setup](#manual-setup)
6. [Environment variables](#environment-variables)
7. [API documentation](#api-documentation)
8. [Business logic](#business-logic)
9. [Database design](#database-design)
10. [Testing](#testing)
11. [Screenshots](#screenshots)
12. [Design decisions](#design-decisions)
13. [Known limitations](#known-limitations)

---

## Features

### Mandatory requirements: all implemented ✅

**Employee management**
- Create, list, update. Filter by department and status. Search by name, Employee ID or email.
- Employee ID and email are unique (case-insensitive). Emails are stored lowercase and the database enforces this with a CHECK constraint.
- Only **Active** employees can receive new assets. Deactivating someone who still holds assets succeeds but returns a warning.
- An employee detail page shows the assets they hold now plus their full assignment history.

**IT asset management**
- Register assets with validation: unique Asset ID and serial number, price > 0, warranty ≥ purchase date, purchase date not in the future.
- New assets default to **Available**. An asset can optionally be assigned at registration.
- Assign and unassign actions update the status automatically (`Assigned` ↔ `Available`).
- Assets that are Under Maintenance or Retired cannot be assigned. An asset can never be held by two employees.
- Filter by category, status and assigned employee. Sort by purchase price or purchase date. Search by name, Asset ID or serial number. Results are paginated.
- The detail page supports editing details, assign/unassign, changing status (with a confirmation) and inline notes.

**Subscription management**
- Validation: cost > 0, licenses > 0, used ≤ purchased, renewal ≥ start date. On PATCH, these rules are checked against the merged record, not just the fields sent.
- The list shows license utilization bars. Subscriptions **below 50% utilization are highlighted** (red bar, row tint and a "Low" label).
- The detail page can change status, cost, license usage, renewal date and auto-renewal.
- **Renew** uses calendar months (15 Jan → 15 Feb / 15 Apr / 15 Jul / 15 Jan next year). A confirmation dialog previews the new date first.

**Expense logic and dashboard**
- Monthly and annual equivalents. Cancelled and Expired subscriptions are excluded. Utilization % and estimated unused-license cost are calculated per subscription.
- All 12 required summary cards, plus **5 visualisations** (the brief asks for at least 2): spend by category, spend by provider, assets by category, assets by status, and license utilization with a 50% threshold line.
- Tables for upcoming renewals (next 30 days) and warranty expiry (non-retired assets, next 30 days).
- Every number is computed from the database at request time. No value is hardcoded. "Today" means today in **IST**.

**UI requirements**
- Responsive layout (sidebar on desktop, drawer on mobile).
- Client-side form validation that mirrors the backend rules. Server field errors are mapped back onto the matching inputs.
- Skeleton loading states, empty states with calls to action, error states with retry, toast confirmations, and confirmation dialogs for state changes.
- Filters are stored in the URL, so `/assets?status=Available&category=Laptop` is shareable and survives a reload.

### Bonus features implemented ⭐

| Bonus | Where |
|-------|-------|
| Asset assignment history | `asset_assignments` table, asset detail timeline, employee history |
| Subscription renewal history | `subscription_renewals` table, subscription detail |
| CSV export (honours active filters) | `GET /assets/export`, `GET /subscriptions/export`, "Export CSV" buttons |
| QR code generation for IT assets | Asset detail → **QR label** (printable; scanning opens the asset page) |
| Monthly technology budget configuration | `PUT /settings/budget`, editable dashboard card |
| Budget vs expense comparison | Dashboard card with headroom / over-budget indicator |
| Subscription cost optimisation recommendations | `GET /dashboard/recommendations`: right-sizing, lapsing manual renewals, overdue renewals, tool overlap, reclaiming assets from inactive employees, expiring warranties |
| Automated API testing | 60 pytest tests, on SQLite and PostgreSQL |
| Docker and Docker Compose | `docker compose up --build` starts DB, API and UI |
| Swagger / OpenAPI documentation | `http://localhost:8000/docs` and `/redoc` |
| CI pipeline (extra) | `.github/workflows/ci.yml`: tests on SQLite and Postgres, schema and seed load, frontend build |

Not implemented: authentication/RBAC, email reminders and live deployment. See [Known limitations](#known-limitations).

---

## Architecture

```mermaid
flowchart LR
    UI["React SPA<br/>(Vite, TanStack Query)"] -- "REST / JSON" --> API["FastAPI"]
    subgraph Backend
      API --> R["Routers<br/>(HTTP, validation)"]
      R --> S["Services<br/>(business rules)"]
      S --> F["finance.py<br/>(pure calculations)"]
      S --> M["SQLAlchemy models"]
    end
    M --> DB[("PostgreSQL")]
```

The backend is layered so each kind of logic lives in one place:

- **Routers** (`app/routers`) handle HTTP only: query and path parameters, status codes and the response envelope.
- **Schemas** (`app/schemas`) are Pydantic models. They validate input field by field and across fields, reject unknown fields, and type every response.
- **Services** (`app/services`) hold all business rules: assignment rules, renewal, filtering and dashboard aggregation.
- **`finance.py`** contains every money formula as a pure function. The API, the dashboard, CSV export and the tests all use it, so a formula cannot drift between features.
- **Database constraints** repeat the critical rules as a final safeguard (see [Database design](#database-design)).

---

## Project structure

```
.
├── backend/
│   ├── app/
│   │   ├── core/          # config, DB session, enums, IST time utils, error handling, response envelope
│   │   ├── models/        # SQLAlchemy ORM models (mirror db/schema.sql)
│   │   ├── schemas/       # Pydantic request/response models
│   │   ├── services/      # business logic (finance.py = pure money maths)
│   │   ├── routers/       # FastAPI endpoints
│   │   └── main.py        # app factory, CORS, router registration
│   ├── scripts/init_db.py # one-command DB create + schema + seed (no psql needed)
│   ├── requirements.txt / requirements-dev.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/hooks.ts   # every backend call + cache invalidation (TanStack Query)
│   │   ├── lib/           # fetch wrapper, INR/date formatting, validation, constants
│   │   ├── components/    # ui primitives, layout, forms, charts
│   │   ├── hooks/         # URL-synced filters, debounce
│   │   └── pages/         # Dashboard, Employees, Assets, Subscriptions (+ create/detail pages)
│   ├── Dockerfile, nginx.conf
│   └── package.json
├── db/
│   ├── schema.sql         # tables, constraints, indexes, triggers
│   └── seed.sql           # sample data with dates relative to "today in IST"
├── tests/                 # pytest suite (unit + API)
├── screenshots/
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## Quick start with Docker (recommended)

**Prerequisite:** Docker Desktop (or Docker Engine with the Compose plugin).

```bash
git clone https://github.com/<your-username>/smart-it-asset-manager.git
cd smart-it-asset-manager
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| API | http://localhost:8000 |
| Swagger docs | http://localhost:8000/docs |

On first start, PostgreSQL runs `schema.sql` and `seed.sql` automatically, so sample data is ready immediately.

> The sample dates are relative to the day the database was created. To refresh them later (so "renewing in 3 days" stays true), run:
> `docker compose exec db psql -U postgres -d it_asset_db -f /docker-entrypoint-initdb.d/02-seed.sql`
> To start completely fresh: `docker compose down -v && docker compose up --build`

---

## Manual setup

### Prerequisites
- **Python 3.11+**
- **Node.js 20+** and npm
- **PostgreSQL 14+** running locally (or a hosted instance such as Neon or Supabase)

### 1. Database
Create the database, then load the schema and sample data. Use **either** option.

**Option A, with psql:**
```bash
createdb -U postgres it_asset_db          # or: psql -U postgres -c "CREATE DATABASE it_asset_db;"
psql -U postgres -d it_asset_db -f db/schema.sql
psql -U postgres -d it_asset_db -f db/seed.sql
```

**Option B, without psql (works on Windows).** Do this after step 2:
```bash
cd backend
python -m scripts.init_db          # creates the DB if missing, then applies schema + seed
# python -m scripts.init_db --seed-only   -> reload sample data only
```

> ⚠️ `schema.sql` drops and recreates the tables. Use it only for local setup.

### 2. Backend
```bash
cd backend
python -m venv .venv
# macOS/Linux: source .venv/bin/activate      Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp ../.env.example .env                       # then edit DATABASE_URL with your password
uvicorn app.main:app --reload --port 8000
```
Open http://localhost:8000/docs. `GET /health` should return `"database": "connected"`.

### 3. Frontend
```bash
cd frontend
npm install
cp .env.example .env                          # VITE_API_BASE_URL=http://localhost:8000
npm run dev
```
Open http://localhost:5173.

---

## Environment variables

All names are listed in [`.env.example`](.env.example). The backend reads `backend/.env` or the root `.env`. The frontend reads `frontend/.env`.

| Variable | Used by | Default | Description |
|----------|---------|---------|-------------|
| `DATABASE_URL` | backend | (required) | `postgresql+psycopg://user:pass@host:5432/it_asset_db`. Plain `postgres://` URLs are normalised automatically. |
| `CORS_ORIGINS` | backend | `http://localhost:5173` | Comma-separated list of allowed frontend origins |
| `APP_TIMEZONE` | backend | `Asia/Kolkata` | Time zone for every "today" calculation |
| `ALERT_WINDOW_DAYS` | backend | `30` | Look-ahead window for renewal and warranty alerts |
| `APP_ENV` | backend | `development` | Environment label |
| `DB_ECHO` | backend | `false` | Log SQL statements |
| `TEST_DATABASE_URL` | tests | (SQLite in memory) | Set this to run the test suite on PostgreSQL |
| `VITE_API_BASE_URL` | frontend | `http://localhost:8000` | Base URL of the API |
| `POSTGRES_USER/PASSWORD/DB` | docker compose | `postgres/postgres/it_asset_db` | Database container credentials |

No real credentials are committed. `.env` files are git-ignored.

---

## API documentation

Interactive docs: **http://localhost:8000/docs** (Swagger) and **/redoc**.

### Response format
Every endpoint returns the same envelope:

```jsonc
// success
{ "success": true, "message": "AST-0004 assigned to Aarav Mehta.", "data": { ... } }

// list (paginated)
{ "success": true, "message": null, "data": [ ... ],
  "meta": { "page": 1, "page_size": 20, "total": 14, "total_pages": 1 } }

// error
{ "success": false,
  "error": { "code": "VALIDATION_ERROR", "message": "Input should be greater than 0",
             "details": [ { "field": "purchase_price", "message": "Input should be greater than 0" } ] } }
```

### Status codes
| Code | When |
|------|------|
| `200` / `201` | Success / resource created |
| `404 NOT_FOUND` | Unknown resource ID or route |
| `409 CONFLICT` | Duplicate unique value, or invalid state (asset already assigned, renewing a cancelled subscription) |
| `422 VALIDATION_ERROR` | Malformed input (wrong type, value ≤ 0, unknown field, bad enum) |
| `422 BUSINESS_RULE_VIOLATION` | Well-formed input that breaks a rule (inactive employee, used > purchased licenses, renewal before start) |
| `500 INTERNAL_ERROR` | Unexpected error, logged on the server. Internal details are never returned to the client. |

### Endpoints

**Employees**
| Method | Path | Description |
|--------|------|-------------|
| POST | `/employees` | Create an employee |
| GET | `/employees` | List. Query: `department`, `status`, `search`, `sort_by`, `sort_order`, `page`, `page_size` |
| GET | `/employees/{id}` | Get one employee (includes `assigned_asset_count`) |
| PATCH | `/employees/{id}` | Partial update |
| GET | `/employees/{id}/assets` | Assets currently assigned to the employee |
| GET | `/employees/{id}/assignment-history` | Every asset the employee has held *(bonus)* |
| GET | `/employees/departments` | Distinct departments, for filter dropdowns |

**IT assets**
| Method | Path | Description |
|--------|------|-------------|
| POST | `/assets` | Register an asset (optional `assigned_employee_id`) |
| GET | `/assets` | List. Query: `category`, `status`, `assigned_employee_id`, `unassigned`, `search`, `warranty_expiring_within_days`, `sort_by` (`purchase_price`, `purchase_date`, `warranty_expiry_date`, `asset_name`, `asset_code`, `created_at`), `sort_order`, `page`, `page_size` |
| GET | `/assets/{id}` | Full details plus assignment history |
| PATCH | `/assets/{id}` | Update details, status (`Available` / `Under Maintenance` / `Retired`) or notes |
| POST | `/assets/{id}/assign` | Body `{ "employee_id": 3, "notes": "optional" }` |
| POST | `/assets/{id}/unassign` | Optional body `{ "notes": "Returned in good condition" }` |
| GET | `/assets/export` | CSV export using the same filters as the list *(bonus)* |

**Subscriptions**
| Method | Path | Description |
|--------|------|-------------|
| POST | `/subscriptions` | Create a subscription |
| GET | `/subscriptions` | List. Query: `status`, `billing_cycle`, `category`, `provider`, `search`, `auto_renewal`, `renewing_within_days`, `low_utilization`, `sort_by` (`next_renewal_date`, `subscription_cost`, `monthly_equivalent_cost`, `license_utilization`, `subscription_name`, `created_at`), `sort_order`, `page`, `page_size` |
| GET | `/subscriptions/{id}` | Details, computed metrics and renewal history |
| PATCH | `/subscriptions/{id}` | Update status, cost, license usage, renewal date, auto-renewal and other fields |
| POST | `/subscriptions/{id}/renew` | Advance the renewal date by one billing cycle (Active subscriptions only) |
| GET | `/subscriptions/export` | CSV export *(bonus)* |
| GET | `/subscriptions/providers` | Distinct providers |

**Dashboard and settings**
| Method | Path | Description |
|--------|------|-------------|
| GET | `/dashboard/summary` | All KPI cards, plus budget comparison |
| GET | `/dashboard/expenses` | Monthly and annual totals, grouped by category, provider and billing cycle, plus per-subscription rows |
| GET | `/dashboard/upcoming-renewals?days=30` | Active subscriptions renewing between today and today + N days |
| GET | `/dashboard/warranty-expiring?days=30` | Non-retired assets whose warranty ends within N days |
| GET | `/dashboard/asset-distribution` | Asset counts and value by category and by status |
| GET | `/dashboard/license-utilization` | Utilization per active subscription |
| GET | `/dashboard/recommendations` | Cost optimisation and action items *(bonus)* |
| GET / PUT | `/settings/budget` | Read or set the monthly technology budget *(bonus)* |
| GET | `/health` | API and database health check |

**Examples**
```bash
curl "http://localhost:8000/assets?status=Available&category=Laptop"
curl "http://localhost:8000/subscriptions?status=Active&billing_cycle=Monthly"
curl -X POST http://localhost:8000/assets/4/assign -H "Content-Type: application/json" -d '{"employee_id": 2}'
curl -X POST http://localhost:8000/subscriptions/2/renew
```

---

## Business logic

All money is handled with Python `Decimal` (never float) and stored as `NUMERIC(12,2)`. Values are kept at full precision during calculation and **rounded once, half-up to 2 decimal places**, when they are returned. Totals are the rounded sum of unrounded values. For example, three quarterly ₹1,000 subscriptions give a monthly total of exactly ₹1,000.00, not ₹999.99.

| Metric | Formula |
|--------|---------|
| Monthly equivalent | Monthly: cost · Quarterly: cost ÷ 3 · Half-Yearly: cost ÷ 6 · Yearly: cost ÷ 12 |
| Annual equivalent | Monthly: cost × 12 · Quarterly: cost × 4 · Half-Yearly: cost × 2 · Yearly: cost |
| License utilization % | used ÷ purchased × 100 (**low** if < 50%) |
| Unused licenses | purchased − used |
| Est. unused license cost (monthly) | monthly equivalent × (unused ÷ purchased). An estimated allocation, not guaranteed savings |
| Recurring expenses | Sum over **Active** subscriptions only. Cancelled and Expired are excluded. |

The brief's worked example (Google Workspace + GitHub + Cloud Hosting → **₹22,000/month, ₹2,64,000/year**) is an automated test (`test_brief_worked_example_totals`). The seed data contains those same three subscriptions.

**Renewal dates** use calendar months via `dateutil.relativedelta`, not a fixed number of days:

| Current | Cycle | Next |
|---------|-------|------|
| 15 Jan 2027 | Monthly / Quarterly / Half-Yearly / Yearly | 15 Feb / 15 Apr / 15 Jul 2027 / 15 Jan 2028 |
| 31 Jan 2027 | Monthly | 28 Feb 2027 (clamped to month end) |
| 31 Jan 2028 | Monthly | 29 Feb 2028 (leap year) |

Each renewal writes a `subscription_renewals` row. Only **Active** subscriptions can be renewed (otherwise `409`). Auto-renewal is informational only. No payments are processed.

**Dates and IST.** "Today" is always `datetime.now(ZoneInfo("Asia/Kolkata")).date()`, never the server clock, because servers usually run in UTC. Between 00:00 and 05:30 IST a UTC date would be a day behind. A test freezes the clock at 19:00 UTC on 31 Dec and checks that the app treats it as 1 Jan in IST. Alert windows are inclusive: `today ≤ date ≤ today + 30`.

**Asset assignment rules**
1. Only `Available` assets can be assigned. Assigned, Under Maintenance and Retired assets return `409` with a clear reason.
2. Only `Active` employees can receive an asset (`422`).
3. Assigning sets the status to `Assigned` and opens a history row. Unassigning sets it to `Available` and closes the row.
4. `Assigned` cannot be set through PATCH. It is reachable only through `/assign`, so status and assignee cannot get out of sync. Changing the status of an assigned asset requires unassigning it first.
5. Concurrent assign requests are serialised with a row lock (`SELECT … FOR UPDATE`).

---

## Database design

Tables: `employees`, `assets`, `subscriptions` (as specified), plus three additional tables:

| Extra table | Why |
|-------------|-----|
| `asset_assignments` | Audit trail of who held which asset and when (bonus: assignment history) |
| `subscription_renewals` | One row per renewal, with previous date, new date and amount (bonus: renewal history) |
| `app_settings` | Key/value store for the monthly budget. Avoids a single-row table per setting. |

Integrity is enforced **in the database, not only in the API**:

- `UNIQUE` on `employee_id`, `email`, `asset_code` and `serial_number`.
- `CHECK` constraints for every enum, `price > 0`, `cost > 0`, `licenses > 0`, `0 ≤ used ≤ total`, `warranty ≥ purchase`, `renewal ≥ start`, and lowercase emails.
- **Invariant:** `CHECK ((asset_status = 'Assigned') = (assigned_employee_id IS NOT NULL))`. An asset has an assignee if and only if it is Assigned.
- A single nullable FK column `assets.assigned_employee_id → employees.id` (`ON DELETE RESTRICT`) makes it structurally impossible to assign one asset to two employees. A **partial unique index** on `asset_assignments(asset_id) WHERE unassigned_at IS NULL` backs this up in the history table.
- `NUMERIC(12,2)` for money. `DATE` for business dates. `TIMESTAMPTZ` for audit timestamps.
- Indexes on the columns used for filtering and sorting: status, category, department, assignee, provider, billing cycle, warranty expiry, purchase date, and a composite `(subscription_status, next_renewal_date)` for the renewals query.
- `updated_at` is maintained by triggers, so it stays correct even for writes that bypass the API.
- Enums are stored as `VARCHAR` + `CHECK` rather than native `ENUM` types. Values stay readable, and adding a value is a one-line constraint change instead of an `ALTER TYPE` migration.

**Sample data** (`db/seed.sql`): 8 employees (one inactive), 14 assets (every category and status), 10 subscriptions (every billing cycle and status). It includes upcoming renewals, warranties expiring within 30 days, low-utilization subscriptions, and an inactive employee who still holds a laptop. **All dates are relative to the current IST date**, so the dashboard shows meaningful alerts whenever the data is loaded. All names are fictional and all costs are illustrative.

---

## Testing

```bash
pip install -r backend/requirements-dev.txt
pytest                                    # 60 tests on in-memory SQLite (~2 s)

# the same suite against real PostgreSQL
createdb it_asset_test
TEST_DATABASE_URL=postgresql+psycopg://postgres:<pw>@localhost:5432/it_asset_test pytest
```

Coverage includes the brief's worked examples, calendar renewal edge cases (month end, leap year, year rollover), IST boundaries, every validation rule, assignment rules, uniqueness conflicts, filters, sorting and pagination, exclusion of Cancelled and Expired subscriptions from expenses, dashboard alert windows (day 0, day 30 and day 31), an empty database, budget and recommendations, CSV export, and the error-envelope shape. CI runs everything on every push.

---

## Screenshots

| | |
|---|---|
| **Technology dashboard**<br>![](screenshots/01-dashboard.png) | **IT asset list**<br>![](screenshots/02-asset-list.png) |
| **IT asset detail** (assignment, status, history)<br>![](screenshots/03-asset-detail.png) | **Subscription list** (low-utilization highlighting)<br>![](screenshots/04-subscription-list.png) |
| **Subscription detail** (metrics, quick update, renewal history)<br>![](screenshots/05-subscription-detail.png) | **Renewal** (calendar-based date preview)<br>![](screenshots/06-subscription-renewal.png) |

---

## Design decisions

- **FastAPI + Pydantic v2** provide typed validation and free OpenAPI docs. `extra="forbid"` makes typos in request bodies fail loudly instead of being silently ignored.
- **Service layer + pure `finance.py`** keep business rules out of route handlers. The money maths is unit-testable without a database.
- **Defence in depth.** Rules are checked in the UI (instant feedback), the API (authoritative, with clear messages) and the database (last line of defence).
- **PATCH validates the merged record.** For example, lowering `total_licenses` below the current `used_licenses` is rejected even though the request only contains one field.
- **TanStack Query** handles caching, background refetch and invalidation. After an asset is assigned, the asset list, employee counts and dashboard all refresh automatically.
- **Charts** use a colour-blind-safe palette. Single-series charts use one hue, and status colours are used only for status. Every chart has tooltips and value labels, so meaning never depends on colour alone.
- **Seed data uses relative dates**, so the demo never goes stale.

## Known limitations

- **No authentication or role-based access.** This was out of scope for the mandatory requirements. In production the API would sit behind company SSO (e.g. OAuth2/JWT via FastAPI's security utilities), with admin and viewer roles.
- **No email reminders.** Renewal alerts appear on the dashboard and in recommendations. A scheduled job (cron or Celery) could email the `/dashboard/upcoming-renewals` output.
- **No delete endpoints.** These were not required by the brief. Assets are retired rather than deleted, which keeps the audit history intact.
- **Month-end renewals clamp.** A subscription renewing on the 31st moves to the last day of shorter months (31 Jan → 28 Feb), and later renewals continue from that date (28 Feb → 28 Mar). This matches `relativedelta` and most billing systems. Remembering the original anchor day would need an extra column.
- **Dashboard aggregation runs in Python** (using the shared `finance` module) for active subscriptions. This is ideal for hundreds to thousands of rows. At much larger scale it could be moved into SQL views.
- **Schema management uses `schema.sql`, not Alembic migrations.** The ORM models mirror the SQL file. For ongoing development, Alembic would be the next step.
- **Single currency (INR)**, as the brief specifies.
