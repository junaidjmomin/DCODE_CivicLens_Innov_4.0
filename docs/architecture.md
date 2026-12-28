# Architecture

This diagram describes code present in this checkout, not a deployed service.
Solid arrows are application paths; dashed arrows require optional configuration.

```mermaid
flowchart TB
    subgraph Clients[Client implementations]
        Dashboard[dashboard: React 18 / Vite]
        Field[mobile-web: React 19 / Vite]
        Native[mobile: Expo / React Native]
        Flutter[flutter_mobile: Flutter / Dart]
    end
    Landing[civic-landing: Vite marketing prototype]
    NextLanding[civiclens-landing: Next.js alternative]
    API[backend/main.py: FastAPI]
    Routes[Auth / Issues / Wards / Analytics / Funds]
    WS[WebSocket router and in-process broadcasts]
    Triage[Image hashes / anomalies / risk scoring / ward lookup]
    DB[(SQLAlchemy: local SQLite by default)]
    Uploads[(Local uploads directory)]
    KML[Bundled Mumbai and Navi Mumbai KML]
    AI[Groq / Gemini / OpenAI]
    IPFS[Pinata / IPFS]
    Chain[Web3 service / Sepolia contracts]
    Solidity[IssueLifecycle / FundRelease / AuditRegistry]
    Dashboard -->|/api/v1 via Vite proxy| API
    Field -->|/api/v1 via Vite proxy| API
    Native -->|configured API URL| API
    Flutter -->|configured API URL| API
    API --> Routes
    API --> WS
    Dashboard <-->|/ws/dashboard| WS
    Field <-->|/ws/mobile/user_id| WS
    Routes --> Triage
    Routes --> DB
    Routes --> Uploads
    Triage --> KML
    Routes -.-> AI
    Routes -.-> IPFS
    Routes -.-> Chain
    Chain -.-> Solidity
    DB -.-> PostgreSQL[(Optional PostgreSQL / asyncpg)]
```

## Reading The Implementation

| Concern | Source |
| --- | --- |
| App startup, CORS, route mounting, static builds | `backend/main.py` |
| Settings and async sessions | `backend/app/core/config.py`, `database.py` |
| Report, assignment, resolution, closure | `backend/app/routers/issues.py` |
| Invoice analysis and approval | `backend/app/routers/funds.py` |
| Ward geometry | `backend/app/services/ward_service.py`, `backend/app/data/` |
| Image hashes and triage | `duplicate_detection.py`, `risk_scoring.py`, `priority_override.py` in `backend/app/services/` |
| Provider fallback order | `backend/app/services/ai_vision.py` |
| Evidence and chain integration | `ipfs_service.py`, `blockchain_service.py` in `backend/app/services/` |
| Contract source | `blockchain/contracts/` |

`dashboard` and `mobile` are root npm workspaces. The other JavaScript projects
have independent package manifests and installs. The two landing pages are
alternative prototypes, not additional required backend services.

When their `dist` directories exist, FastAPI mounts the dashboard at `/dashboard`
and mobile web at `/`. In development Vite proxies API requests to port 8000.
There is no durable event broker in the demonstrated WebSocket path; process-local
notifications are not a distributed delivery guarantee. Redis/Celery dependencies
in the older requirements file do not establish an operational queue deployment.
