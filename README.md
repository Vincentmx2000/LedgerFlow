# LedgerFlow — Smart Ledger Management System

LedgerFlow is a full-stack financial ledger application for tracking contacts, transactions, savings vaults, split expenses, and scheduled financial plans.

> **Migration Status:** The backend has been migrated from Node.js/Express/MongoDB (`server/`) to **Python, Django REST Framework, and MySQL 8 (InnoDB)** (`backend/`). The original Express backend remains untouched in `server/` as a rollback option.

---

## Architecture

| Layer | Directory | Technology Stack |
|---|---|---|
| **Frontend** | `client/` | React 19, Vite, JavaScript (ES6+), Tailwind CSS, React Router, Lucide Icons |
| **Backend (New)** | `backend/` | Python 3.13, Django 5.2, Django REST Framework, SimpleJWT, `mysqlclient`, Gunicorn, WhiteNoise |
| **Database (New)** | — | **MySQL 8 (InnoDB)** with `utf8mb4`, `STRICT_TRANS_TABLES`, `DecimalField` precision, check constraints & indexes |
| **Backend (Legacy Rollback)** | `server/` | Node.js, Express 4, MongoDB/Mongoose (preserved untouched) |

---

## Quick Start (Django + MySQL 8)

### 1. Create MySQL 8 Database

```sql
CREATE DATABASE ledgerflow
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

### 2. Configure Environment

```bash
cd backend
cp .env.example .env
```

Edit `backend/.env` with your MySQL 8 credentials:

```env
DJANGO_SECRET_KEY=your-strong-random-secret
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=ledgerflow
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=127.0.0.1
DB_PORT=3306

USE_SQLITE_FALLBACK=False
CLIENT_URL=http://localhost:5173
```

### 3. Install Dependencies, Migrate & Run

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:5000
```

Running Django on port `5000` allows the existing Vite dev proxy (`client/vite.config.js`) to connect with zero frontend changes!

### 4. Start the React Frontend

```bash
cd client
npm install
npm run dev
```

Open `http://localhost:5173`.

---

## API Endpoints

All endpoints preserve backward compatibility with the existing React frontend (both with and without trailing slashes).

### Health
- `GET /api/health`, `GET /health`, `GET /` — Returns API status, version, backend engine, and live DB connectivity check.

### Authentication (`/api/auth`)
- `POST /api/auth/register` — Register user; returns `token`, `access`, `refresh`, and `user`.
- `POST /api/auth/login` — Authenticate with email/password; returns JWT pair + legacy `token`.
- `POST /api/auth/refresh` (alias: `/api/auth/token/refresh`) — Rotate refresh token & issue new access token.
- `POST /api/auth/logout` — Blacklist refresh token server-side.
- `GET /api/auth/me` — Fetch authenticated user profile.
- `PUT/PATCH /api/auth/profile` — Update `name` and `currency`.

### People & Custom Roles (`/api/people`, `/api/roles`)
- `GET /api/people` — Filter by `role`, `type`, `group`, `search`.
- `POST /api/people` — Create contact (validates 10-digit phone, optional email, role/type sync).
- `GET/PUT/PATCH/DELETE /api/people/:id` — User-isolated contact CRUD.
- `GET /api/roles` — Returns 5 default roles + user custom roles.
- `POST /api/roles` — Create case-insensitive unique custom role.
- `GET /api/roles/details` — List custom role objects with IDs.
- `PUT/PATCH/DELETE /api/roles/:id` — Rename (cascades to contacts) or delete custom role.

### Transactions (`/api/transactions`)
- `GET /api/transactions` — Filter by `type`, `category`, `party`, `uncategorized`, `startDate`, `endDate`, `search`.
- `POST /api/transactions` — Create `Sale`, `Purchase`, `Payment`, `Receipt`, or `Expense` (`DecimalField`, `amount > 0`).
- `GET/PUT/PATCH/DELETE /api/transactions/:id` — User-isolated transaction CRUD.

### Vaults (`/api/vaults`)
- `GET /api/vaults` — Filter by `status`, `search`.
- `POST /api/vaults` — Create savings wallet (logs initial `VaultContribution` atomically).
- `GET/PUT/PATCH/DELETE /api/vaults/:id` — View (with recent contributions), update, or delete vault.
- `POST /api/vaults/:id/add-cash` — Atomic `select_for_update()` cash addition; auto-transitions to `Target Met`.
- `PUT/PATCH /api/vaults/:id/claim` — Marks vault `Claimed` only when `currentAllocated >= targetAmount`.
- `GET /api/vaults/:id/contributions` — Contribution history log.

### Split & Collect (`/api/split-collections`)
- `GET /api/split-collections` — List shared expense collections with populated participants.
- `POST /api/split-collections` — Atomic creation with exact `Decimal` total validation and optional `splitMode: "equal"`.
- `GET/DELETE /api/split-collections/:id` — View or delete collection.
- `PUT/PATCH /api/split-collections/:id/participants/:participantId/status` — Toggle `Paid` / `Pending`.

### Planner (`/api/plans`)
- `GET /api/plans` — Filter by `status`, `activityType`, `search`; ordered by `scheduledDate`.
- `POST /api/plans` — Create `Payment`, `Collection`, `Expense`, or `Other` plan.
- `GET/PUT/PATCH/DELETE /api/plans/:id` — Plan CRUD.
- `PUT/PATCH /api/plans/:id/complete` — Mark plan `Completed` or reopen as `Upcoming`.

### Dashboard (`/api/dashboard`)
- `GET /api/dashboard` (alias: `/api/dashboard/summary`) — Exact `Decimal`-computed summaries for transactions, people, vaults, splits, and planner strictly scoped to the authenticated user.

---

## Migrating Existing MongoDB Data (Read-Only & Idempotent)

The Django management command `migrate_from_mongo` never modifies or drops MongoDB collections. Re-running it skips already-imported records via `legacy_mongo_id`.

```bash
# Dry-run from live MongoDB (validates & writes JSON report without committing)
python manage.py migrate_from_mongo --uri "mongodb://127.0.0.1:27017/ledgerflow" --dry-run --report migration_report.json

# Commit import
python manage.py migrate_from_mongo --uri "mongodb://127.0.0.1:27017/ledgerflow" --report migration_report.json

# Or import from mongoexport JSON files
python manage.py migrate_from_mongo --json-dir ./mongo_backup --report migration_report.json
```

Legacy MongoDB bcrypt password hashes (`$2a$` / `$2b$` / `$2y$`) are preserved via `config.hashers.MongoBCryptPasswordHasher` and automatically upgraded to Django's PBKDF2 hasher on each user's first successful login.

---

## Running Automated Tests

```bash
cd backend
# Against MySQL 8 (uses configured DB_* env vars; Django creates/destroys a test DB):
python manage.py test apps.test_ledgerflow --verbosity=2

# Or without MySQL credentials locally (SQLite in-memory fallback):
# PowerShell:
$env:DJANGO_DEBUG="True"; $env:USE_SQLITE_FALLBACK="True"; python manage.py test apps.test_ledgerflow --verbosity=2
```

---

## Deployment

### Backend (Render / Railway / VPS)
- Root directory: `backend/`
- Build script: `backend/build.sh` (`pip install`, `collectstatic`, `migrate`)
- Start command (`backend/Procfile`):
  `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 60`
- Required production env vars: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `ALLOWED_ORIGINS`, `SECURE_SSL_REDIRECT=True`, `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`.
- Note for Linux hosts: install `default-libmysqlclient-dev` and `pkg-config` so `mysqlclient` builds cleanly.

### Frontend (Vercel)
Keep the existing Vercel deployment unchanged. Once the Django backend passes production smoke tests, update `VITE_API_URL` in Vercel to point to the new Django service URL.

---

## Rollback Plan

The original Node.js/Express backend remains intact in `server/`. To roll back:
1. Stop the Django server.
2. Start the Express server (`npm start` from repo root or `node server/server.js`).
3. If deployed, point `VITE_API_URL` back to the Express deployment.

