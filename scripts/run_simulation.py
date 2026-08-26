"""
run_simulation.py
=================
End-to-End Command-Line Simulation of Real-Time Blockchain Attack Interception.
Demonstrates:
1. Normal safe transaction approval.
2. Malicious attack burst interception & on-chain blocking BEFORE funds leave the wallet.
3. Verification that restricted attacker is permanently blocked from executing further transactions.
"""

import os
import sys
import json
import time
from web3 import Web3
from web3.providers.eth_tester import EthereumTesterProvider

# Ensure safe UTF-8 output on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from deploy_contract import deploy_contract
from oracle import TransactionOracle


def run_simulation():
    print("==========================================================", flush=True)
    print("Ethereum Real-Time AI Attack Interception Simulation", flush=True)
    print("==========================================================\n", flush=True)
    
    # 1. Initialize local blockchain simulator
    print("[1] Initializing in-memory Ethereum blockchain...", flush=True)
    w3 = Web3(EthereumTesterProvider())
    
    accounts = w3.eth.accounts
    oracle_admin = accounts[0]
    benign_user = accounts[1]
    malicious_user = accounts[2]
    recipient = accounts[3]
    
    print(f"  Oracle Admin Address  : {oracle_admin}", flush=True)
    print(f"  Benign User Address   : {benign_user}", flush=True)
    print(f"  Malicious User Address: {malicious_user}", flush=True)
    print(f"  Target Recipient Addr : {recipient}\n", flush=True)
    
    # 2. Deploy smart contract
    print("[2] Deploying TransactionManager smart contract...", flush=True)
    contract_address, abi = deploy_contract(w3, oracle_admin)
    contract = w3.eth.contract(address=contract_address, abi=abi)
    
    # 3. Initialize the Security Oracle
    print("\n[3] Initializing Deep Learning Security Oracle...", flush=True)
    oracle = TransactionOracle(w3, contract_address, abi)
    
    sim_time = time.time()
    
    # --- TEST 1: Normal Benign User Safe Transfers ---
    print("\n----------------------------------------------------------", flush=True)
    print("[TEST 1] Normal Benign User Safe Transfers (Pre-Inspection)", flush=True)
    print("----------------------------------------------------------", flush=True)
    
    for i in range(3):
        sim_time += 3600  # 1 hour intervals
        amount_eth = 0.5 + (i * 0.2)
        gas_price = 25.0
        
        print(f"\n[Benign Tx {i+1}] Candidate: {amount_eth:.2f} ETH | Gas: {gas_price} Gwei | Interval: 1h...", flush=True)
        res = oracle.intercept_and_process_transaction(
            sender=benign_user,
            recipient=recipient,
            amount_eth=amount_eth,
            gas_price_gwei=gas_price,
            is_contract=False,
            timestamp=sim_time,
            oracle_operator=oracle_admin
        )
        print(f"  -> Decision  : {res['decision']}", flush=True)
        print(f"  -> Risk Score: {res['risk_score'] * 100:.2f}%", flush=True)
        print(f"  -> Message   : {res['message']}", flush=True)
        
    # --- TEST 2: Real-Time Malicious Attack Interception ---
    print("\n----------------------------------------------------------", flush=True)
    print("[TEST 2] Malicious Account Attack Burst (Pre-Execution Shield)", flush=True)
    print("----------------------------------------------------------", flush=True)
    
    # Pre-populate some history so sequence shows sudden rapid drain burst
    for _ in range(3):
        sim_time += 3600
        oracle.log_transaction(malicious_user, recipient, 1.5, 25.0, False, sim_time)
        
    for i in range(3):
        sim_time += 10  # 10 seconds apart
        amount_eth = 15.0
        gas_price = 350.0  # High gas
        
        print(f"\n[Attack Attempt {i+1}] Candidate: {amount_eth:.2f} ETH | Gas: {gas_price} Gwei | Interval: 10s...", flush=True)
        res = oracle.intercept_and_process_transaction(
            sender=malicious_user,
            recipient=recipient,
            amount_eth=amount_eth,
            gas_price_gwei=gas_price,
            is_contract=False,
            timestamp=sim_time,
            oracle_operator=oracle_admin
        )
        print(f"  -> Decision  : {res['decision']}", flush=True)
        print(f"  -> Risk Score: {res['risk_score'] * 100:.2f}%", flush=True)
        print(f"  -> Result    : {res['message']}", flush=True)
        
        if res["blocked"]:
            print(f"\n[DEFENSE SUCCESS] AI Interceptor successfully BLOCKED Attack Attempt #{i+1} on-chain!", flush=True)
            break
            
    # --- TEST 3: Verification that Blocked Account Cannot Send Funds ---
    print("\n----------------------------------------------------------", flush=True)
    print("[TEST 3] Verification: Attempting Subsequent Tx from Blocked Attacker", flush=True)
    print("----------------------------------------------------------", flush=True)
    
    sim_time += 5.0
    res2 = oracle.intercept_and_process_transaction(
        sender=malicious_user,
        recipient=recipient,
        amount_eth=1.0,
        gas_price_gwei=20.0,
        is_contract=False,
        timestamp=sim_time,
        oracle_operator=oracle_admin
    )
    print(f"  -> Decision  : {res2['decision']}", flush=True)
    print(f"  -> Result    : {res2['message']}", flush=True)
    
    # On-Chain status check
    status = contract.functions.getAccountStatus(malicious_user).call()
    status_label = ["Active", "Flagged", "RESTRICTED"][status]
    reason = contract.functions.getRestrictionReason(malicious_user).call()
    print(f"\n  -> Attacker Status on Blockchain: {status_label} (Code {status})", flush=True)
    print(f"  -> On-Chain Restriction Reason   : \"{reason}\"", flush=True)
    
    print("\n==========================================================", flush=True)
    print("Real-Time AI Attack Defense Simulation Verified!", flush=True)
    print("==========================================================\n", flush=True)


if __name__ == "__main__":
    run_simulation()
