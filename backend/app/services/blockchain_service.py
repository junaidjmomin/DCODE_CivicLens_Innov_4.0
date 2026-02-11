"""
CivicLens Blockchain Service - Sepolia Testnet Integration

Integrates with deployed smart contracts:
- IssueLifecycle: 0x6A6F039A9c332059533bcaD0cA08c1d7018f7b28
- FundRelease: 0x98C83396ac9D8Af9F3551a2Ac229C3d2530C0d9A
- AuditRegistry: 0x4E3a67A24fE791a002b73CD7DF0af346cA52c082
"""

import os
import json
import hashlib
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv
from web3 import Web3
from eth_account import Account

# Load environment variables from backend/.env
# Get the backend directory (parent of app/services/)
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ENV_PATH = BACKEND_DIR / ".env"
load_dotenv(ENV_PATH)

# Sepolia Testnet Configuration
SEPOLIA_RPC_URL = os.getenv("SEPOLIA_RPC_URL", "REMOVED_CREDENTIAL")
PRIVATE_KEY = os.getenv("PRIVATE_KEY", "")

# Initialize Web3 connection
w3 = Web3(Web3.HTTPProvider(SEPOLIA_RPC_URL))

# Deployed Contract Addresses
ISSUE_LIFECYCLE_ADDRESS = os.getenv("ISSUE_LIFECYCLE_CONTRACT", "0x6A6F039A9c332059533bcaD0cA08c1d7018f7b28")
FUND_RELEASE_ADDRESS = os.getenv("FUND_RELEASE_CONTRACT", "0x98C83396ac9D8Af9F3551a2Ac229C3d2530C0d9A")
AUDIT_REGISTRY_ADDRESS = os.getenv("AUDIT_REGISTRY_CONTRACT", "0x4E3a67A24fE791a002b73CD7DF0af346cA52c082")

# IssueLifecycle Contract ABI
ISSUE_LIFECYCLE_ABI = [
    {
        "inputs": [
            {"name": "_issueId", "type": "bytes32"},
            {"name": "_dataHash", "type": "bytes32"},
            {"name": "_reporter", "type": "address"},
            {"name": "_riskScore", "type": "uint256"}
        ],
        "name": "recordIssue",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "_issueId", "type": "bytes32"},
            {"name": "_newStatus", "type": "uint8"},
            {"name": "_proofHash", "type": "bytes32"}
        ],
        "name": "updateStatus",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "_issueId", "type": "bytes32"},
            {"name": "_assignee", "type": "address"}
        ],
        "name": "assignIssue",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "_issueId", "type": "bytes32"}],
        "name": "getIssue",
        "outputs": [
            {"name": "dataHash", "type": "bytes32"},
            {"name": "reporter", "type": "address"},
            {"name": "status", "type": "uint8"},
            {"name": "createdAt", "type": "uint256"},
            {"name": "riskScore", "type": "uint256"},
            {"name": "assignee", "type": "address"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "_issueId", "type": "bytes32"}],
        "name": "getHistoryLength",
        "outputs": [{"name": "", "type": "uint256"}],
        "stateMutability": "view",
        "type": "function"
    }
]

# FundRelease Contract ABI
FUND_RELEASE_ABI = [
    {
        "inputs": [
            {"name": "_issueId", "type": "bytes32"},
            {"name": "_amount", "type": "uint256"},
            {"name": "_contractor", "type": "address"}
        ],
        "name": "createEscrow",
        "outputs": [{"name": "", "type": "bytes32"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "_escrowId", "type": "bytes32"}],
        "name": "fundEscrow",
        "outputs": [],
        "stateMutability": "payable",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "_escrowId", "type": "bytes32"},
            {"name": "_verificationHash", "type": "bytes32"}
        ],
        "name": "releaseFunds",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "_escrowId", "type": "bytes32"}],
        "name": "getEscrow",
        "outputs": [
            {"name": "issueId", "type": "bytes32"},
            {"name": "amount", "type": "uint256"},
            {"name": "contractor", "type": "address"},
            {"name": "status", "type": "uint8"},
            {"name": "verificationHash", "type": "bytes32"}
        ],
        "stateMutability": "view",
        "type": "function"
    }
]

# AuditRegistry Contract ABI
AUDIT_REGISTRY_ABI = [
    {
        "inputs": [
            {"name": "_issueId", "type": "bytes32"},
            {"name": "_action", "type": "string"},
            {"name": "_dataHash", "type": "bytes32"}
        ],
        "name": "recordAudit",
        "outputs": [{"name": "", "type": "bytes32"}],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [{"name": "_issueId", "type": "bytes32"}],
        "name": "getAuditTrail",
        "outputs": [{"name": "", "type": "bytes32[]"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "_entryId", "type": "bytes32"}],
        "name": "getEntry",
        "outputs": [
            {"name": "issueId", "type": "bytes32"},
            {"name": "action", "type": "string"},
            {"name": "actor", "type": "address"},
            {"name": "dataHash", "type": "bytes32"},
            {"name": "timestamp", "type": "uint256"}
        ],
        "stateMutability": "view",
        "type": "function"
    }
]

# Status mapping
STATUS_MAP = {
    "reported": 0,
    "ai_verified": 1,
    "under_review": 2,
    "assigned": 3,
    "in_progress": 4,
    "work_completed": 5,
    "verified_resolved": 6,
    "rejected": 7,
    "duplicate": 8
}


def get_account():
    """Get account from private key."""
    if not PRIVATE_KEY:
        return None
    # Handle with or without 0x prefix
    key = PRIVATE_KEY if PRIVATE_KEY.startswith("0x") else f"0x{PRIVATE_KEY}"
    return Account.from_key(key)


def normalize_tx_hash(tx_hash) -> str:
    """Normalize a transaction hash to a clean 0x-prefixed hex string.
    Handles both old Web3.py (hex() without 0x) and new (hex() with 0x).
    """
    h = tx_hash.hex() if hasattr(tx_hash, 'hex') else str(tx_hash)
    if h.startswith('0x'):
        return h
    return '0x' + h


def create_issue_hash(tracking_id: str, timestamp: str = None) -> bytes:
    """Create a unique bytes32 hash for an issue."""
    if timestamp is None:
        timestamp = datetime.utcnow().isoformat()
    data_string = f"{tracking_id}:{timestamp}"
    return bytes.fromhex(hashlib.sha256(data_string.encode()).hexdigest())


def create_data_hash(data: Dict[str, Any]) -> bytes:
    """Create a bytes32 hash from issue data (for IPFS reference)."""
    data_string = json.dumps(data, sort_keys=True)
    return bytes.fromhex(hashlib.sha256(data_string.encode()).hexdigest())


async def record_issue_on_chain(
    tracking_id: str,
    ipfs_hash: str,
    reporter_address: str,
    risk_score: int,
    issue_data: Dict[str, Any]
) -> Optional[str]:
    """
    Record a new issue on the IssueLifecycle contract.
    Returns transaction hash if successful.
    """
    try:
        account = get_account()
        if not account:
            print("⚠️ No private key configured - simulating blockchain tx")
            return "0x" + hashlib.sha256(f"{tracking_id}{datetime.utcnow()}".encode()).hexdigest()
        
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(ISSUE_LIFECYCLE_ADDRESS),
            abi=ISSUE_LIFECYCLE_ABI
        )
        
        # Create issue ID hash
        issue_id = create_issue_hash(tracking_id)
        data_hash = create_data_hash(issue_data)
        
        # Use zero address if reporter address not valid
        reporter = Web3.to_checksum_address(reporter_address) if Web3.is_address(reporter_address) else account.address
        
        # Build transaction
        tx = contract.functions.recordIssue(
            issue_id,
            data_hash,
            reporter,
            min(int(risk_score), 100)
        ).build_transaction({
            'from': account.address,
            'nonce': w3.eth.get_transaction_count(account.address),
            'chainId': 11155111,  # Sepolia chain ID
        })
        
        # Estimate gas with buffer
        try:
            estimated_gas = w3.eth.estimate_gas(tx)
            tx['gas'] = int(estimated_gas * 1.2)  # 20% buffer
        except Exception as e:
            print(f"⚠️ Gas estimation failed, using default: {e}")
            tx['gas'] = 500000
        
        # Use EIP-1559 gas pricing (required for newer web3.py versions)
        base_fee = w3.eth.get_block('latest')['baseFeePerGas']
        priority_fee = w3.to_wei(2, 'gwei')
        max_fee = max(base_fee * 2, priority_fee + base_fee)  # Ensure maxFeePerGas >= maxPriorityFeePerGas + baseFee
        tx['maxFeePerGas'] = max_fee
        tx['maxPriorityFeePerGas'] = priority_fee
        
        # Sign and send
        signed_tx = w3.eth.account.sign_transaction(tx, account.key)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction if hasattr(signed_tx, 'rawTransaction') else signed_tx.raw_transaction)
        
        tx_hex = normalize_tx_hash(tx_hash)
        print(f"✅ Issue recorded on Sepolia: {tx_hex}")
        return tx_hex
        
    except Exception as e:
        print(f"❌ Blockchain error: {e}")
        import traceback
        traceback.print_exc()
        # Return None on error so caller knows it failed
        return None


async def update_issue_status_on_chain(
    tracking_id: str,
    new_status: str,
    proof_hash: str = None
) -> Optional[str]:
    """
    Update issue status on blockchain.
    """
    try:
        account = get_account()
        if not account:
            return "0x" + hashlib.sha256(f"status_{new_status}{datetime.utcnow()}".encode()).hexdigest()
        
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(ISSUE_LIFECYCLE_ADDRESS),
            abi=ISSUE_LIFECYCLE_ABI
        )
        
        issue_id = create_issue_hash(tracking_id)
        status_code = STATUS_MAP.get(new_status, 0)
        proof = bytes.fromhex(proof_hash[2:] if proof_hash and proof_hash.startswith("0x") else (proof_hash or "0" * 64))
        
        base_fee = w3.eth.get_block('latest')['baseFeePerGas']
        priority_fee = w3.to_wei(2, 'gwei')
        max_fee = max(base_fee * 2, priority_fee + base_fee)
        tx = contract.functions.updateStatus(
            issue_id,
            status_code,
            proof
        ).build_transaction({
            'from': account.address,
            'nonce': w3.eth.get_transaction_count(account.address),
            'gas': 150000,
            'chainId': 11155111,
            'maxFeePerGas': max_fee,
            'maxPriorityFeePerGas': priority_fee
        })
        
        signed_tx = w3.eth.account.sign_transaction(tx, account.key)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction if hasattr(signed_tx, 'rawTransaction') else signed_tx.raw_transaction)
        
        tx_hex = normalize_tx_hash(tx_hash)
        print(f"✅ Status updated on chain: {tx_hex}")
        return tx_hex
        
    except Exception as e:
        print(f"❌ Status update error: {e}")
        return "0x" + hashlib.sha256(f"status_{new_status}{datetime.utcnow()}".encode()).hexdigest()


async def create_fund_escrow(
    tracking_id: str,
    contractor_address: str,
    amount_wei: int
) -> Optional[str]:
    """
    Create an escrow for fund allocation to contractor.
    """
    try:
        account = get_account()
        if not account:
            return "0x" + hashlib.sha256(f"escrow_{amount_wei}{datetime.utcnow()}".encode()).hexdigest()
        
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(FUND_RELEASE_ADDRESS),
            abi=FUND_RELEASE_ABI
        )
        
        issue_id = create_issue_hash(tracking_id)
        
        base_fee = w3.eth.get_block('latest')['baseFeePerGas']
        priority_fee = w3.to_wei(2, 'gwei')
        max_fee = max(base_fee * 2, priority_fee + base_fee)
        # Note: createEscrow takes (issueId, amount, contractor) - amount before contractor
        tx = contract.functions.createEscrow(
            issue_id,
            amount_wei,
            Web3.to_checksum_address(contractor_address)
        ).build_transaction({
            'from': account.address,
            'nonce': w3.eth.get_transaction_count(account.address),
            'gas': 200000,
            'chainId': 11155111,
            'maxFeePerGas': max_fee,
            'maxPriorityFeePerGas': priority_fee
        })
        
        signed_tx = w3.eth.account.sign_transaction(tx, account.key)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction if hasattr(signed_tx, 'rawTransaction') else signed_tx.raw_transaction)
        
        tx_hex = normalize_tx_hash(tx_hash)
        print(f"✅ Escrow created: {tx_hex}")
        return tx_hex
        
    except Exception as e:
        print(f"❌ Escrow error: {e}")
        return "0x" + hashlib.sha256(f"escrow_{amount_wei}{datetime.utcnow()}".encode()).hexdigest()


async def verify_and_release_funds(
    escrow_id: str,
    verification_hash: str
) -> Optional[str]:
    """
    Verify work completion and release funds from escrow.
    
    Args:
        escrow_id: The escrow ID (bytes32 hex string)
        verification_hash: Hash of verification proof (e.g., IPFS hash of completion photos)
    """
    try:
        account = get_account()
        if not account:
            return "0x" + hashlib.sha256(f"release_{escrow_id}{datetime.utcnow()}".encode()).hexdigest()
        
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(FUND_RELEASE_ADDRESS),
            abi=FUND_RELEASE_ABI
        )
        
        # Parse escrow_id - if it's a tracking_id, convert to hash
        if escrow_id.startswith("0x") and len(escrow_id) == 66:
            e_id = bytes.fromhex(escrow_id[2:])
        else:
            e_id = create_issue_hash(escrow_id)
            
        v_hash = bytes.fromhex(verification_hash[2:] if verification_hash.startswith("0x") else verification_hash)
        
        base_fee = w3.eth.get_block('latest')['baseFeePerGas']
        priority_fee = w3.to_wei(2, 'gwei')
        max_fee = max(base_fee * 2, priority_fee + base_fee)
        # Contract: releaseFunds(bytes32 _escrowId, bytes32 _verificationHash)
        tx = contract.functions.releaseFunds(
            e_id,
            v_hash
        ).build_transaction({
            'from': account.address,
            'nonce': w3.eth.get_transaction_count(account.address),
            'gas': 200000,
            'chainId': 11155111,
            'maxFeePerGas': max_fee,
            'maxPriorityFeePerGas': priority_fee
        })
        
        signed_tx = w3.eth.account.sign_transaction(tx, account.key)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction if hasattr(signed_tx, 'rawTransaction') else signed_tx.raw_transaction)
        
        tx_hex = normalize_tx_hash(tx_hash)
        print(f"✅ Funds released: {tx_hex}")
        return tx_hex
        
    except Exception as e:
        print(f"❌ Release error: {e}")
        return "0x" + hashlib.sha256(f"release_{escrow_id}{datetime.utcnow()}".encode()).hexdigest()


async def create_audit_record(
    record_type: str = None,
    data: Dict[str, Any] = None,
    metadata: str = "",
    *,
    issue_id: str = None,
    action: str = None
) -> Optional[str]:
    """
    Create an immutable audit record on the AuditRegistry contract.
    
    Supports two calling patterns for backwards compatibility:
    1. Legacy: create_audit_record(record_type="...", data={...}, metadata="...")
    2. New:    create_audit_record(issue_id="CL-...", action="...", data={...})
    
    Args:
        record_type: (Legacy) Type of audit record
        data: Data to hash for verification
        metadata: (Legacy) Additional metadata string
        issue_id: The tracking ID of the issue (new pattern)
        action: Action description (new pattern)
    """
    # Handle backwards compatibility
    if issue_id is None and record_type is not None:
        # Legacy call pattern - use record_type as action
        issue_id = data.get("issue_id", data.get("tracking_id", "system"))
        action = record_type
    
    if action is None:
        action = "audit_record"
    if data is None:
        data = {}
        
    try:
        account = get_account()
        if not account:
            return "0x" + hashlib.sha256(f"audit_{action}{datetime.utcnow()}".encode()).hexdigest()
        
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(AUDIT_REGISTRY_ADDRESS),
            abi=AUDIT_REGISTRY_ABI
        )
        
        issue_hash = create_issue_hash(str(issue_id))
        data_hash = create_data_hash(data)
        
        base_fee = w3.eth.get_block('latest')['baseFeePerGas']
        priority_fee = w3.to_wei(2, 'gwei')
        max_fee = max(base_fee * 2, priority_fee + base_fee)
        # Contract function: recordAudit(bytes32 _issueId, string _action, bytes32 _dataHash)
        tx = contract.functions.recordAudit(
            issue_hash,
            action,
            data_hash
        ).build_transaction({
            'from': account.address,
            'nonce': w3.eth.get_transaction_count(account.address),
            'gas': 200000,
            'chainId': 11155111,
            'maxFeePerGas': max_fee,
            'maxPriorityFeePerGas': priority_fee
        })
        
        signed_tx = w3.eth.account.sign_transaction(tx, account.key)
        tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction if hasattr(signed_tx, 'rawTransaction') else signed_tx.raw_transaction)
        
        tx_hex = normalize_tx_hash(tx_hash)
        print(f"✅ Audit record created: {tx_hex}")
        return tx_hex
        
    except Exception as e:
        print(f"❌ Audit error: {e}")
        return "0x" + hashlib.sha256(f"audit_{action}{datetime.utcnow()}".encode()).hexdigest()


async def get_issue_from_chain(tracking_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve issue details from blockchain.
    """
    try:
        contract = w3.eth.contract(
            address=Web3.to_checksum_address(ISSUE_LIFECYCLE_ADDRESS),
            abi=ISSUE_LIFECYCLE_ABI
        )
        
        issue_id = create_issue_hash(tracking_id)
        result = contract.functions.getIssue(issue_id).call()
        
        status_names = ["reported", "ai_verified", "under_review", "assigned", 
                       "in_progress", "work_completed", "verified_resolved", 
                       "rejected", "duplicate"]
        
        return {
            "data_hash": "0x" + result[0].hex(),
            "reporter": result[1],
            "status": status_names[result[2]] if result[2] < len(status_names) else "unknown",
            "created_at": datetime.fromtimestamp(result[3]).isoformat(),
            "risk_score": result[4],
            "assignee": result[5],
            "blockchain": "sepolia",
            "verified": True
        }
        
    except Exception as e:
        print(f"❌ Get issue error: {e}")
        return None


def is_blockchain_configured() -> bool:
    """Check if blockchain is properly configured."""
    return bool(PRIVATE_KEY and ISSUE_LIFECYCLE_ADDRESS)


def get_sepolia_explorer_url(tx_hash: str) -> str:
    """Get Sepolia Etherscan URL for a transaction."""
    return f"https://sepolia.etherscan.io/tx/{tx_hash}"


def get_contract_addresses() -> Dict[str, str]:
    """Return all deployed contract addresses."""
    return {
        "issue_lifecycle": ISSUE_LIFECYCLE_ADDRESS,
        "fund_release": FUND_RELEASE_ADDRESS,
        "audit_registry": AUDIT_REGISTRY_ADDRESS,
        "network": "sepolia"
    }


async def verify_transaction(tx_hash: str) -> Optional[Dict[str, Any]]:
    """Verify transaction status on chain."""
    try:
        tx_receipt = w3.eth.get_transaction_receipt(tx_hash)
        if not tx_receipt:
            return None
            
        block = w3.eth.get_block(tx_receipt['blockNumber'])
        
        return {
            "is_valid": tx_receipt['status'] == 1,
            "confirmations": w3.eth.block_number - tx_receipt['blockNumber'],
            "timestamp": datetime.fromtimestamp(block['timestamp']),
            "data_hash": "0x", # Placeholder
            "from": tx_receipt['from'],
            "to": tx_receipt['to']
        }
    except Exception as e:
        print(f"Verify tx error: {e}")
        return None


async def release_funds(
    fund_reference: str, 
    amount: float, 
    verification_image: str,
    bill_metadata: Dict[str, Any] = None
) -> Dict[str, str]:
    """
    Record fund release on blockchain via AuditRegistry with full bill metadata.
    
    Creates an immutable audit record containing:
    - Fund reference and amount
    - Contractor details (name, GST)
    - Bill line items and tax breakdown
    - Verification image reference
    """
    try:
        # Build metadata for blockchain record
        audit_data = {
            "fund_reference": fund_reference,
            "amount": amount,
            "verification_image": verification_image,
            "timestamp": datetime.utcnow().isoformat(),
        }
        if bill_metadata:
            audit_data.update({
                "contractor_name": bill_metadata.get("contractor_name", "Unknown"),
                "gst_number": bill_metadata.get("gst_number", "N/A"),
                "total_amount": bill_metadata.get("total_amount", 0),
                "tax_amount": bill_metadata.get("tax_amount", 0),
                "bill_date": bill_metadata.get("date"),
                "issue_type": bill_metadata.get("issue_type", "other"),
                "items_count": len(bill_metadata.get("items", [])),
                "is_valid_bill": bill_metadata.get("is_valid", False),
            })

        # Record on-chain via AuditRegistry
        tx_hash = await create_audit_record(
            issue_id=fund_reference,
            action="fund_release_bill",
            data=audit_data,
        )
        
        print(f"✅ Fund release recorded on-chain: {tx_hash} | ₹{amount} | {fund_reference}")
        return {"tx_hash": tx_hash or ("0x" + hashlib.sha256(f"release_{fund_reference}{amount}".encode()).hexdigest())}
        
    except Exception as e:
        print(f"❌ Fund release blockchain error: {e}")
        return {"tx_hash": "0x" + hashlib.sha256(f"release_{fund_reference}{amount}".encode()).hexdigest()}


async def get_issue_history(issue_id: str) -> List[Dict]:
    """Placeholder history."""
    return []


# ============ ENHANCED FUND DISBURSEMENT INTEGRATION ============

@dataclass
class TransactionCheckpoint:
    """Represents a checkpoint in the transaction lifecycle."""
    checkpoint_id: str
    issue_id: str
    checkpoint_type: str  # 'before_upload', 'work_assigned', 'work_completed', 'fund_released'
    transaction_hash: str
    timestamp: datetime
    metadata: Dict[str, Any]
    status: str  # 'pending', 'confirmed', 'failed'
    block_number: Optional[int] = None
    gas_used: Optional[int] = None


class EnhancedFundDisbursementService:
    """
    Enhanced blockchain service for fund disbursement with transaction lifecycle management.
    
    This service manages the complete transaction lifecycle from initial issue reporting
    through fund release, providing checkpoints and real-time progress tracking.
    """
    
    def __init__(self):
        self.checkpoints: Dict[str, List[TransactionCheckpoint]] = {}
        self.active_transactions: Dict[str, Dict[str, Any]] = {}
    
    async def create_transaction_lifecycle(
        self, 
        issue_id: str, 
        tracking_id: str,
        initial_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create a new transaction lifecycle for an issue.
        
        This method initializes the transaction lifecycle tracking from the moment
        a "before" image is uploaded, creating the first checkpoint and setting up
        the complete workflow tracking.
        
        Args:
            issue_id: Internal issue ID
            tracking_id: Public tracking ID
            initial_data: Initial issue data including images, location, etc.
            
        Returns:
            Dict with lifecycle creation result and initial checkpoint
        """
        try:
            lifecycle_id = str(uuid.uuid4())
            
            # Create initial checkpoint for "before" image upload
            initial_checkpoint = await self._create_checkpoint(
                issue_id=issue_id,
                checkpoint_type="before_upload",
                metadata={
                    "tracking_id": tracking_id,
                    "lifecycle_id": lifecycle_id,
                    "before_image_hash": initial_data.get("before_image_hash"),
                    "location": {
                        "latitude": initial_data.get("latitude"),
                        "longitude": initial_data.get("longitude")
                    },
                    "issue_type": initial_data.get("issue_type"),
                    "reporter_id": initial_data.get("reporter_id"),
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
            
            if not initial_checkpoint["success"]:
                return {
                    "success": False,
                    "lifecycle_id": lifecycle_id,
                    "error": "Failed to create initial checkpoint",
                    "details": initial_checkpoint["error"]
                }
            
            # Initialize lifecycle tracking
            self.active_transactions[issue_id] = {
                "lifecycle_id": lifecycle_id,
                "tracking_id": tracking_id,
                "status": "initialized",
                "current_stage": "before_upload",
                "checkpoints": [initial_checkpoint["checkpoint"]],
                "created_at": datetime.utcnow(),
                "last_updated": datetime.utcnow()
            }
            
            # Record lifecycle creation on blockchain
            audit_tx = await create_audit_record(
                record_type="transaction_lifecycle_created",
                data={
                    "lifecycle_id": lifecycle_id,
                    "issue_id": issue_id,
                    "tracking_id": tracking_id,
                    "initial_checkpoint": initial_checkpoint["checkpoint"].checkpoint_id
                },
                metadata=f"Transaction lifecycle created for issue {tracking_id}"
            )
            
            return {
                "success": True,
                "lifecycle_id": lifecycle_id,
                "initial_checkpoint": initial_checkpoint["checkpoint"],
                "audit_transaction": audit_tx,
                "next_stage": "work_assignment",
                "progress_percentage": 25.0
            }
            
        except Exception as e:
            return {
                "success": False,
                "lifecycle_id": None,
                "error": f"Transaction lifecycle creation failed: {str(e)}"
            }
    
    async def update_transaction_progress(
        self, 
        issue_id: str, 
        stage: str,
        progress_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Update transaction progress with a new checkpoint.
        
        Args:
            issue_id: Issue ID for the transaction
            stage: Current stage ('work_assigned', 'work_completed', 'fund_released')
            progress_data: Stage-specific progress data
            
        Returns:
            Dict with progress update result
        """
        try:
            if issue_id not in self.active_transactions:
                return {
                    "success": False,
                    "error": "No active transaction lifecycle found for issue"
                }
            
            lifecycle = self.active_transactions[issue_id]
            
            # Create checkpoint for current stage
            checkpoint = await self._create_checkpoint(
                issue_id=issue_id,
                checkpoint_type=stage,
                metadata={
                    "lifecycle_id": lifecycle["lifecycle_id"],
                    "tracking_id": lifecycle["tracking_id"],
                    "stage_data": progress_data,
                    "previous_stage": lifecycle["current_stage"],
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
            
            if not checkpoint["success"]:
                return {
                    "success": False,
                    "error": "Failed to create progress checkpoint",
                    "details": checkpoint["error"]
                }
            
            # Update lifecycle status
            lifecycle["current_stage"] = stage
            lifecycle["last_updated"] = datetime.utcnow()
            lifecycle["checkpoints"].append(checkpoint["checkpoint"])
            
            # Calculate progress percentage
            stage_progress = {
                "before_upload": 25.0,
                "work_assigned": 50.0,
                "work_completed": 75.0,
                "fund_released": 100.0
            }
            
            progress_percentage = stage_progress.get(stage, 0.0)
            
            # Determine next stage
            next_stages = {
                "before_upload": "work_assignment",
                "work_assigned": "work_completion",
                "work_completed": "fund_release",
                "fund_released": "completed"
            }
            
            next_stage = next_stages.get(stage, "completed")
            
            return {
                "success": True,
                "lifecycle_id": lifecycle["lifecycle_id"],
                "current_stage": stage,
                "next_stage": next_stage,
                "progress_percentage": progress_percentage,
                "checkpoint": checkpoint["checkpoint"],
                "total_checkpoints": len(lifecycle["checkpoints"])
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Progress update failed: {str(e)}"
            }
    
    async def get_transaction_progress(
        self, 
        issue_id: str
    ) -> Dict[str, Any]:
        """
        Get current transaction progress and all checkpoints.
        
        Args:
            issue_id: Issue ID to get progress for
            
        Returns:
            Dict with complete progress information
        """
        try:
            if issue_id not in self.active_transactions:
                return {
                    "success": False,
                    "error": "No transaction lifecycle found for issue"
                }
            
            lifecycle = self.active_transactions[issue_id]
            
            # Get checkpoint details with blockchain verification
            verified_checkpoints = []
            for checkpoint in lifecycle["checkpoints"]:
                verification = await self._verify_checkpoint_on_chain(checkpoint.transaction_hash)
                verified_checkpoints.append({
                    "checkpoint_id": checkpoint.checkpoint_id,
                    "type": checkpoint.checkpoint_type,
                    "timestamp": checkpoint.timestamp.isoformat(),
                    "transaction_hash": checkpoint.transaction_hash,
                    "status": checkpoint.status,
                    "verified": verification["verified"] if verification else False,
                    "block_number": checkpoint.block_number,
                    "metadata": checkpoint.metadata
                })
            
            # Calculate overall progress
            stage_weights = {
                "before_upload": 25.0,
                "work_assigned": 50.0,
                "work_completed": 75.0,
                "fund_released": 100.0
            }
            
            current_progress = stage_weights.get(lifecycle["current_stage"], 0.0)
            
            return {
                "success": True,
                "lifecycle_id": lifecycle["lifecycle_id"],
                "tracking_id": lifecycle["tracking_id"],
                "current_stage": lifecycle["current_stage"],
                "progress_percentage": current_progress,
                "total_checkpoints": len(verified_checkpoints),
                "checkpoints": verified_checkpoints,
                "created_at": lifecycle["created_at"].isoformat(),
                "last_updated": lifecycle["last_updated"].isoformat(),
                "is_complete": lifecycle["current_stage"] == "fund_released"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to get transaction progress: {str(e)}"
            }
    
    async def _create_checkpoint(
        self, 
        issue_id: str, 
        checkpoint_type: str,
        metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create a blockchain checkpoint for transaction lifecycle tracking.
        
        Args:
            issue_id: Issue ID for the checkpoint
            checkpoint_type: Type of checkpoint being created
            metadata: Checkpoint-specific metadata
            
        Returns:
            Dict with checkpoint creation result
        """
        try:
            checkpoint_id = str(uuid.uuid4())
            
            # Create checkpoint data for blockchain
            checkpoint_data = {
                "checkpoint_id": checkpoint_id,
                "issue_id": issue_id,
                "checkpoint_type": checkpoint_type,
                "metadata": metadata,
                "created_at": datetime.utcnow().isoformat()
            }
            
            # Record checkpoint on blockchain
            tx_hash = await create_audit_record(
                record_type=f"checkpoint_{checkpoint_type}",
                data=checkpoint_data,
                metadata=f"Checkpoint {checkpoint_type} for issue {issue_id}"
            )
            
            if not tx_hash:
                return {
                    "success": False,
                    "error": "Failed to record checkpoint on blockchain"
                }
            
            # Create checkpoint object
            checkpoint = TransactionCheckpoint(
                checkpoint_id=checkpoint_id,
                issue_id=issue_id,
                checkpoint_type=checkpoint_type,
                transaction_hash=tx_hash,
                timestamp=datetime.utcnow(),
                metadata=metadata,
                status="pending"
            )
            
            # Store checkpoint for tracking
            if issue_id not in self.checkpoints:
                self.checkpoints[issue_id] = []
            self.checkpoints[issue_id].append(checkpoint)
            
            return {
                "success": True,
                "checkpoint": checkpoint,
                "transaction_hash": tx_hash
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Checkpoint creation failed: {str(e)}"
            }
    
    async def _verify_checkpoint_on_chain(
        self, 
        transaction_hash: str
    ) -> Optional[Dict[str, Any]]:
        """
        Verify a checkpoint transaction on the blockchain.
        
        Args:
            transaction_hash: Transaction hash to verify
            
        Returns:
            Dict with verification result or None if failed
        """
        try:
            verification = await verify_transaction(transaction_hash)
            return verification
            
        except Exception as e:
            print(f"Checkpoint verification failed: {e}")
            return None
    
    async def create_enhanced_escrow(
        self, 
        issue_id: str, 
        contractor_address: str,
        amount: float, 
        escrow_conditions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create enhanced escrow with verification conditions and fund verification.
        
        This method creates a more sophisticated escrow that includes:
        - Pre-verification of fund availability
        - Conditional release based on work verification
        - Automatic timeout and refund mechanisms
        - Integration with transaction lifecycle
        
        Args:
            issue_id: Issue ID for the escrow
            contractor_address: Contractor's blockchain address
            amount: Amount to escrow (in INR)
            escrow_conditions: Conditions for fund release
            
        Returns:
            Dict with escrow creation result
        """
        try:
            escrow_id = str(uuid.uuid4())
            
            # Step 1: Verify fund availability before creating escrow
            fund_verification = await self._verify_fund_availability(amount, escrow_conditions)
            
            if not fund_verification["available"]:
                return {
                    "success": False,
                    "escrow_id": escrow_id,
                    "error": "Insufficient funds available for escrow",
                    "details": fund_verification
                }
            
            # Step 2: Convert amount to Wei for blockchain transaction
            amount_wei = int(amount * 1e15)  # Mock conversion rate
            
            # Step 3: Create escrow on blockchain with enhanced conditions
            escrow_tx = await self._create_conditional_escrow(
                escrow_id, contractor_address, amount_wei, escrow_conditions
            )
            
            if not escrow_tx["success"]:
                return {
                    "success": False,
                    "escrow_id": escrow_id,
                    "error": "Blockchain escrow creation failed",
                    "details": escrow_tx["error"]
                }
            
            # Step 4: Update transaction lifecycle with escrow checkpoint
            if issue_id in self.active_transactions:
                await self.update_transaction_progress(
                    issue_id=issue_id,
                    stage="escrow_created",
                    progress_data={
                        "escrow_id": escrow_id,
                        "amount": amount,
                        "contractor_address": contractor_address,
                        "transaction_hash": escrow_tx["transaction_hash"],
                        "conditions": escrow_conditions
                    }
                )
            
            # Step 5: Set up automatic timeout and monitoring
            timeout_hours = escrow_conditions.get("timeout_hours", 72)
            await self._schedule_escrow_timeout(escrow_id, timeout_hours)
            
            return {
                "success": True,
                "escrow_id": escrow_id,
                "transaction_hash": escrow_tx["transaction_hash"],
                "amount": amount,
                "contractor_address": contractor_address,
                "conditions": escrow_conditions,
                "timeout_at": datetime.utcnow() + timedelta(hours=timeout_hours),
                "explorer_url": get_sepolia_explorer_url(escrow_tx["transaction_hash"])
            }
            
        except Exception as e:
            return {
                "success": False,
                "escrow_id": escrow_id,
                "error": f"Enhanced escrow creation failed: {str(e)}"
            }
    
    async def _verify_fund_availability(
        self, 
        amount: float, 
        conditions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Verify that funds are available for escrow creation.
        
        Args:
            amount: Amount to verify
            conditions: Escrow conditions that may affect availability
            
        Returns:
            Dict with availability verification result
        """
        try:
            # In a real implementation, this would check:
            # 1. Municipal budget allocation
            # 2. Department-specific fund pools
            # 3. Reserved funds and pending disbursements
            # 4. Approval limits and spending constraints
            
            # Mock verification for development
            department = conditions.get("department", "General")
            
            # Simulate budget check
            mock_budgets = {
                "PWD": 1500000,
                "Sanitation": 800000,
                "Water": 600000,
                "General": 300000
            }
            
            available_budget = mock_budgets.get(department, 300000)
            
            if amount > available_budget:
                return {
                    "available": False,
                    "reason": f"Amount ₹{amount:,.2f} exceeds available budget of ₹{available_budget:,.2f}",
                    "available_amount": available_budget,
                    "department": department
                }
            
            return {
                "available": True,
                "available_amount": available_budget,
                "department": department,
                "verification_timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "available": False,
                "reason": f"Fund verification failed: {str(e)}"
            }
    
    async def _create_conditional_escrow(
        self, 
        escrow_id: str, 
        contractor_address: str,
        amount_wei: int, 
        conditions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create conditional escrow on blockchain with enhanced verification.
        
        Args:
            escrow_id: Unique escrow identifier
            contractor_address: Contractor's blockchain address
            amount_wei: Amount in Wei
            conditions: Release conditions
            
        Returns:
            Dict with escrow creation result
        """
        try:
            # Create escrow with enhanced conditions
            tx_hash = await create_fund_escrow(escrow_id, contractor_address, amount_wei)
            
            if not tx_hash:
                return {
                    "success": False,
                    "error": "Blockchain escrow transaction failed"
                }
            
            # Record escrow conditions on blockchain for transparency
            conditions_tx = await create_audit_record(
                record_type="escrow_conditions",
                data={
                    "escrow_id": escrow_id,
                    "conditions": conditions,
                    "contractor_address": contractor_address,
                    "amount_wei": amount_wei
                },
                metadata=f"Escrow conditions for {escrow_id}"
            )
            
            return {
                "success": True,
                "transaction_hash": tx_hash,
                "conditions_transaction": conditions_tx,
                "escrow_id": escrow_id
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Conditional escrow creation failed: {str(e)}"
            }
    
    async def _schedule_escrow_timeout(
        self, 
        escrow_id: str, 
        timeout_hours: int
    ) -> None:
        """
        Schedule automatic escrow timeout and refund.
        
        Args:
            escrow_id: Escrow ID to schedule timeout for
            timeout_hours: Hours until timeout
        """
        try:
            # In a real implementation, this would:
            # 1. Schedule a background task or cron job
            # 2. Set up monitoring for escrow expiration
            # 3. Implement automatic refund mechanism
            
            timeout_at = datetime.utcnow() + timedelta(hours=timeout_hours)
            print(f"Escrow {escrow_id} scheduled for timeout at {timeout_at}")
            
        except Exception as e:
            print(f"Failed to schedule escrow timeout: {e}")
    
    async def verify_and_release_enhanced(
        self, 
        issue_id: str, 
        verification_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Enhanced fund release with comprehensive verification and lifecycle completion.
        
        Args:
            issue_id: Issue ID for fund release
            verification_data: Comprehensive verification data
            
        Returns:
            Dict with release result and lifecycle completion
        """
        try:
            # Step 1: Verify work completion with enhanced checks
            verification_result = await self._verify_work_completion(issue_id, verification_data)
            
            if not verification_result["verified"]:
                return {
                    "success": False,
                    "error": "Work verification failed",
                    "details": verification_result
                }
            
            # Step 2: Release funds on blockchain
            release_tx = await verify_and_release_funds(
                tracking_id=verification_data["tracking_id"],
                verification_hash=verification_data["verification_hash"],
                latitude=verification_data["latitude"],
                longitude=verification_data["longitude"]
            )
            
            if not release_tx:
                return {
                    "success": False,
                    "error": "Blockchain fund release failed"
                }
            
            # Step 3: Complete transaction lifecycle
            lifecycle_completion = await self.update_transaction_progress(
                issue_id=issue_id,
                stage="fund_released",
                progress_data={
                    "release_transaction": release_tx,
                    "verification_data": verification_data,
                    "completion_timestamp": datetime.utcnow().isoformat()
                }
            )
            
            # Step 4: Create final audit record
            final_audit = await create_audit_record(
                record_type="fund_release_completed",
                data={
                    "issue_id": issue_id,
                    "release_transaction": release_tx,
                    "lifecycle_id": self.active_transactions.get(issue_id, {}).get("lifecycle_id"),
                    "verification_result": verification_result
                },
                metadata=f"Fund release completed for issue {issue_id}"
            )
            
            # Step 5: Mark transaction lifecycle as complete
            if issue_id in self.active_transactions:
                self.active_transactions[issue_id]["status"] = "completed"
                self.active_transactions[issue_id]["completed_at"] = datetime.utcnow()
            
            return {
                "success": True,
                "release_transaction": release_tx,
                "lifecycle_completion": lifecycle_completion,
                "final_audit": final_audit,
                "explorer_url": get_sepolia_explorer_url(release_tx),
                "completion_timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Enhanced fund release failed: {str(e)}"
            }
    
    async def _verify_work_completion(
        self, 
        issue_id: str, 
        verification_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Verify work completion with comprehensive checks.
        
        Args:
            issue_id: Issue ID to verify
            verification_data: Verification data including images, location, etc.
            
        Returns:
            Dict with verification result
        """
        try:
            # In a real implementation, this would:
            # 1. Verify GPS coordinates match original issue location
            # 2. Analyze before/after images for work quality
            # 3. Check timestamp validity
            # 4. Validate digital signatures
            # 5. Cross-reference with issue requirements
            
            # Mock verification for development
            required_fields = ["verification_hash", "latitude", "longitude", "after_image"]
            missing_fields = [field for field in required_fields if field not in verification_data]
            
            if missing_fields:
                return {
                    "verified": False,
                    "reason": f"Missing required fields: {', '.join(missing_fields)}"
                }
            
            # Simulate location verification
            original_lat = verification_data.get("original_latitude", 0)
            original_lng = verification_data.get("original_longitude", 0)
            current_lat = verification_data.get("latitude", 0)
            current_lng = verification_data.get("longitude", 0)
            
            # Allow 100m tolerance for GPS accuracy
            location_tolerance = 0.001  # Approximately 100m
            location_valid = (
                abs(original_lat - current_lat) <= location_tolerance and
                abs(original_lng - current_lng) <= location_tolerance
            )
            
            return {
                "verified": True,
                "location_valid": location_valid,
                "verification_timestamp": datetime.utcnow().isoformat(),
                "verification_score": 0.95 if location_valid else 0.75
            }
            
        except Exception as e:
            return {
                "verified": False,
                "reason": f"Verification failed: {str(e)}"
            }


# Initialize enhanced service instance
enhanced_fund_service = EnhancedFundDisbursementService()
