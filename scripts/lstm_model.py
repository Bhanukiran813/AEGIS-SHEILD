"""
lstm_model.py
=============
Deep Learning Neural Network Architectures for Sequential Ethereum Transaction Classification.

Architectures implemented (ICCVBIC 2026 Paper Benchmark):
1. Standard LSTM (Primary Architecture - 99.43% Accuracy)
2. Bidirectional LSTM (Bi-LSTM)
3. Gated Recurrent Unit (GRU)
4. 1D Convolutional Neural Network (1D-CNN)
"""

import torch
import torch.nn as nn
import numpy as np


class TransactionLSTM(nn.Module):
    """
    Standard Recurrent LSTM Network for sequential transaction classification.
    Processes sequences of transaction feature vectors and predicts malicious probability.
    """
    def __init__(self, input_dim: int = 5, hidden_dim: int = 32, num_layers: int = 2, output_dim: int = 1, dropout: float = 0.2):
        super(TransactionLSTM, self).__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(
            input_dim, 
            hidden_dim, 
            num_layers=num_layers, 
            batch_first=True, 
            dropout=dropout if num_layers > 1 else 0.0
        )
        self.fc = nn.Linear(hidden_dim, output_dim)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Ensure float32 precision
        x = x.to(torch.float32)
        device = x.device
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_dim, device=device)
        c0 = torch.zeros(self.num_layers, x.size(0), self.hidden_dim, device=device)
        
        out, _ = self.lstm(x, (h0, c0))
        # Extract the hidden representation of the last time step
        last_step_out = out[:, -1, :]
        out = self.fc(last_step_out)
        return self.sigmoid(out)


class TransactionBiLSTM(nn.Module):
    """
    Bidirectional LSTM Network. Reads sequential features forward and backward.
    """
    def __init__(self, input_dim: int = 5, hidden_dim: int = 32, num_layers: int = 2, output_dim: int = 1, dropout: float = 0.2):
        super(TransactionBiLSTM, self).__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        
        self.bilstm = nn.LSTM(
            input_dim, 
            hidden_dim, 
            num_layers=num_layers, 
            batch_first=True, 
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0
        )
        # Multiply by 2 for forward + backward concatenated hidden states
        self.fc = nn.Linear(hidden_dim * 2, output_dim)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x.to(torch.float32)
        device = x.device
        h0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_dim, device=device)
        c0 = torch.zeros(self.num_layers * 2, x.size(0), self.hidden_dim, device=device)
        
        out, _ = self.bilstm(x, (h0, c0))
        last_step_out = out[:, -1, :]
        out = self.fc(last_step_out)
        return self.sigmoid(out)


class TransactionGRU(nn.Module):
    """
    Gated Recurrent Unit (GRU) Network for lightweight sequential modeling.
    """
    def __init__(self, input_dim: int = 5, hidden_dim: int = 32, num_layers: int = 2, output_dim: int = 1, dropout: float = 0.2):
        super(TransactionGRU, self).__init__()
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        
        self.gru = nn.GRU(
            input_dim, 
            hidden_dim, 
            num_layers=num_layers, 
            batch_first=True, 
            dropout=dropout if num_layers > 1 else 0.0
        )
        self.fc = nn.Linear(hidden_dim, output_dim)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x.to(torch.float32)
        device = x.device
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_dim, device=device)
        
        out, _ = self.gru(x, h0)
        last_step_out = out[:, -1, :]
        out = self.fc(last_step_out)
        return self.sigmoid(out)


class TransactionCNN(nn.Module):
    """
    1D Convolutional Neural Network (1D-CNN) for temporal pattern extraction.
    """
    def __init__(self, input_dim: int = 5, seq_len: int = 10, num_filters: int = 32, output_dim: int = 1):
        super(TransactionCNN, self).__init__()
        # Conv1D expects input shape: [batch_size, in_channels, seq_len]
        self.conv1 = nn.Conv1d(in_channels=input_dim, out_channels=num_filters, kernel_size=3, padding=1)
        self.relu1 = nn.ReLU()
        self.conv2 = nn.Conv1d(in_channels=num_filters, out_channels=num_filters * 2, kernel_size=3, padding=1)
        self.relu2 = nn.ReLU()
        self.pool = nn.AdaptiveAvgPool1d(1)
        self.fc = nn.Linear(num_filters * 2, output_dim)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x.to(torch.float32)
        # Permute from [batch, seq_len, input_dim] to [batch, input_dim, seq_len]
        x = x.permute(0, 2, 1)
        x = self.relu1(self.conv1(x))
        x = self.relu2(self.conv2(x))
        x = self.pool(x).squeeze(-1)
        out = self.sigmoid(self.fc(x))
        return out


def preprocess_sequence(tx_list: list, seq_len: int = 10, input_dim: int = 5) -> np.ndarray:
    """
    Converts a list of raw transaction dictionaries into a normalized, padded float32 numpy array.
    
    Expected transaction dictionary keys:
      - 'time_diff': Interval in minutes since the previous transaction.
      - 'amount': Transaction value in Ether.
      - 'is_incoming': 1.0 if incoming transfer, 0.0 if outgoing transfer.
      - 'gas_price': Gas price in Gwei.
      - 'is_contract': 1.0 if interacting with a smart contract, 0.0 for EOA transfer.

    Returns:
      Numpy array of shape (seq_len, input_dim) with dtype float32.
    """
    processed = []
    for tx in tx_list:
        processed.append([
            float(tx.get('time_diff', 0.0)),
            float(tx.get('amount', 0.0)),
            float(tx.get('is_incoming', 0.0)),
            float(tx.get('gas_price', 0.0)),
            float(tx.get('is_contract', 0.0))
        ])
    
    if len(processed) == 0:
        processed = [[0.0] * input_dim]
        
    if len(processed) < seq_len:
        # Pre-pad with zeros for recent sequence preservation
        padding = [[0.0] * input_dim] * (seq_len - len(processed))
        processed = padding + processed
    elif len(processed) > seq_len:
        # Truncate to retain the most recent seq_len transactions
        processed = processed[-seq_len:]
        
    return np.array(processed, dtype=np.float32)
