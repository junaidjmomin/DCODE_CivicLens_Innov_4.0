# CivicLens Contract Prototype

Solidity 0.8.19 contracts retained with their original SPDX MIT headers:

- `IssueLifecycle.sol`: report records, assignment, and status history.
- `FundRelease.sol`: escrow and authorized release logic.
- `AuditRegistry.sol`: audit records and action references.

Hardhat configuration includes an in-process network and historical external
network entries. This cleanup does not assert that previously listed addresses
are deployed, owned by this repository, or verified. No chain transactions,
fund releases, deployment, or explorer verification were performed.

The backend uses its own ABIs and Web3 integration; compile success alone would
not prove ABI/deployment compatibility. Several no-key paths synthesize hash-like
IDs, and enhanced fund paths include mock budget and conversion assumptions.
Do not present those as receipts or financial outcomes.

Review [architecture](../docs/architecture.md) and [limitations](../docs/limitations.md).
Do not run deploy/provider scripts during frontend-only portfolio inspection.
