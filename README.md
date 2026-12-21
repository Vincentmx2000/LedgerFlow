<div align="center">

# LedgerFlow

### Smart Ledger Management System

Manage transactions, contacts, shared expenses, savings goals, and upcoming payments in one connected workspace.

[![Live Demo](https://img.shields.io/badge/LIVE_DEMO-Try_LedgerFlow-111111?style=for-the-badge&logo=vercel&logoColor=white)](https://ledger-flow-six.vercel.app/)
[![GitHub Repository](https://img.shields.io/badge/GITHUB-View_Repository-24292f?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Vincentmx2000/LedgerFlow)

<br>

![React](https://img.shields.io/badge/React-19-61DAFB?style=flat&logo=react&logoColor=black)
![Vite](https://img.shields.io/badge/Vite-Build_Tool-646CFF?style=flat&logo=vite&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-ES6%2B-F7DF1E?style=flat&logo=javascript&logoColor=black)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2_DRF-092E20?style=flat&logo=django&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8_InnoDB-4479A1?style=flat&logo=mysql&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-Styling-06B6D4?style=flat&logo=tailwindcss&logoColor=white)
![Vercel](https://img.shields.io/badge/Frontend-Vercel-000000?style=flat&logo=vercel&logoColor=white)
![Render](https://img.shields.io/badge/Backend-Render-46E3B7?style=flat&logo=render&logoColor=black)

<br>

[Features](#-features) · [Screenshots](#-screenshots) · [Tech Stack](#-tech-stack) · [Getting Started](#-getting-started) · [API Overview](#-api-overview) · [Migration & Rollback](#-data-migration--rollback)

</div>

---

## 📌 About

**LedgerFlow** is a full-stack ledger and money-management application that brings contact management, financial transactions, shared expenses, savings goals, and payment planning together in one connected workspace.

Inspired by business management platforms such as Zoho Books and Vyapar, LedgerFlow focuses on making financial activities easier to organize, manage, and track through a clean interface.

> **Backend Migration Status:** The backend has been migrated from Node.js/Express/MongoDB (`server/`) to **Python, Django REST Framework, and MySQL 8 (InnoDB)** (`backend/`). The original Express backend remains untouched in `server/` as a rollback option.

**Live application:** [ledger-flow-six.vercel.app](https://ledger-flow-six.vercel.app/)

## ✨ Features

| Module | Description |
|---|---|
| **People Management** | Manage customers, suppliers, staff, vendors, and consultants with search, filters, and custom roles. |
| **Transactions** | Record financial transactions, payments, receipts, purchases, and expenses with inflow and outflow tracking. |
| **Vault** | Create savings wallets, set financial targets, add funds with an atomic contribution log, and track progress toward goals. |
| **Split & Collect** | Divide expenses among multiple people, split amounts equally with exact `Decimal` math, validate totals, and track payment status. |
| **Planner** | Schedule upcoming payments, collections, and expenses, and track due dates and completion status. |
| **Dashboard Summaries** | User-isolated financial summary endpoint (`/api/dashboard`) aggregating transactions, vaults, splits, and plans. |
| **Authentication** | Register, sign in, refresh tokens, and log out with JWT token rotation and blacklisting (SimpleJWT). |
| **Dynamic Roles** | Create, rename (cascading onto contacts), and delete custom contact roles per user. |
| **Responsive Interface** | Navigate financial management modules through a consistent React + Tailwind CSS interface. |

## 🖥️ Screenshots

Explore the LedgerFlow interface below.

### Landing Page

<div align="center">
  <img src="https://github.com/user-attachments/assets/24cdf01a-912b-4756-85f9-277518f2ab9b" alt="LedgerFlow landing page" width="100%">
</div>

### Dashboard

<div align="center">
  <img src="https://github.com/user-attachments/assets/8aa1d21d-4560-4b30-9fb0-813650dc4888" alt="LedgerFlow dashboard" width="100%">
</div>

### Transactions

<div align="center">
  <img src="https://github.com/user-attachments/assets/ed73da61-598a-40ca-b19e-214e16c6a0b9" alt="LedgerFlow transactions page" width="100%">
</div>

### Vault

<div align="center">
  <img src="https://github.com/user-attachments/assets/ce5627cd-08d7-43e4-9b8a-776d99cec283" alt="LedgerFlow vault page" width="100%">
</div>

### Planner

<div align="center">
  <img src="https://github.com/user-attachments/assets/d3023e0c-94c3-4fac-8c56-bc5d95e73db1" alt="LedgerFlow planner page" width="100%">
</div>

### Split & Collect

<div align="center">
  <img src="https://github.com/user-attachments/assets/20626a04-6999-4cd6-8053-d6ddaa7f8e35" alt="LedgerFlow split and collect page" width="100%">
</div>

### People Management

<div align="center">
  <img src="https://github.com/user-attachments/assets/2374afab-8413-4bce-a339-916760e3805a" alt="LedgerFlow people management page" width="100%">
</div>

## 🛠️ Tech Stack

### Frontend

- React 19
- Vite
- JavaScript (ES6+)
- Tailwind CSS
- React Router
- Lucide icons

### Backend (New — `backend/`)

- Python 3.13
- Django 5.2 & Django REST Framework
- `djangorestframework-simplejwt` (access + rotating refresh tokens + blacklist)
- `django-cors-headers` & `django-environ`
- Gunicorn & WhiteNoise (production WSGI & static files)

### Database (New)

- **MySQL 8 (InnoDB)** via `mysqlclient` (`django.db.backends.mysql`)
- `utf8mb4` charset and strict transactional SQL mode (`STRICT_TRANS_TABLES`)
- `DecimalField(max_digits=14, decimal_places=2)` for all monetary values
- Foreign keys, `CheckConstraint`s, `UniqueConstraint`s, and composite indexes

### Legacy Backend (Preserved for Rollback — `server/`)

- Node.js, Express 4, MongoDB / Mongoose 8

## 📂 Project Structure

```text
LedgerFlow/
├── backend/              # New Django REST Framework + MySQL 8 backend
│   ├── config/           # settings, urls, wsgi, asgi, exceptions, hashers, health
│   ├── apps/
│   │   ├── accounts/     # Custom User, JWT auth, migrate_from_mongo command
│   │   ├── common/       # BaseLedgerModel, IsOwner permission, decimal/date parsers
│   │   ├── people/       # Person & Role models and CRUD APIs
│   │   ├── transactions/ # Transaction ledger & filtering
│   │   ├── vaults/       # Savings Vaults & VaultContribution audit log
│   │   ├── split_collections/ # SplitCollection & SplitParticipant
│   │   ├── planner/      # PaymentPlan scheduling
│   │   └── dashboard/    # Aggregated user-isolated financial summaries
│   ├── manage.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── Procfile
│   └── build.sh
├── client/               # Existing React 19 + Vite frontend
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   ├── pages/
│   │   └── services/
│   ├── index.html
│   └── package.json
├── server/               # Original Express + MongoDB backend (untouched rollback option)
└── README.md
```

## 🚀 Getting Started

### Prerequisites

- [Python 3.11+](https://www.python.org/)
- [MySQL 8](https://dev.mysql.com/downloads/mysql/)
- [Node.js](https://nodejs.org/)
- [Git](https://git-scm.com/)

### 1. Clone the Repository

```bash
git clone https://github.com/Vincentmx2000/LedgerFlow.git
cd LedgerFlow
```

### 2. Create the MySQL 8 Database

```sql
CREATE DATABASE ledgerflow
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
```

### 3. Set Up the Django Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env` with your MySQL 8 credentials:

```env
DJANGO_SECRET_KEY=replace-with-a-strong-random-secret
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

Run migrations and start the API on port `5000` (matches the existing Vite dev proxy):

```bash
python manage.py migrate
python manage.py runserver 0.0.0.0:5000
```

### 4. Set Up the Frontend

Open a second terminal from the project root:

```bash
cd client
npm install
npm run dev
```

Visit **http://localhost:5173**.

### 5. Run Automated Tests

```bash
cd backend
# Against MySQL 8:
python manage.py test apps.test_ledgerflow --verbosity=2

# Or locally using SQLite in-memory fallback (PowerShell):
$env:DJANGO_DEBUG="True"; $env:USE_SQLITE_FALLBACK="True"; python manage.py test apps.test_ledgerflow --verbosity=2
```

## 🔌 API Overview

All routes preserve compatibility with the existing React frontend (both with and without trailing slashes).

| Module | Base Route | Key Endpoints |
|---|---|---|
| Authentication | `/api/auth` | `POST /register`, `POST /login`, `POST /refresh`, `POST /logout`, `GET /me`, `PUT/PATCH /profile` |
| People | `/api/people` | `GET/POST /`, `GET/PUT/PATCH/DELETE /:id` (filters: `role`, `type`, `group`, `search`) |
| Roles | `/api/roles` | `GET/POST /`, `GET /details`, `PUT/PATCH/DELETE /:id` |
| Transactions | `/api/transactions` | `GET/POST /`, `GET/PUT/PATCH/DELETE /:id` (filters: `type`, `category`, `party`, `uncategorized`, `startDate`, `endDate`, `search`) |
| Vaults | `/api/vaults` | `GET/POST /`, `GET/PUT/PATCH/DELETE /:id`, `POST /:id/add-cash`, `PUT/PATCH /:id/claim`, `GET /:id/contributions` |
| Split & Collect | `/api/split-collections` | `GET/POST /`, `GET/DELETE /:id`, `PUT/PATCH /:id/participants/:participantId/status` |
| Planner | `/api/plans` | `GET/POST /`, `GET/PUT/PATCH/DELETE /:id`, `PUT/PATCH /:id/complete` |
| Dashboard | `/api/dashboard` | `GET /`, `GET /summary` |
| Health Check | `/api/health` | `GET /api/health`, `GET /health`, `GET /` |

Protected routes require `Authorization: Bearer <access_token>`.

## 🔁 Data Migration & Rollback

### Migrating Existing MongoDB Data (Read-Only & Idempotent)

The management command `migrate_from_mongo` never modifies or drops MongoDB collections. Re-running it skips already-imported records using `legacy_mongo_id`.

```bash
# Dry-run from live MongoDB (validates & writes report without committing)
python manage.py migrate_from_mongo --uri "mongodb://127.0.0.1:27017/ledgerflow" --dry-run --report migration_report.json

# Commit import
python manage.py migrate_from_mongo --uri "mongodb://127.0.0.1:27017/ledgerflow" --report migration_report.json

# Or import from mongoexport JSON files
python manage.py migrate_from_mongo --json-dir ./mongo_backup --report migration_report.json
```

Legacy MongoDB bcrypt password hashes (`$2a$` / `$2b$` / `$2y$`) are verified via `config.hashers.MongoBCryptPasswordHasher` and automatically upgraded to Django's PBKDF2 hasher on first login.

### Rollback Plan

The original Node.js/Express backend remains intact in `server/`. To roll back:
1. Stop the Django server.
2. Start the Express server (`npm start` from repo root or `node server/server.js`).
3. If deployed, point `VITE_API_URL` back to the Express deployment.

## 🌐 Deployment

| Component | Platform | Notes |
|---|---|---|
| Frontend | Vercel | Keep existing deployment; update `VITE_API_URL` once Django passes smoke tests |
| Backend | Render / Railway / VPS | Root directory: `backend/`, build: `backend/build.sh`, start: `backend/Procfile` (`gunicorn`) |
| Database | Managed MySQL 8 | Configure `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` (and `DB_SSL_CA` if required) |

### Production Environment Variables (`backend/`)

- `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` (or `DATABASE_URL`)
- `ALLOWED_ORIGINS` (include your Vercel origin)
- `SECURE_SSL_REDIRECT=True`, `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`
- On Linux hosts, install `default-libmysqlclient-dev` and `pkg-config` to compile `mysqlclient`.

## 🔒 Security

- Passwords hashed with Django PBKDF2 (and seamless upgrade from legacy bcrypt hashes).
- JWT access tokens + rotating, blacklisted refresh tokens via SimpleJWT.
- Strict per-user data isolation on every queryset and foreign-key reference (`party`/`person`).
- Atomic database transactions and `select_for_update()` locking on vault balance mutations.
- All secrets stored in environment variables; `.env` files are excluded via `.gitignore`.
- Explicit CORS allowlist and HTTPS security flags for production.

## 👨‍💻 Author

**Vincent** — Full-Stack Developer

[![GitHub](https://img.shields.io/badge/GitHub-Vincentmx2000-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Vincentmx2000)

---

<div align="center">

**LedgerFlow — Keep your finances organized.**

[Live Demo](https://ledger-flow-six.vercel.app/) · [GitHub Repository](https://github.com/Vincentmx2000/LedgerFlow)

</div>
