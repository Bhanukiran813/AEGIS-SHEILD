"""
oracle.py
=========
AI-Driven Security Oracle Bridge.
Provides Real-Time Pre-Transaction Interception and Automated On-Chain Defense.
Monitors behavioral transaction sequences, runs PyTorch LSTM inference,
and blocks malicious transactions BEFORE funds are moved on-chain.
"""

import os
import sys
import json
import torch
import numpy as np
from web3 import Web3
from lstm_model import TransactionLSTM, preprocess_sequence

# Ensure safe UTF-8 output on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


class TransactionOracle:
    """
    Automated Security Oracle bridging off-chain Deep Learning inference with on-chain Smart Contracts.
    Supports Pre-Execution Interception to prevent malicious transactions from succeeding.
    """
    def __init__(self, w3: Web3, contract_address: str, contract_abi: list, model_path: str = "data/lstm_model.pth", scaling_path: str = "data/scaling_params.json"):
        self.w3 = w3
        self.contract = w3.eth.contract(address=contract_address, abi=contract_abi)
        
        # Load scaling parameters
        if os.path.exists(scaling_path):
            with open(scaling_path, "r", encoding="utf-8") as f:
                params = json.load(f)
                self.mean = np.array(params["mean"], dtype=np.float32)
                self.std = np.array(params["std"], dtype=np.float32)
            print("[ORACLE] Successfully loaded feature scaling parameters.")
        else:
            self.mean = np.zeros(5, dtype=np.float32)
            self.std = np.ones(5, dtype=np.float32)
            print("[ORACLE WARNING] Scaling parameters not found. Using default mean/std.")

        # Load LSTM model
        self.model = TransactionLSTM(input_dim=5, hidden_dim=32, num_layers=2, output_dim=1)
        if os.path.exists(model_path):
            self.model.load_state_dict(torch.load(model_path, map_location=torch.device('cpu')))
            self.model.eval()
            print("[ORACLE] Successfully loaded PyTorch LSTM model weights.")
        else:
            print("[ORACLE WARNING] LSTM model weights not found. Predictions will be untrained.")
        
        # In-memory transaction history tracker
        self.address_histories = {}

    def log_transaction(self, sender: str, recipient: str, amount_eth: float, gas_price_gwei: float, is_contract: bool, timestamp: float):
        """
        Logs a confirmed transaction into the historical sequence tracker.
        """
        if sender not in self.address_histories:
            self.address_histories[sender] = []
            
        history = self.address_histories[sender]
        time_diff = 0.0 if len(history) == 0 else (timestamp - history[-1]['timestamp']) / 60.0
            
        history.append({
            'time_diff': float(time_diff),
            'amount': float(amount_eth),
            'is_incoming': 0.0,
            'gas_price': float(gas_price_gwei),
            'is_contract': 1.0 if is_contract else 0.0,
            'timestamp': float(timestamp)
        })
        
        if recipient not in self.address_histories:
            self.address_histories[recipient] = []
            
        rec_history = self.address_histories[recipient]
        rec_time_diff = 0.0 if len(rec_history) == 0 else (timestamp - rec_history[-1]['timestamp']) / 60.0
            
        rec_history.append({
            'time_diff': float(rec_time_diff),
            'amount': float(amount_eth),
            'is_incoming': 1.0,
            'gas_price': float(gas_price_gwei),
            'is_contract': 1.0 if is_contract else 0.0,
            'timestamp': float(timestamp)
        })

    def clear_history(self, address: str):
        """Clear recorded transaction history for an address (used on unblock/reset)."""
        if address in self.address_histories:
            self.address_histories[address] = []

    def predict_risk(self, sender: str, candidate_tx: dict = None) -> tuple:
        """
        Evaluates the sequence of the sender plus any pending candidate transaction.
        Returns (is_malicious: bool, risk_score: float).
        """
        history = list(self.address_histories.get(sender, []))
        
        if candidate_tx:
            # Append candidate transaction to evaluate pending impact
            time_diff = 0.0 if len(history) == 0 else (candidate_tx['timestamp'] - history[-1]['timestamp']) / 60.0
            history.append({
                'time_diff': float(time_diff),
                'amount': float(candidate_tx['amount']),
                'is_incoming': 0.0,
                'gas_price': float(candidate_tx['gas_price']),
                'is_contract': 1.0 if candidate_tx['is_contract'] else 0.0,
                'timestamp': float(candidate_tx['timestamp'])
            })
            
        if len(history) == 0:
            return False, 0.0
            
        X_seq = preprocess_sequence(history, seq_len=10)
        X_seq_scaled = (X_seq - self.mean) / self.std
        X_tensor = torch.tensor(X_seq_scaled, dtype=torch.float32).unsqueeze(0)
        
        self.model.eval()
        with torch.no_grad():
            output = self.model(X_tensor).squeeze()
            prediction = float(output.item()) if output.dim() == 0 else float(output[0].item())
            
        is_malicious = bool(prediction >= 0.5)
        return is_malicious, prediction

    def intercept_and_process_transaction(self, sender: str, recipient: str, amount_eth: float, gas_price_gwei: float, is_contract: bool, timestamp: float, oracle_operator: str) -> dict:
        """
        REAL-TIME PRE-TRANSACTION INTERCEPTOR:
        1. Checks if sender is already restricted on-chain. If so, aborts immediately.
        2. Evaluates LSTM risk on candidate transaction.
        3. If MALICIOUS (Risk >= 0.5):
           - Restricts the attacker on-chain.
           - ABORTS the transaction so zero funds leave the wallet.
        4. If BENIGN (Risk < 0.5):
           - Executes transaction on-chain.
           - Logs transaction to sequence history.
        """
        # 1. On-Chain Status Check
        on_chain_status = self.contract.functions.getAccountStatus(sender).call()
        if on_chain_status == 2:
            reason = self.contract.functions.getRestrictionReason(sender).call()
            return {
                "success": False,
                "blocked": True,
                "risk_score": 1.0,
                "decision": "BLOCKED_ON_CHAIN",
                "message": f"Transaction rejected: Sender {sender} is already RESTRICTED on-chain! ({reason})",
                "tx_hash": None
            }
            
        # 2. AI Pre-Inspection
        candidate_tx = {
            'amount': amount_eth,
            'gas_price': gas_price_gwei,
            'is_contract': is_contract,
            'timestamp': timestamp
        }
        is_malicious, risk_score = self.predict_risk(sender, candidate_tx)
        
        # 3. Handle Malicious Attack
        if is_malicious:
            reason_str = f"AI Interceptor detected attack (Risk Score: {risk_score * 100:.2f}%)"
            print(f"[ORACLE INTERCEPTOR] Attack detected from {sender}! Risk: {risk_score:.4f}. Restricting on-chain...")
            
            try:
                tx_restrict = self.contract.functions.restrictAddress(
                    sender, 
                    reason_str
                ).transact({'from': oracle_operator})
                self.w3.eth.wait_for_transaction_receipt(tx_restrict)
                print(f"[ORACLE] Attacker {sender} is now RESTRICTED on-chain. Transaction ABORTED!")
            except Exception as e:
                print(f"[ORACLE ERROR] Failed to restrict address: {e}")
                
            # Log malicious attempt to history
            self.log_transaction(sender, recipient, amount_eth, gas_price_gwei, is_contract, timestamp)
            
            return {
                "success": False,
                "blocked": True,
                "risk_score": risk_score,
                "decision": "INTERCEPTED_AND_BLOCKED",
                "message": f"ATTACK INTERCEPTED! Transaction aborted before execution. Attacker restricted on-chain. Risk Score: {risk_score * 100:.2f}%",
                "tx_hash": None
            }
            
        # 4. Handle Benign Transaction -> Execute on-chain
        try:
            tx_hash = self.contract.functions.executeTransaction(recipient).transact({
                'from': sender,
                'value': self.w3.to_wei(amount_eth, 'ether'),
                'gas': 100000
            })
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
            
            if receipt.status == 1:
                self.log_transaction(sender, recipient, amount_eth, gas_price_gwei, is_contract, timestamp)
                return {
                    "success": True,
                    "blocked": False,
                    "risk_score": risk_score,
                    "decision": "APPROVED",
                    "message": f"Transaction Approved & Mined on Block #{receipt.blockNumber} (Risk: {risk_score * 100:.2f}%)",
                    "tx_hash": tx_hash.hex() if hasattr(tx_hash, 'hex') else str(tx_hash)
                }
            else:
                return {
                    "success": False,
                    "blocked": True,
                    "risk_score": risk_score,
                    "decision": "REVERTED_ON_CHAIN",
                    "message": "Transaction reverted on-chain during execution.",
                    "tx_hash": None
                }
        except Exception as e:
            return {
                "success": False,
                "blocked": True,
                "risk_score": risk_score,
                "decision": "EXECUTION_ERROR",
                "message": f"Execution failed: {e}",
                "tx_hash": None
            }

    def analyze_address(self, address: str, oracle_operator_address: str):
        """Legacy sequence evaluation method."""
        is_malicious, prediction = self.predict_risk(address)
        if is_malicious:
            status = self.contract.functions.getAccountStatus(address).call()
            if status != 2:
                reason_str = f"LSTM flagged malicious behavior (Risk Score: {prediction:.4f})"
                try:
                    tx_hash = self.contract.functions.restrictAddress(
                        address, 
                        reason_str
                    ).transact({'from': oracle_operator_address})
                    self.w3.eth.wait_for_transaction_receipt(tx_hash)
                except Exception as e:
                    print(f"[ORACLE ERROR] {e}")
        return is_malicious, prediction
