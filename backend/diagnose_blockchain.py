"""Quick blockchain diagnostic script."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent / ".env")

from web3 import Web3
from eth_account import Account

RPC = os.getenv("SEPOLIA_RPC_URL", "REMOVED_CREDENTIAL")
PK = os.getenv("PRIVATE_KEY", "")

print(f"RPC URL: {RPC[:60]}...")
print(f"Private Key set: {bool(PK)} (len={len(PK)})")

w3 = Web3(Web3.HTTPProvider(RPC))
print(f"Connected: {w3.is_connected()}")
print(f"Chain ID: {w3.eth.chain_id}")
print(f"Latest block: {w3.eth.block_number}")

if PK:
    key = PK if PK.startswith("0x") else f"0x{PK}"
    acct = Account.from_key(key)
    balance = w3.eth.get_balance(acct.address)
    eth_balance = w3.from_wei(balance, "ether")
    print(f"Wallet: {acct.address}")
    print(f"Balance: {eth_balance} ETH")
    print(f"Nonce: {w3.eth.get_transaction_count(acct.address)}")
else:
    print("NO PRIVATE KEY SET!")

# Check contracts exist
for name, addr in [
    ("IssueLifecycle", "0x6A6F039A9c332059533bcaD0cA08c1d7018f7b28"),
    ("FundRelease", "0x98C83396ac9D8Af9F3551a2Ac229C3d2530C0d9A"),
    ("AuditRegistry", "0x4E3a67A24fE791a002b73CD7DF0af346cA52c082"),
]:
    code = w3.eth.get_code(Web3.to_checksum_address(addr))
    print(f"{name} ({addr}): code_size={len(code)} bytes")

# Check the specific tx hash from the test
tx_hash = "0xfdfbe9b6817231adf50810ac8076d413a83f65c5b79006df12ea62d95450a792"
print(f"\nLooking up tx: {tx_hash}")
try:
    receipt = w3.eth.get_transaction_receipt(tx_hash)
    print(f"TX receipt: status={receipt.status}, block={receipt.blockNumber}, gas_used={receipt.gasUsed}")
except Exception as e:
    print(f"TX receipt lookup: {e}")

try:
    tx = w3.eth.get_transaction(tx_hash)
    print(f"TX found: from={tx['from']}, to={tx['to']}, block={tx.get('blockNumber')}")
except Exception as e:
    print(f"TX get: {e}")
