"""
deploy_ganache.py
=================
Deploys TransactionManager.sol to a local Ganache instance (GUI on :7545 or CLI on :8545).
Saves deployed contract configuration to data/ganache_deployment.json.
"""

import os
import sys
import json
from web3 import Web3

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from deploy_contract import load_contract_artifact


def deploy_to_ganache(rpc_url: str = "http://127.0.0.1:7545"):
    print("==========================================================")
    print("Connecting to Ganache Ethereum Node...")
    print("==========================================================\n")
    
    # Try the specified RPC URL first, fallback to 8545 if 7545 fails
    w3 = Web3(Web3.HTTPProvider(rpc_url))
    
    if not w3.is_connected():
        fallback_url = "http://127.0.0.1:8545"
        print(f"[INFO] Could not connect to {rpc_url}. Trying {fallback_url}...")
        w3 = Web3(Web3.HTTPProvider(fallback_url))
        if w3.is_connected():
            rpc_url = fallback_url
        else:
            print(f"\n[ERROR] Could not connect to Ganache on {rpc_url} or {fallback_url}!")
            print("Please ensure Ganache GUI or Ganache CLI is running.")
            return None, None, None

    chain_id = w3.eth.chain_id
    accounts = w3.eth.accounts
    
    if not accounts:
        print("[ERROR] No accounts found in Ganache provider!")
        return None, None, None
        
    oracle_admin = accounts[0]
    print(f"Connected to Ganache at: {rpc_url}")
    print(f"Chain ID: {chain_id}")
    print(f"Deployer / Oracle Admin: {oracle_admin}")
    print(f"Deployer Balance: {w3.from_wei(w3.eth.get_balance(oracle_admin), 'ether')} ETH\n")
    
    # Load ABI and Bytecode
    abi, bytecode = load_contract_artifact()
    
    # Deploy contract
    print("Deploying TransactionManager.sol to Ganache...")
    TransactionManager = w3.eth.contract(abi=abi, bytecode=bytecode)
    
    tx_hash = TransactionManager.constructor().transact({
        'from': oracle_admin,
        'gas': 3000000
    })
    
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    contract_address = receipt.contractAddress
    
    print(f"\n[SUCCESS] Contract deployed to Ganache at address: {contract_address}")
    print(f"Transaction Hash: {tx_hash.hex() if hasattr(tx_hash, 'hex') else tx_hash}")
    print(f"Block Number: {receipt.blockNumber}")
    
    # Save deployment info
    os.makedirs("data", exist_ok=True)
    deployment_info = {
        "rpc_url": rpc_url,
        "chain_id": chain_id,
        "contract_address": contract_address,
        "oracle_admin": oracle_admin,
        "abi": abi,
        "sample_accounts": accounts[:6]
    }
    
    with open("data/ganache_deployment.json", "w", encoding="utf-8") as f:
        json.dump(deployment_info, f, indent=4)
        
    print("Saved deployment info to data/ganache_deployment.json\n")
    return contract_address, abi, deployment_info


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:7545"
    deploy_to_ganache(url)
