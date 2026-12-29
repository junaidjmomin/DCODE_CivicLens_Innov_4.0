# CivicLens

A civic-infrastructure reporting prototype exploring image-assisted triage,
ward-level work assignment, resolution evidence, and reviewable fund records.
Developed by the CivicLens Team as a hackathon project, not a deployed municipal service.

## Dashboard Preview

![CivicLens dashboard production preview in its offline state](docs/screenshots/dashboard.png)

Actual local production preview without a backend connection. Zero values reflect
the offline state, not measured civic activity or real-world outcomes.

## What Is Here

- **Dashboard:** React 18, Vite, Leaflet, and Recharts views for issues, maps,
  analytics, reports, and fund tracking.
- **Field workflow:** a React mobile-web interface for surveyors and ward engineers,
  plus separate Expo and Flutter client implementations.
- **Backend:** FastAPI with async SQLAlchemy, local SQLite defaults, KML ward
  boundaries, image hashing, risk scoring, and WebSocket updates.
- **Integration experiments:** optional Groq/Gemini/OpenAI analysis, Pinata evidence
  storage, and Solidity issue-lifecycle, fund-release, and audit contracts.

The integrations are not required to inspect the frontend. Missing AI services
produce defaults or review-required results; some blockchain paths fabricate
transaction-shaped identifiers when unconfigured. Those are **not on-chain proof**.
No production adoption, savings, accuracy, or response-time guarantees are claimed.

## Run Locally

Use Node.js 22.12+ and npm. From the repository root:

```powershell
npm ci --workspace dashboard --include-workspace-root=false --ignore-scripts --no-audit --no-fund
npm run dashboard:dev -- --host 127.0.0.1
```

Open [the dashboard](http://localhost:3000/dashboard/). Without a backend, its
offline/error state is expected; zero values are not measured civic outcomes.
In another terminal, the field interface can be previewed independently:

```powershell
cd mobile-web
npm ci --ignore-scripts --no-audit --no-fund
npm run dev -- --host 127.0.0.1
```

Open [mobile web](http://localhost:5173). Frontend previews do not require login,
issue submission, fund approval, or external-service credentials.

See [local setup](docs/local-setup.md) for the isolated Python 3.11 backend,
environment-file placement, frontend variants, and verification commands.

## Design And Evidence

- [Architecture and component boundaries](docs/architecture.md)
- [Issue-reporting sequence](docs/issue-workflow.md)
- [Screenshots and capture conditions](docs/screenshots/README.md)
- [Known limitations and safety boundaries](docs/limitations.md)
- [Verification record](docs/verification.md)

## Verification

The dashboard production build and six focused backend configuration tests have
passed locally. These checks do not establish end-to-end functionality or validate
external providers, blockchain transactions, or municipal deployment.

[Portfolio checks](.github/workflows/portfolio-checks.yml) build the dashboard,
run the six configuration tests with isolated dependencies, and check repository
hygiene, Python syntax, package manifests, documentation links, and configuration
defaults. No external services or credentials are required.

## Attribution And License

CivicLens is a team project attributed to **CivicLens Team** in `package.json`.
The Solidity contracts carry SPDX MIT headers. No sole-authorship claim or
government or customer endorsement is implied.

Original project code is licensed under the [MIT License](LICENSE), unless a
file or component states otherwise. Contributor credits, existing copyright
notices, bundled assets and third-party license terms are preserved.
