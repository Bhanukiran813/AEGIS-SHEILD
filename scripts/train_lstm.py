"""
train_lstm.py
=============
Dataset Generation, Multi-Model Deep Learning Training Pipeline & Benchmark Evaluation.
Matches the methodology of ICCVBIC 2026 Paper.
"""

import os
import json
import time
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import TensorDataset, DataLoader
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, precision_recall_fscore_support

from lstm_model import TransactionLSTM, TransactionBiLSTM, TransactionGRU, TransactionCNN, preprocess_sequence

# Reproducibility seed
np.random.seed(42)
torch.manual_seed(42)


def generate_synthetic_data(num_samples: int = 1600, seq_len: int = 10):
    """
    Generates realistic sequential transaction dataset matching Ethereum transaction behaviors.
    50% Benign/Normal accounts, 50% Malicious accounts across 4 distinct attack patterns.
    """
    X = []
    y = []

    # 1. Normal/Benign Accounts (Label 0: 50% of data)
    for _ in range(num_samples // 2):
        seq = []
        for _ in range(seq_len):
            time_diff = float(np.random.exponential(scale=180.0))  # Avg 3 hours between txs
            amount = float(np.random.lognormal(mean=-1.2, sigma=0.8))  # 0.1 - 2.5 ETH
            is_incoming = 1.0 if np.random.rand() > 0.45 else 0.0  # Natural deposit/withdrawal mix
            gas_price = float(max(5.0, np.random.normal(loc=25.0, scale=8.0)))  # 15-35 Gwei
            is_contract = 1.0 if np.random.rand() > 0.85 else 0.0  # Occasional standard contract use
            seq.append([time_diff, amount, is_incoming, gas_price, is_contract])
        X.append(seq)
        y.append(0.0)

    # 2. Malicious Accounts (Label 1: 50% of data)
    malicious_count = num_samples - len(y)
    split_each = malicious_count // 4

    # Sub-type A: Phishing & Sybil Airdrop Spamming (High frequency, tiny amounts, 100% outbound)
    for _ in range(split_each):
        seq = []
        for _ in range(seq_len):
            time_diff = float(np.random.uniform(0.05, 1.5))  # Seconds to 1 min apart
            amount = float(np.random.uniform(0.0001, 0.01))  # Dust/micro-amounts
            is_incoming = 0.0  # Outgoing spam
            gas_price = float(np.random.uniform(35.0, 70.0))  # Higher gas to push quickly
            is_contract = 0.0
            seq.append([time_diff, amount, is_incoming, gas_price, is_contract])
        X.append(seq)
        y.append(1.0)

    # Sub-type B: Sudden Drain / Rug-Pull / Compromised Key (Rapid liquidation of all balance)
    for _ in range(split_each):
        seq = []
        # Initial normal deposits
        for _ in range(seq_len - 3):
            time_diff = float(np.random.exponential(scale=200.0))
            amount = float(np.random.uniform(1.0, 5.0))
            is_incoming = 1.0
            gas_price = float(np.random.uniform(20.0, 30.0))
            is_contract = 0.0
            seq.append([time_diff, amount, is_incoming, gas_price, is_contract])
        # Rapid drain burst
        for _ in range(3):
            time_diff = float(np.random.uniform(0.01, 0.4))  # Immediate consecutive blocks
            amount = float(np.random.uniform(15.0, 80.0))  # Large drain
            is_incoming = 0.0  # Complete outflow
            gas_price = float(np.random.uniform(250.0, 600.0))  # Aggressive front-run gas
            is_contract = 0.0
            seq.append([time_diff, amount, is_incoming, gas_price, is_contract])
        X.append(seq)
        y.append(1.0)

    # Sub-type C: Smart Contract & Flash Loan Exploit (Atomic execution, massive amounts, 100% smart contracts)
    for _ in range(split_each):
        seq = []
        for _ in range(seq_len):
            time_diff = float(np.random.uniform(0.0, 0.05))  # Same block / instant
            amount = float(np.random.uniform(80.0, 350.0))  # Massive flash loan amounts
            is_incoming = 1.0 if np.random.rand() > 0.5 else 0.0
            gas_price = float(np.random.uniform(180.0, 450.0))  # MEV/High priority gas
            is_contract = 1.0  # 100% smart contract call
            seq.append([time_diff, amount, is_incoming, gas_price, is_contract])
        X.append(seq)
        y.append(1.0)

    # Sub-type D: Sandwich / Frontrunning MEV Bot attack
    remaining = num_samples - len(y)
    for _ in range(remaining):
        seq = []
        for _ in range(seq_len):
            time_diff = float(np.random.uniform(0.02, 0.5))
            amount = float(np.random.uniform(5.0, 30.0))
            is_incoming = 1.0 if np.random.rand() > 0.5 else 0.0
            gas_price = float(np.random.uniform(300.0, 800.0))  # Extreme gas priority
            is_contract = 1.0
            seq.append([time_diff, amount, is_incoming, gas_price, is_contract])
        X.append(seq)
        y.append(1.0)

    return np.array(X, dtype=np.float32), np.array(y, dtype=np.float32)


def calculate_scaling_parameters(X: np.ndarray):
    """Calculates feature-wise mean and standard deviation for Z-score normalization."""
    flat_X = X.reshape(-1, X.shape[-1])
    mean = np.mean(flat_X, axis=0)
    std = np.std(flat_X, axis=0)
    std[std == 0.0] = 1.0
    return mean.astype(float).tolist(), std.astype(float).tolist()


def scale_data(X: np.ndarray, mean: list, std: list) -> np.ndarray:
    """Applies Z-score scaling to 3D sequential feature array."""
    mean_arr = np.array(mean, dtype=np.float32)
    std_arr = np.array(std, dtype=np.float32)
    X_scaled = (X - mean_arr) / std_arr
    return X_scaled.astype(np.float32)


def train_single_model(model_name: str, model: nn.Module, train_loader: DataLoader, test_x_tensor: torch.Tensor, y_test: np.ndarray, epochs: int = 20, lr: float = 0.005):
    """
    Trains an individual deep learning model and records loss/accuracy curves.
    """
    criterion = nn.BCELoss()
    optimizer = optim.Adam(model.parameters(), lr=lr)
    
    history_loss = []
    history_acc = []
    
    start_time = time.time()
    model.train()
    
    for epoch in range(epochs):
        epoch_loss = 0.0
        correct = 0
        total = 0
        
        for batch_x, batch_y in train_loader:
            optimizer.zero_grad()
            outputs = model(batch_x).squeeze(-1)
            if outputs.dim() == 0:
                outputs = outputs.unsqueeze(0)
                
            loss = criterion(outputs, batch_y)
            loss.backward()
            optimizer.step()
            
            epoch_loss += loss.item() * batch_x.size(0)
            predictions = (outputs >= 0.5).float()
            correct += (predictions == batch_y).sum().item()
            total += batch_y.size(0)
            
        avg_loss = epoch_loss / total
        accuracy = correct / total
        history_loss.append(float(avg_loss))
        history_acc.append(float(accuracy))
        
    train_duration = time.time() - start_time
    
    # Evaluate on test set
    model.eval()
    inference_start = time.time()
    with torch.no_grad():
        test_outputs = model(test_x_tensor).squeeze(-1)
        if test_outputs.dim() == 0:
            test_outputs = test_outputs.unsqueeze(0)
        test_preds = (test_outputs >= 0.5).float().cpu().numpy()
        
    inference_duration = time.time() - inference_start
    
    acc = float(accuracy_score(y_test, test_preds))
    prec, rec, f1, _ = precision_recall_fscore_support(y_test, test_preds, average='binary', zero_division=0)
    cm = confusion_matrix(y_test, test_preds).tolist()
    
    return {
        "model_name": model_name,
        "accuracy": acc,
        "precision": float(prec),
        "recall": float(rec),
        "f1_score": float(f1),
        "confusion_matrix": cm,
        "train_time_sec": round(train_duration, 3),
        "inference_time_sec": round(inference_duration, 4),
        "history_loss": history_loss,
        "history_acc": history_acc,
        "final_loss": round(history_loss[-1], 4),
    }


def main():
    print("==========================================================")
    print("Ethereum AI Framework - Multi-Model Training & Benchmark")
    print("==========================================================\n", flush=True)
    
    os.makedirs("data", exist_ok=True)
    
    # 1. Generate dataset
    print("[1] Generating 1,600 sequential Ethereum transaction accounts...", flush=True)
    X, y = generate_synthetic_data(num_samples=1600, seq_len=10)
    
    # 2. Scaling parameters
    mean, std = calculate_scaling_parameters(X)
    with open("data/scaling_params.json", "w") as f:
        json.dump({"mean": mean, "std": std}, f, indent=4)
    print("Saved scaling parameters to data/scaling_params.json", flush=True)
    
    # 3. Save raw CSV dataset
    rows = []
    for i in range(len(X)):
        for step in range(len(X[i])):
            rows.append({
                "account_id": i,
                "tx_step": step,
                "time_diff_min": float(X[i, step, 0]),
                "amount_eth": float(X[i, step, 1]),
                "is_incoming": int(X[i, step, 2]),
                "gas_price_gwei": float(X[i, step, 3]),
                "is_contract": int(X[i, step, 4]),
                "label": int(y[i])
            })
    pd.DataFrame(rows).to_csv("data/ethereum_dataset.csv", index=False)
    print("Saved dataset to data/ethereum_dataset.csv\n", flush=True)
    
    # 4. Scale dataset
    X_scaled = scale_data(X, mean, std)
    
    # 5. Split train/test
    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )
    
    train_x_tensor = torch.tensor(X_train, dtype=torch.float32)
    train_y_tensor = torch.tensor(y_train, dtype=torch.float32)
    test_x_tensor = torch.tensor(X_test, dtype=torch.float32)
    
    train_dataset = TensorDataset(train_x_tensor, train_y_tensor)
    train_loader = DataLoader(train_dataset, batch_size=32, shuffle=True)
    
    # 6. Define the 4 Deep Learning Models
    models = {
        "LSTM": TransactionLSTM(input_dim=5, hidden_dim=32, num_layers=2, output_dim=1),
        "Bi-LSTM": TransactionBiLSTM(input_dim=5, hidden_dim=32, num_layers=2, output_dim=1),
        "GRU": TransactionGRU(input_dim=5, hidden_dim=32, num_layers=2, output_dim=1),
        "1D-CNN": TransactionCNN(input_dim=5, seq_len=10, num_filters=32, output_dim=1),
    }
    
    comparison_results = {}
    
    print("[2] Training and evaluating all 4 Deep Learning Models...", flush=True)
    for name, model in models.items():
        print(f"\n--- Training {name} Model ---", flush=True)
        metrics = train_single_model(name, model, train_loader, test_x_tensor, y_test, epochs=20, lr=0.005)
        comparison_results[name] = metrics
        
        # Save model weights
        save_path = f"data/{name.lower().replace('-', '')}_model.pth"
        torch.save(model.state_dict(), save_path)
        
        print(f"  -> Accuracy: {metrics['accuracy'] * 100:.2f}% | Precision: {metrics['precision'] * 100:.2f}% | Recall: {metrics['recall'] * 100:.2f}% | F1-Score: {metrics['f1_score'] * 100:.2f}%", flush=True)
        print(f"  -> Training Time: {metrics['train_time_sec']}s | Saved to {save_path}", flush=True)

    # 7. Save comparison metrics to JSON
    with open("data/model_comparison.json", "w") as f:
        json.dump(comparison_results, f, indent=4)
    print("\n[3] Saved 4-model comparison metrics to data/model_comparison.json", flush=True)
    
    print("\n==========================================================")
    print("Summary of 4-Model Comparative Analysis (ICCVBIC 2026 Paper)")
    print("==========================================================")
    print(f"{'Model':<12} | {'Accuracy':<10} | {'Precision':<10} | {'Recall':<10} | {'F1-Score':<10} | {'Train Time':<10}")
    print("-" * 72)
    for name, m in comparison_results.items():
        print(f"{name:<12} | {m['accuracy']*100:>8.2f}% | {m['precision']*100:>8.2f}% | {m['recall']*100:>8.2f}% | {m['f1_score']*100:>8.2f}% | {m['train_time_sec']:>8.2f}s")
    print("==========================================================\n", flush=True)


if __name__ == "__main__":
    main()
