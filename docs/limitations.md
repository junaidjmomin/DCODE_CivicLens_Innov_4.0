# Scope And Limitations

- **Prototype, not adoption evidence.** Original landing copy contained unverified
  city counts, named testimonials, resolution percentages and fraud guarantees.
  These have been replaced with workflow descriptions. Any remaining labeled
  design samples are illustrative, not customer or financial results.
- **Not deployment-ready authentication.** Mobile web and several native/legacy
  paths use shared demo-account shortcuts. Role enforcement and account lifecycle
  need review. The backend's role dependency helper is incomplete. The dashboard
  has no comprehensive sign-in gate; some API payloads differ from active routes.
- **Service fallbacks are not validation.** Default image classifications, repair
  estimates and budget assumptions are heuristics. A synthetic transaction hash
  is not a receipt. Blockchain services include mock budgets, mock completion
  checks and mock currency conversion. No funds were released or chain writes made.
- **No production guarantees.** There is no verified deployment, benchmark,
  independent AI accuracy evaluation, audit, service SLA or municipal integration.
  Monitoring and notification code does not establish reliable outbound delivery.
- **Data and privacy.** Historical SQLite files, uploaded images/invoices, device
  inventories and diagnostic output were removed from the tracked tree and archived
  privately. No real user data is needed for the portfolio. Validate file uploads,
  data retention and access control before processing any real evidence.
- **Operational gaps.** CORS is permissive, WebSocket broadcasts are process-local,
  and API/media/chain writes are not atomic. Static mounts are not a complete SPA
  deep-link/reverse-proxy deployment configuration. External maps/images/fonts can
  require network access; map coverage is specific to the bundled KML.
- **Dependencies and coverage.** Legacy pinned and unpinned requirement sets coexist.
  The local manifest avoids unused heavy model packages but is not an upgrade of
  all legacy dependencies. Historical `test_*.py` scripts are not a safe isolated
  test suite. Native apps, external integrations and end-to-end fund flows remain
  unverified. See [verification](verification.md) for actual checks and blockers.
- **History is separate.** This cleanup does not remove sensitive data from old
  Git commits. Rotation, history sanitization and publication must be handled by
  the repository owner before public distribution. Do not reuse historical keys.
