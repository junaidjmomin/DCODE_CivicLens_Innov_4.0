# CivicLens Blockchain System (Sepolia Testnet)

This directory contains the smart contracts for the CivicLens platform, deployed on the Sepolia Ethereum Testnet.

## Deployed Contracts (Sepolia)

| Contract | Address | Description |
|----------|---------|-------------|
| **Audit Registry** | `0x4E3a67A24fE791a002b73CD7DF0af346cA52c082` | Immutable log of all system actions |
| **Fund Release** | `0x98C83396ac9D8Af9F3551a2Ac229C3d2530C0d9A` | Escrow and payment logic for contractors |
| **Issue Lifecycle** | `0x6A6F039A9c332059533bcaD0cA08c1d7018f7b28` | Tracks issue status from report to resolution |

## Contract Architecture

### IssueLifecycle.sol
- **recordIssue**: Creates a new issue record with IPFS hash and initial risk score.
- **updateStatus**: Updates issue status (e.g., Reported -> InProgress) with audit trail.
- **assignIssue**: Assigns an issue to a municipal official.

### FundRelease.sol
- **createEscrow**: Locks funds for a specific issue repair.
- **verifyAndRelease**: Releases funds to contractor upon verification (geo-tagged proof).

### AuditRegistry.sol
- **createRecord**: Generic audit logging for compliance and transparency.

## Verification
You can verify transactions and contract state on Sepolia Etherscan:
https://sepolia.etherscan.io/address/0x6A6F039A9c332059533bcaD0cA08c1d7018f7b28

## Usage in Backend
The backend service (`app/services/blockchain_service.py`) interacts with these contracts using Web3.py and a configured private key.
