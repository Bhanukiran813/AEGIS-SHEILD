"""
app.py
======
Intelligent LSTM Smart Contract Framework for Detecting Malicious Transactions.
Real-Time Attack Scenarios, Pre-Execution AI Interceptor & Streamlit Dashboard.
Matching ICCVBIC 2026 Paper Architecture.
"""

import os
import sys
import json
import time
import pandas as pd
import numpy as np
import torch
import matplotlib.pyplot as plt
import streamlit as st
from web3 import Web3
from web3.providers.eth_tester import EthereumTesterProvider

# Add scripts directory to path
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))

from lstm_model import TransactionLSTM, TransactionBiLSTM, TransactionGRU, TransactionCNN, preprocess_sequence
from train_lstm import generate_synthetic_data, calculate_scaling_parameters, scale_data, train_single_model
from deploy_contract import deploy_contract
from oracle import TransactionOracle

# Page Configuration
st.set_page_config(
    page_title="LSTM Blockchain Malicious Transaction Detector",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.1rem;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.0rem;
        color: #475569;
        margin-bottom: 1.2rem;
    }
    .attack-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 1rem;
        margin-bottom: 0.8rem;
    }
    .status-badge-active {
        background-color: #DEF7EC;
        color: #03543F;
        padding: 4px 10px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .status-badge-restricted {
        background-color: #FDE8E8;
        color: #9B1C1C;
        padding: 4px 10px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .shield-box {
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        color: white;
        padding: 1.2rem;
        border-radius: 12px;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)


# Initialize Session State
def init_blockchain_state():
    w3 = Web3(EthereumTesterProvider())
    owner = w3.eth.accounts[0]
    accounts = {
        "Oracle Admin (Owner)": w3.eth.accounts[0],
        "Benign User Account": w3.eth.accounts[1],
        "Compromised Wallet (Attacker 1)": w3.eth.accounts[2],
        "Flash-Loan Exploiter (Attacker 2)": w3.eth.accounts[3],
        "MEV Sandwich Bot (Attacker 3)": w3.eth.accounts[4],
        "DeFi Vault / Target Recipient": w3.eth.accounts[5],
    }
    
    try:
        contract_address, abi = deploy_contract(w3, owner)
        deployment_success = True
        deployment_error = None
    except Exception as e:
        contract_address = None
        abi = None
        deployment_success = False
        deployment_error = str(e)
        
    oracle = None
    if deployment_success:
        oracle = TransactionOracle(w3, contract_address, abi)
        
    return {
        "w3": w3,
        "owner": owner,
        "accounts": accounts,
        "contract_address": contract_address,
        "abi": abi,
        "deployment_success": deployment_success,
        "deployment_error": deployment_error,
        "oracle": oracle,
        "tx_log": [],
        "sim_time": time.time()
    }


if 'blockchain_state' not in st.session_state:
    st.session_state.blockchain_state = init_blockchain_state()

state = st.session_state.blockchain_state
w3 = state["w3"]
contract_address = state["contract_address"]
abi = state["abi"]
oracle = state["oracle"]
accounts = state["accounts"]

model_exists = os.path.exists("data/lstm_model.pth")


def get_contract():
    return w3.eth.contract(address=contract_address, abi=abi)


# Sidebar
with st.sidebar:
    st.image("https://ethereum.org/static/a183661dd70e0e58438c894982fa7e56/9060b/ethereum-logo-wireframe.png", width=55)
    st.title("🛡️ AI Security Oracle")
    st.markdown(f"**Contract Address:**\n`{contract_address if contract_address else 'Not Deployed'}`")
    st.markdown(f"**Oracle Operator:**\n`{state['owner'][:10]}...{state['owner'][-4:]}`")
    st.markdown(f"**Defense Mode:** `Pre-Execution Real-Time Shield`")
    st.markdown(f"**Model Status:** {'🟢 Active & Loaded' if model_exists else '🔴 Not Trained'}")
    
    st.markdown("---")
    st.markdown("### 🦊 MetaMask Browser DApp")
    st.info("Want to connect your real browser MetaMask wallet and sign transactions live on Ganache? Open the MetaMask DApp at `http://localhost:8000`!")
    st.markdown("""
    **To start MetaMask DApp Server:**
    ```powershell
    python start_ganache_and_app.py
    ```
    """)
    
    st.markdown("---")
    if st.button("🔄 Reset Blockchain & Unblock All", use_container_width=True):
        st.session_state.blockchain_state = init_blockchain_state()
        st.rerun()

# Main Header
st.markdown('<div class="main-header">🛡️ Real-Time AI Blockchain Attack Defense & Interceptor</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Pre-Execution LSTM Neural Network Shield: Evaluates Transaction Sequences in Real-Time & Blocks Malicious Attacks On-Chain</div>', unsafe_allow_html=True)

# MetaMask Banner in main view
st.markdown("""
<div style="background: linear-gradient(135deg, rgba(246, 133, 27, 0.15) 0%, rgba(226, 118, 27, 0.05) 100%); border: 1px solid rgba(246, 133, 27, 0.4); border-radius: 12px; padding: 0.9rem 1.2rem; margin-bottom: 1.2rem; display: flex; align-items: center; justify-content: space-between;">
    <div>
        <strong style="color: #F6851B; font-size: 1.05rem;">🦊 Interactive MetaMask & Ganache Browser DApp Ready!</strong><br>
        <span style="font-size: 0.88rem; color: #94A3B8;">Connect your MetaMask extension directly, add Ganache local network, and trigger live browser wallet popups & on-chain reverts.</span>
    </div>
    <a href="http://localhost:8000" target="_blank" style="background: #F6851B; color: white; padding: 0.5rem 1rem; border-radius: 8px; text-decoration: none; font-weight: 600; font-size: 0.85rem;">Open MetaMask DApp ↗</a>
</div>
""", unsafe_allow_html=True)

# Tabs
tab_arena, tab_custom, tab_compare, tab_inspector, tab_info = st.tabs([
    "⚔️ Real-Time Attack Scenarios",
    "🛠️ Custom Attack Studio",
    "📊 4-Model Benchmark",
    "🔍 Sequence Inspector",
    "📖 Architecture & Specs"
])


# ==========================================
# TAB 1: Real-Time Attack Scenarios
# ==========================================
with tab_arena:
    col_acc, col_stream = st.columns([1.15, 0.85])
    
    with col_acc:
        st.subheader("🏦 Live Blockchain Accounts & Balances")
        contract = get_contract()
        account_data = []
        
        for name, addr in accounts.items():
            balance = w3.eth.get_balance(addr)
            balance_eth = float(w3.from_wei(balance, 'ether'))
            status_code = contract.functions.getAccountStatus(addr).call()
            reason = contract.functions.getRestrictionReason(addr).call()
            
            if status_code == 0:
                status_html = '<span class="status-badge-active">🟢 Active</span>'
            elif status_code == 1:
                status_html = '<span class="status-badge-flagged">🟡 Flagged</span>'
            else:
                status_html = '<span class="status-badge-restricted">🔴 RESTRICTED</span>'
                
            account_data.append({
                "Account Role": name,
                "Address": f"`{addr[:6]}...{addr[-4:]}`",
                "Balance (ETH)": f"**{balance_eth:.2f} ETH**",
                "Security Status": status_html,
                "Restriction Reason": reason if reason else "None (Safe)"
            })
            
        df_acc = pd.DataFrame(account_data)
        st.write(df_acc.to_html(escape=False, index=False), unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        
        st.subheader("🚀 Real-Time Attack & Defense Scenarios")
        st.markdown("Launch realistic Ethereum exploit scenarios. The **AI Security Interceptor** evaluates the sequence and **aborts the transaction before execution** if malicious.")
        
        col_sc1, col_sc2 = st.columns(2)
        
        with col_sc1:
            # SCENARIO 1: Flash Loan Exploit
            with st.container():
                st.markdown("""
                **⚡ Scenario 1: DeFi Flash Loan Exploit**  
                *Exploiter borrows 120 ETH in an atomic transaction with 450 Gwei gas fee targeting DeFi contract.*
                """)
                if st.button("🚀 Launch Flash Loan Exploit", use_container_width=True, disabled=not model_exists):
                    sender = accounts["Flash-Loan Exploiter (Attacker 2)"]
                    target = accounts["DeFi Vault / Target Recipient"]
                    state["sim_time"] += 0.5 # 0.5s interval
                    
                    with st.spinner("Oracle intercepting transaction candidate..."):
                        result = oracle.intercept_and_process_transaction(
                            sender=sender,
                            recipient=target,
                            amount_eth=120.0,
                            gas_price_gwei=450.0,
                            is_contract=True,
                            timestamp=state["sim_time"],
                            oracle_operator=state["owner"]
                        )
                        
                        state["tx_log"].insert(0, {
                            "Time": time.strftime('%H:%M:%S'),
                            "Scenario": "⚡ Flash Loan Exploit",
                            "Sender": "Flash Exploiter",
                            "Amount": "120.00 ETH",
                            "Gas": "450 Gwei",
                            "Risk Score": f"{result['risk_score']*100:.1f}%",
                            "Result": result['decision'],
                            "Message": result['message']
                        })
                        
                        if result["blocked"]:
                            st.error(result["message"])
                        else:
                            st.success(result["message"])
                    st.rerun()

            st.markdown("---")

            # SCENARIO 2: Rapid Balance Drain
            with st.container():
                st.markdown("""
                **🚨 Scenario 2: Compromised Key Rapid Drain / Rugpull**  
                *Attacker dumps 45 ETH in consecutive blocks with 350 Gwei gas fee to liquidate wallet.*
                """)
                if st.button("🚀 Launch Rapid Balance Drain", use_container_width=True, disabled=not model_exists):
                    sender = accounts["Compromised Wallet (Attacker 1)"]
                    target = accounts["DeFi Vault / Target Recipient"]
                    
                    # Pre-load initial deposits to make sequence realistic
                    if len(oracle.address_histories.get(sender, [])) == 0:
                        for _ in range(3):
                            state["sim_time"] += 3600
                            oracle.log_transaction(sender, target, 2.0, 25.0, False, state["sim_time"])
                            
                    state["sim_time"] += 10 # 10s apart
                    with st.spinner("AI analyzing liquidation pattern..."):
                        result = oracle.intercept_and_process_transaction(
                            sender=sender,
                            recipient=target,
                            amount_eth=45.0,
                            gas_price_gwei=350.0,
                            is_contract=False,
                            timestamp=state["sim_time"],
                            oracle_operator=state["owner"]
                        )
                        
                        state["tx_log"].insert(0, {
                            "Time": time.strftime('%H:%M:%S'),
                            "Scenario": "🚨 Rapid Wallet Drain",
                            "Sender": "Compromised Wallet",
                            "Amount": "45.00 ETH",
                            "Gas": "350 Gwei",
                            "Risk Score": f"{result['risk_score']*100:.1f}%",
                            "Result": result['decision'],
                            "Message": result['message']
                        })
                        
                        if result["blocked"]:
                            st.error(result["message"])
                        else:
                            st.success(result["message"])
                    st.rerun()

        with col_sc2:
            # SCENARIO 3: MEV Sandwich / Frontrun Bot
            with st.container():
                st.markdown("""
                **🥪 Scenario 3: MEV Sandwich / Frontrunning Bot**  
                *Bot submits 25 ETH transaction with extreme 750 Gwei gas fee to frontrun liquidity pool.*
                """)
                if st.button("🚀 Launch MEV Sandwich Bot", use_container_width=True, disabled=not model_exists):
                    sender = accounts["MEV Sandwich Bot (Attacker 3)"]
                    target = accounts["DeFi Vault / Target Recipient"]
                    state["sim_time"] += 1.0 # 1s interval
                    
                    with st.spinner("AI evaluating gas priority and contract interaction..."):
                        result = oracle.intercept_and_process_transaction(
                            sender=sender,
                            recipient=target,
                            amount_eth=25.0,
                            gas_price_gwei=750.0,
                            is_contract=True,
                            timestamp=state["sim_time"],
                            oracle_operator=state["owner"]
                        )
                        
                        state["tx_log"].insert(0, {
                            "Time": time.strftime('%H:%M:%S'),
                            "Scenario": "🥪 MEV Sandwich Attack",
                            "Sender": "MEV Bot",
                            "Amount": "25.00 ETH",
                            "Gas": "750 Gwei",
                            "Risk Score": f"{result['risk_score']*100:.1f}%",
                            "Result": result['decision'],
                            "Message": result['message']
                        })
                        
                        if result["blocked"]:
                            st.error(result["message"])
                        else:
                            st.success(result["message"])
                    st.rerun()

            st.markdown("---")

            # SCENARIO 4: Normal Benign Transfer
            with st.container():
                st.markdown("""
                **🟢 Scenario 4: Normal Benign User Transfer**  
                *Standard user transfers 0.75 ETH with standard 25 Gwei gas fee (spaced hours apart).*
                """)
                if st.button("✅ Send Normal Safe Transaction", use_container_width=True, disabled=not model_exists):
                    sender = accounts["Benign User Account"]
                    target = accounts["DeFi Vault / Target Recipient"]
                    state["sim_time"] += 3600 # 1 hour spacing
                    
                    with st.spinner("AI validating standard transaction..."):
                        result = oracle.intercept_and_process_transaction(
                            sender=sender,
                            recipient=target,
                            amount_eth=0.75,
                            gas_price_gwei=25.0,
                            is_contract=False,
                            timestamp=state["sim_time"],
                            oracle_operator=state["owner"]
                        )
                        
                        state["tx_log"].insert(0, {
                            "Time": time.strftime('%H:%M:%S'),
                            "Scenario": "🟢 Normal User Transfer",
                            "Sender": "Benign User",
                            "Amount": "0.75 ETH",
                            "Gas": "25 Gwei",
                            "Risk Score": f"{result['risk_score']*100:.1f}%",
                            "Result": result['decision'],
                            "Message": result['message']
                        })
                        
                        if result["blocked"]:
                            st.error(result["message"])
                        else:
                            st.success(result["message"])
                    st.rerun()

    with col_stream:
        st.subheader("🛡️ Live Interception Event Feed")
        if len(state["tx_log"]) > 0:
            df_logs = pd.DataFrame(state["tx_log"])
            st.dataframe(df_logs, use_container_width=True, height=520)
            if st.button("🧹 Clear Event Feed"):
                state["tx_log"] = []
                st.rerun()
        else:
            st.info("No transaction events recorded yet. Click one of the attack scenarios on the left to watch real-time interception!")


# ==========================================
# TAB 2: Custom Attack Studio
# ==========================================
with tab_custom:
    st.subheader("🛠️ Custom Attack Scenario Builder & Live Interceptor")
    st.markdown("Configure custom parameters to test the limits of the LSTM neural network pre-execution shield.")
    
    col_c1, col_c2 = st.columns([1, 1])
    
    with col_c1:
        st.markdown("#### ⚙️ Attack / Transaction Parameters")
        sender_name = st.selectbox("Sender Account", list(accounts.keys()), index=2)
        sender_addr = accounts[sender_name]
        
        target_name = st.selectbox("Recipient Account", list(accounts.keys()), index=5)
        target_addr = accounts[target_name]
        
        amt_val = st.slider("Transaction Amount (Ether)", min_value=0.001, max_value=200.0, value=15.0, step=0.5)
        gas_val = st.slider("Gas Price (Gwei)", min_value=5.0, max_value=1000.0, value=300.0, step=25.0)
        interval_unit = st.selectbox("Time Interval Since Last Transaction", ["1 second (Instant Attack)", "10 seconds", "1 minute", "1 hour (Normal)", "6 hours"])
        
        interval_map = {
            "1 second (Instant Attack)": 1.0,
            "10 seconds": 10.0,
            "1 minute": 60.0,
            "1 hour (Normal)": 3600.0,
            "6 hours": 21600.0
        }
        interval_sec = interval_map[interval_unit]
        
        is_contract_call = st.checkbox("Interacting with Smart Contract (e.g., DeFi / Flash Loan Pool)", value=True)
        
        # Real-time risk preview
        cand_tx = {
            'amount': amt_val,
            'gas_price': gas_val,
            'is_contract': is_contract_call,
            'timestamp': state["sim_time"] + interval_sec
        }
        is_mal_prev, risk_prev = oracle.predict_risk(sender_addr, cand_tx) if oracle else (False, 0.0)
        
        st.markdown("---")
        st.markdown(f"**Pre-Execution Risk Estimate:** `{risk_prev * 100:.2f}%` ({'🚨 MALICIOUS - WILL BE BLOCKED' if is_mal_prev else '🟢 BENIGN - WILL BE APPROVED'})")
        st.progress(risk_prev)

    with col_c2:
        st.markdown("#### ⚡ Launch Transaction / Attack")
        st.markdown("""
        When you click **'Send & Intercept Transaction'**:
        1. **Pre-Execution Shield**: The LSTM inspects the 10-step sequence including this transaction.
        2. **Risk Threshold Evaluation**: If Risk $\ge 50\%$, on-chain restriction is dispatched immediately and the transaction is **ABORTED**.
        3. **Zero Funds Lost**: If blocked, no Ether leaves the sender or reaches the recipient!
        """)
        
        if st.button("🚀 Send & Intercept Transaction", use_container_width=True, disabled=not model_exists):
            state["sim_time"] += interval_sec
            with st.spinner("AI evaluating transaction candidate..."):
                res = oracle.intercept_and_process_transaction(
                    sender=sender_addr,
                    recipient=target_addr,
                    amount_eth=amt_val,
                    gas_price_gwei=gas_val,
                    is_contract=is_contract_call,
                    timestamp=state["sim_time"],
                    oracle_operator=state["owner"]
                )
                
                state["tx_log"].insert(0, {
                    "Time": time.strftime('%H:%M:%S'),
                    "Scenario": "🛠️ Custom Attack/Tx",
                    "Sender": sender_name[:15],
                    "Amount": f"{amt_val:.2f} ETH",
                    "Gas": f"{gas_val} Gwei",
                    "Risk Score": f"{res['risk_score']*100:.1f}%",
                    "Result": res['decision'],
                    "Message": res['message']
                })
                
                if res["blocked"]:
                    st.error(res["message"])
                else:
                    st.success(res["message"])
            st.rerun()


# ==========================================
# TAB 3: 4-Model Benchmark
# ==========================================
with tab_compare:
    st.subheader("📊 4-Deep Learning Architecture Comparative Benchmarking")
    st.markdown("""
    This benchmark compares the **ICCVBIC 2026 Paper** architectures on sequential Ethereum transaction classification:
    * **LSTM** (Standard 2-Layer Recurrent Neural Network)
    * **Bi-LSTM** (Bidirectional Long Short-Term Memory)
    * **GRU** (Gated Recurrent Unit)
    * **1D-CNN** (1D Convolutional Neural Network)
    """)
    
    col_b1, col_b2 = st.columns([0.8, 1.2])
    with col_b1:
        st.markdown("#### 🏋️ Train & Retrain Models")
        train_samples = st.slider("Dataset Size (Accounts)", min_value=600, max_value=3000, value=1600, step=200)
        train_epochs = st.slider("Training Epochs", min_value=5, max_value=30, value=20, step=5)
        train_lr = st.select_slider("Learning Rate", options=[0.001, 0.005, 0.01], value=0.005)
        
        if st.button("🚀 Retrain All 4 Models", use_container_width=True):
            with st.spinner("Training models..."):
                X, y = generate_synthetic_data(num_samples=train_samples, seq_len=10)
                mean, std = calculate_scaling_parameters(X)
                
                os.makedirs("data", exist_ok=True)
                with open("data/scaling_params.json", "w") as f:
                    json.dump({"mean": mean, "std": std}, f, indent=4)
                    
                X_scaled = scale_data(X, mean, std)
                
                from sklearn.model_selection import train_test_split
                from torch.utils.data import TensorDataset, DataLoader
                
                X_train, X_test, y_train, y_test = train_test_split(
                    X_scaled, y, test_size=0.2, random_state=42, stratify=y
                )
                
                train_x_tensor = torch.tensor(X_train, dtype=torch.float32)
                train_y_tensor = torch.tensor(y_train, dtype=torch.float32)
                test_x_tensor = torch.tensor(X_test, dtype=torch.float32)
                
                train_loader = DataLoader(TensorDataset(train_x_tensor, train_y_tensor), batch_size=32, shuffle=True)
                
                models = {
                    "LSTM": TransactionLSTM(input_dim=5, hidden_dim=32, num_layers=2, output_dim=1),
                    "Bi-LSTM": TransactionBiLSTM(input_dim=5, hidden_dim=32, num_layers=2, output_dim=1),
                    "GRU": TransactionGRU(input_dim=5, hidden_dim=32, num_layers=2, output_dim=1),
                    "1D-CNN": TransactionCNN(input_dim=5, seq_len=10, num_filters=32, output_dim=1),
                }
                
                results = {}
                for name, model in models.items():
                    metrics = train_single_model(name, model, train_loader, test_x_tensor, y_test, epochs=train_epochs, lr=train_lr)
                    results[name] = metrics
                    torch.save(model.state_dict(), f"data/{name.lower().replace('-', '')}_model.pth")
                    
                with open("data/model_comparison.json", "w") as f:
                    json.dump(results, f, indent=4)
                    
                state["oracle"] = TransactionOracle(w3, contract_address, abi)
                st.success("All models successfully trained!")
                st.rerun()

    with col_b2:
        st.markdown("#### 🏆 Benchmark Metrics Comparison")
        if os.path.exists("data/model_comparison.json"):
            with open("data/model_comparison.json", "r") as f:
                comp_data = json.load(f)
                
            table_rows = []
            for name, m in comp_data.items():
                table_rows.append({
                    "Model": name,
                    "Accuracy": f"{m['accuracy'] * 100:.2f}%",
                    "Precision": f"{m['precision'] * 100:.2f}%",
                    "Recall": f"{m['recall'] * 100:.2f}%",
                    "F1-Score": f"{m['f1_score'] * 100:.2f}%",
                    "Train Time": f"{m['train_time_sec']:.2f}s",
                    "Inference Time": f"{m['inference_time_sec']:.4f}s"
                })
            st.dataframe(pd.DataFrame(table_rows), use_container_width=True)
            
            # Curves
            st.markdown("#### 📈 Training Curves")
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8))
            colors = {"LSTM": "#3B82F6", "Bi-LSTM": "#8B5CF6", "GRU": "#10B981", "1D-CNN": "#F59E0B"}
            for name, m in comp_data.items():
                c = colors.get(name, "#000000")
                ax1.plot(range(1, len(m["history_loss"]) + 1), m["history_loss"], label=name, color=c, lw=2)
                ax2.plot(range(1, len(m["history_acc"]) + 1), m["history_acc"], label=name, color=c, lw=2)
                
            ax1.set_title("Training Loss")
            ax1.set_xlabel("Epoch")
            ax1.legend()
            ax1.grid(True, alpha=0.3)
            
            ax2.set_title("Training Accuracy")
            ax2.set_xlabel("Epoch")
            ax2.legend()
            ax2.grid(True, alpha=0.3)
            plt.tight_layout()
            st.pyplot(fig)


# ==========================================
# TAB 4: Sequence Inspector
# ==========================================
with tab_inspector:
    st.subheader("🔍 Transaction Sequence & Risk Inspector")
    inspect_name = st.selectbox("Select Account", list(accounts.keys()), key="ins_sel")
    inspect_addr = accounts[inspect_name]
    
    hist = oracle.address_histories.get(inspect_addr, []) if oracle else []
    
    col_i1, col_i2 = st.columns([1.1, 0.9])
    with col_i1:
        st.markdown(f"**Tracked Sequence History for:** `{inspect_addr}`")
        if len(hist) > 0:
            st.dataframe(pd.DataFrame(hist), use_container_width=True)
        else:
            st.info("No transaction history recorded yet for this address. Run a scenario in Tab 1 to populate history.")
            
    with col_i2:
        st.markdown("**🧠 Neural Network Inference Risk Score**")
        if len(hist) >= 1:
            is_mal, score = oracle.predict_risk(inspect_addr)
            st.metric("Malicious Risk Probability", f"{score * 100:.2f}%", delta="MALICIOUS" if is_mal else "SAFE", delta_color="inverse")
            st.progress(score)
            
            if is_mal:
                st.error("🚨 HIGH RISK SEQUENCE DETECTED! Exploitation pattern identified.")
            else:
                st.success("🟢 SAFE SEQUENCE. Account operates within standard bounds.")
        else:
            st.info("Requires recorded transactions to compute sequential risk score.")


# ==========================================
# TAB 5: Architecture & Specs
# ==========================================
with tab_info:
    st.subheader("📖 Research Paper Architecture & Specifications")
    st.markdown("""
    ### 🔬 Overview (ICCVBIC 2026)
    This framework implements an **Intelligent LSTM-based Smart Contract Framework for Detecting Malicious Transactions in Ethereum Blockchain Ecosystem**.
    
    ---
    ### 🛡️ Pre-Execution Interception Pipeline
    ```mermaid
    graph LR
        A["User/Attacker Dispatches Tx"] --> B["AI Oracle Pre-Inspection"]
        B --> C{"Risk Score >= 0.5?"}
        C -- "YES (Malicious)" --> D["On-Chain restrictAddress() Dispatched"]
        D --> E["Tx ABORTED (0 ETH Lost)"]
        C -- "NO (Safe)" --> F["executeTransaction() Mined On-Chain"]
        F --> G["Tx Logged into Sequence"]
    ```
    
    ---
    ### 🧠 Features Explored by LSTM (10-Step Sequence Window)
    1. **`time_diff`**: Time interval in minutes between consecutive transactions.
    2. **`amount`**: Value in Ether.
    3. **`is_incoming`**: 1.0 = incoming transfer, 0.0 = outgoing transfer.
    4. **`gas_price`**: Gas price in Gwei (signals frontrunning/MEV attacks).
    5. **`is_contract`**: 1.0 = Smart contract / DeFi interaction, 0.0 = Standard transfer.
    """)
