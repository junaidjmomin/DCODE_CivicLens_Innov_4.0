# Issue Reporting Sequence

Derived from `mobile-web/src/App.jsx` and `backend/app/routers/issues.py`.
The sequence is a code walkthrough, not evidence of a successful live transaction.

```mermaid
sequenceDiagram
    actor Surveyor
    participant UI as Mobile web
    participant Auth as Auth router
    participant Issues as Issues router
    participant Triage as Triage services
    participant DB as SQLAlchemy database
    participant External as Optional AI / IPFS / chain
    participant WS as WebSocket service
    participant Dashboard
    Surveyor->>UI: Choose surveyor role
    UI->>Auth: POST /api/v1/auth/login (JSON)
    opt Missing demo surveyor account
        UI->>Auth: POST /api/v1/auth/register
        UI->>Auth: Retry login
    end
    Auth-->>UI: JWT and profile
    Surveyor->>UI: Capture image and location
    UI->>Issues: POST /api/v1/issues/ (multipart + bearer token)
    Issues->>Triage: Check anomalies, duplicates, ward and priority
    opt AI provider keys configured
        Issues->>External: Classify image (Groq, Gemini, OpenAI fallback)
        External-->>Issues: Analysis or provider failure
    end
    Note over Issues,Triage: Missing AI yields default classification, not validated inspection
    Issues->>DB: Persist report, metadata and assignment
    opt Evidence storage or chain configured
        Issues->>External: Upload issue evidence / record lifecycle
        External-->>Issues: Reference, failure, or simulated chain identifier
        Issues->>DB: Update reference fields
    end
    Issues->>WS: Broadcast issue and priority updates
    WS-->>Dashboard: NEW_ISSUE / PRIORITY_ALERT
    Issues-->>UI: Tracking ID and issue response
```

## Follow-On Paths

Engineers query `/api/v1/issues/my/tasks` and submit before/after evidence to
`/{tracking_id}/resolve`. Closure has a separate `/{tracking_id}/close` route.
Invoice analysis uses `/api/v1/funds/upload-bill`; approval uses
`/api/v1/funds/{fund_id}/approve`. These routes are not a verified payment system.
Several client methods and older scripts target different endpoint shapes;
the FastAPI OpenAPI schema is the source of truth when comparing clients.

Database, local media, IPFS and chain operations are not one atomic transaction.
Review failure handling and reconciliation before considering any deployment.
