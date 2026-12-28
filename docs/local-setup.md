# Local Setup

## Frontend-Only Inspection

Use Node.js 22.12+ (the mobile-web Vite 7 project needs a newer Node than the old
README's Node 18 suggestion). Run each command from the directory stated below.
No provider keys, wallet, database dump, or backend are needed for the initial UI.

| Directory | Install | Start | URL |
| --- | --- | --- | --- |
| Repository root (dashboard only) | `npm ci --workspace dashboard --include-workspace-root=false --ignore-scripts --no-audit --no-fund` | `npm run dashboard:dev -- --host 127.0.0.1` | `http://localhost:3000/dashboard/` |
| `mobile-web` | `npm ci --ignore-scripts --no-audit --no-fund` | `npm run dev -- --host 127.0.0.1` | `http://localhost:5173` |
| `civic-landing` (alternative) | `npm ci --ignore-scripts --no-audit --no-fund` | `npm run dev -- --host 127.0.0.1 --port 3001` | `http://localhost:3001` |
| `civiclens-landing` (alternative) | `npm ci --ignore-scripts --no-audit --no-fund` | `npm run dev -- --hostname 127.0.0.1 --port 3001` | `http://localhost:3001` |

Run only one landing variant on port 3001 at a time. Some landing CTAs are visual
placeholders. The dashboard deliberately shows connection errors with no backend.
Its routing base is `/dashboard/`, including the Vite build. Native Expo and
Flutter clients are separate implementations and were not validated by this cleanup.

## Isolated Backend (Optional)

Use Python 3.11. The historical requirements pin older Torch packages; Python
3.13 is not a drop-in replacement. The lightweight manifest below covers the
SQLite API imports and offline tests without model downloads or cloud drivers.
It is not a production dependency/security certification.

From the repository root in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-local.txt
Copy-Item .env.example backend/.env
```

Generate a fresh local `JWT_SECRET_KEY` into the ignored `backend/.env` before
testing authentication. Do not reuse any historical demo secret or wallet.
Leave all external-service keys and contract addresses blank; remove inherited
service-key environment variables from the terminal used to run the app.
The backend reads `.env` relative to its working directory, **not** the root.
No `.env` file or private database is supplied in the repository.

From `backend`:

```powershell
..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

The API schema is at `http://localhost:8000/docs`. Startup creates SQLite tables
and local upload/log state. Fresh databases contain no users, wards or civic issues.
Bundled KML lookup data is distinct from ward rows in the database. Do not run
the legacy seed, migration, provider-quota, chain, or end-to-end scripts blindly:
some contain demo credentials, write data, contact providers, or attempt chain work.
Backend full startup is not certified; see the verification record for blockers.

The mobile-web role buttons use a shared demo login and may auto-register a
surveyor. Engineer access assumes pre-existing ward accounts. These shortcuts
are unsuitable for real users; frontend-only screenshots do not exercise them.
Some no-key chain helpers return synthetic transaction-shaped hashes, so even
local backend inspection must not be represented as verified blockchain activity.

## Configuration Names

`.env.example` lists the backend's actual names: `JWT_SECRET_KEY`, `PRIVATE_KEY`,
`ISSUE_LIFECYCLE_CONTRACT`, `FUND_RELEASE_CONTRACT`, `AUDIT_REGISTRY_CONTRACT`,
`PINATA_API_KEY`, `PINATA_SECRET_KEY` and optional AI provider keys. The previous
`SECRET_KEY`, `BLOCKCHAIN_PRIVATE_KEY`, `ISSUE_REGISTRY_CONTRACT` and IPFS project
variables did not match the active services. `dashboard/.env.example` contains
only the public `VITE_API_URL`; never put secrets in browser-prefixed variables.

PostgreSQL requires separately installing `asyncpg` in the venv and reviewing
SSL/URL handling. No cloud database connection or chain deployment is needed
for portfolio inspection, and neither was performed in this cleanup.

## Checks

Run serially, especially on memory-constrained machines:

```powershell
# From root: standard-library source/documentation checks, no app imports
.\.venv\Scripts\python.exe tools/check_portfolio.py
npm run dashboard:build
# From backend: focused offline tests only, not the legacy network scripts
..\.venv\Scripts\python.exe -m pytest tests/ -q
# From mobile-web or civic-landing, after their own install
npm run build
npm run lint
```

Dashboard lint currently lacks a checked-in ESLint configuration. Next.js and
native builds are separate checks, not implied by a Vite build passing. Do not
run deploy scripts or provider tests as part of a local documentation check.

The Vite projects have local tsconfig files to avoid inheriting the root Expo
configuration. To work on Expo instead, install all root workspaces with
`npm ci --ignore-scripts --no-audit --no-fund`; a dashboard-only install does not
include the mobile dependencies.
