# 🛡️ Intelligent LSTM Smart Contract Framework for Detecting Malicious Transactions

[![Ethereum](https://img.shields.io/badge/Blockchain-Ethereum-3C3C3D?logo=ethereum)](https://ethereum.org)
[![PyTorch](https://img.shields.io/badge/Deep%20Learning-PyTorch%202.0+-EE4C2C?logo=pytorch)](https://pytorch.org)
[![Solidity](https://img.shields.io/badge/Solidity-^0.8.0-363636?logo=solidity)](https://soliditylang.org)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit)](https://streamlit.io)

This project implements an automated, AI-powered transaction validation and security framework for the Ethereum blockchain ecosystem based on the research paper:
> **"An Intelligent LSTM based Smart Contract Framework for Detecting Malicious Transactions in Ethereum Blockchain Ecosystem"** *(ICCVBIC 2026)*

---

## 🚀 Key Features

* **Solidity Smart Contract ([`contracts/TransactionManager.sol`](file:///d:/Block_chain_project/contracts/TransactionManager.sol))**: Maintains on-chain account restriction states (`Active`, `Flagged`, `Restricted`) and automatically rejects transactions from blocked wallets via the `onlyActive` modifier.
* **Deep Learning Sequence Models ([`scripts/lstm_model.py`](file:///d:/Block_chain_project/scripts/lstm_model.py))**: Implements 4 neural network architectures:
  1. **Standard LSTM** (2-Layer Recurrent Neural Network - 99.43% Accuracy)
  2. **Bi-LSTM** (Bidirectional Long Short-Term Memory)
  3. **GRU** (Gated Recurrent Unit)
  4. **1D-CNN** (1D Convolutional Neural Network)
* **Automated Security Oracle ([`scripts/oracle.py`](file:///d:/Block_chain_project/scripts/oracle.py))**: Listens to transactions, maintains 10-step sequence histories, runs real-time PyTorch inference, and invokes on-chain restriction when malicious patterns are detected.
* **E2E Simulation CLI ([`scripts/run_simulation.py`](file:///d:/Block_chain_project/scripts/run_simulation.py))**: Automated test demonstrating benign transaction approval and real-time on-chain blocking of malicious accounts.
* **Interactive Streamlit Dashboard ([`app.py`](file:///d:/Block_chain_project/app.py))**: A rich web dashboard featuring real-time account tracking, interactive attack simulations, 4-model comparative benchmark plots, and sequence inspection.

---

## 📁 Project Structure

```
Block_chain_project/
├── contracts/
│   ├── TransactionManager.sol     # Solidity contract with fraud-blocking rules
│   └── compiled_contracts.json    # Pre-compiled ABI and Bytecode artifacts
├── data/
│   ├── ethereum_dataset.csv       # 1,600-sample sequential Ethereum dataset
│   ├── scaling_params.json        # Feature scaling parameters (mean, std)
│   ├── model_comparison.json      # 4-model benchmark evaluation metrics
│   ├── lstm_model.pth             # Trained LSTM weights
│   ├── bilstm_model.pth           # Trained Bi-LSTM weights
│   ├── gru_model.pth              # Trained GRU weights
│   └── 1dcnn_model.pth            # Trained 1D-CNN weights
├── scripts/
│   ├── compile.py                 # Solidity compilation utility
│   ├── deploy_contract.py         # Web3.py contract deployment
│   ├── lstm_model.py              # PyTorch model definitions & sequence preprocessing
│   ├── train_lstm.py              # Multi-model training and evaluation pipeline
│   ├── oracle.py                  # AI Oracle middleware & on-chain restriction bridge
│   └── run_simulation.py          # End-to-end CLI simulation test
├── app.py                         # Streamlit Interactive Web Application
├── requirements.txt               # Dependencies list
└── README.md                      # Documentation
```

---

## 🧠 Sequence Features Analyzed

Each transaction sequence consists of 10 consecutive steps with 5 features:
1. **`time_diff`**: Time interval in minutes since the previous transaction.
2. **`amount`**: The transaction value in Ether.
3. **`is_incoming`**: Direction of transaction (1.0 for incoming deposit, 0.0 for outgoing transfer).
4. **`gas_price`**: Gas price in Gwei (used to detect MEV/frontrunning exploits).
5. **`is_contract`**: 1.0 if interacting with a smart contract, 0.0 for standard EOA transfer.

---

## 🛠️ Quickstart & Running

### 1. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 2. Option A: Run MetaMask Web DApp + Ganache (Browser Wallet Popups)
To use real MetaMask browser popups and connect to Ganache:
```powershell
python start_ganache_and_app.py
```
* Automatically detects or launches Ganache on `http://127.0.0.1:7545` / `8545`.
* Deploys `TransactionManager.sol` to Ganache.
* Opens the interactive Web DApp at `http://localhost:8000`.
* Click **"🦊 Connect MetaMask"** and **"⚙️ Add/Switch to Ganache"** to test live transaction signing and on-chain reverts!

### 3. Option B: Run Streamlit Interactive Dashboard
```powershell
streamlit run app.py
```
Open `http://localhost:8501` to use the full simulation playground, 4-model comparative benchmarks, and sequence inspector.

### 4. Option C: Run CLI Simulation
```powershell
python scripts/run_simulation.py
```
