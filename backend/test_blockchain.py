
import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv
from web3 import Web3
from app.services.blockchain_service import record_issue_on_chain, w3, get_account

async def test_sepolia_connection():
    print("🌐 Testing Sepolia Blockchain Connection...")
    
    # 1. Check Web3 connection
    if w3.is_connected():
        print(f"✅ Connected to Sepolia via RPC")
        print(f"📍 Current Block: {w3.eth.block_number}")
    else:
        print("❌ Failed to connect to Sepolia RPC. Please check SEPOLIA_RPC_URL in .env")
        return

    # 2. Check Account
    account = get_account()
    if account:
        print(f"✅ Account Loaded: {account.address}")
        balance_wei = w3.eth.get_balance(account.address)
        balance_eth = w3.from_wei(balance_wei, 'ether')
        print(f"💰 Balance: {balance_eth} ETH")
        
        if balance_eth == 0:
            print("⚠️ Warning: Account has 0 ETH. Transactions will fail.")
    else:
        print("❌ No Private Key found. Transaction recording will be SIMULATED.")

    # 3. Simulate/Perform Transaction
    print("\n📝 Attempting to record a test issue...")
    tracking_id = "TEST-SEPOLIA-001"
    ipfs_hash = "QmTestHash123456789"
    reporter = "0x0000000000000000000000000000000000000000"
    risk_score = 45
    issue_data = {"type": "pothole", "severity": "medium"}

    tx_hash = await record_issue_on_chain(
        tracking_id, 
        ipfs_hash, 
        reporter, 
        risk_score, 
        issue_data
    )

    if tx_hash:
        if tx_hash.startswith("0x") and len(tx_hash) == 66:
            # Check if it was simulated (using the logic in record_issue_on_chain)
            if not account:
                print(f"🧪 SIMULATED Hash (Local): {tx_hash}")
                print("ℹ️ To get a REAL hash, please provide a PRIVATE_KEY and SEPOLIA_RPC_URL in backend/.env")
            else:
                print(f"🚀 REAL Transaction Sent!")
                print(f"🔗 Transaction Hash: {tx_hash}")
                print(f"🌍 View on Etherscan: https://sepolia.etherscan.io/tx/{tx_hash}")
        else:
            print(f"⚠️ Unexpected hash format: {tx_hash}")
    else:
        print("❌ Transaction failed.")

if __name__ == "__main__":
    # Ensure current directory is in path
    import sys
    sys.path.append(os.getcwd())
    asyncio.run(test_sepolia_connection())
