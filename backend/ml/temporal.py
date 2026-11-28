"""
Temporal deep-learning classifiers for satellite image time series (PyTorch).
  TempCNN : 1-D convolutions over time (Pelletier et al., 2019)
  LSTM    : bidirectional LSTM over the 8-day periods
Input (B, T, F) normalised sequences -> class logits.
"""
import copy

import numpy as np
import torch
import torch.nn as nn


class TempCNN(nn.Module):
    def __init__(self, n_features, n_periods, n_classes, filters=64, kernel=5, dropout=0.3):
        super().__init__()
        layers, ch = [], n_features
        for _ in range(3):
            layers += [nn.Conv1d(ch, filters, kernel, padding=kernel // 2), nn.BatchNorm1d(filters), nn.ReLU(), nn.Dropout(dropout)]
            ch = filters
        self.conv = nn.Sequential(*layers)
        self.head = nn.Sequential(nn.Flatten(), nn.Linear(filters * n_periods, 256), nn.BatchNorm1d(256),
                                  nn.ReLU(), nn.Dropout(dropout), nn.Linear(256, n_classes))

    def forward(self, x):
        return self.head(self.conv(x.transpose(1, 2)))


class LSTMClassifier(nn.Module):
    def __init__(self, n_features, n_periods, n_classes, hidden=64, dropout=0.3):
        super().__init__()
        self.lstm = nn.LSTM(n_features, hidden, num_layers=2, batch_first=True, bidirectional=True, dropout=dropout)
        self.head = nn.Sequential(nn.Dropout(dropout), nn.Linear(hidden * 4, n_classes))

    def forward(self, x):
        out, _ = self.lstm(x)
        feats = torch.cat([out.mean(1), out[:, -1]], dim=1)
        return self.head(feats)


ARCHS = {"tempcnn": TempCNN, "lstm": LSTMClassifier}


def train(arch, Xtr, ytr, Xva, yva, n_classes, epochs=60, batch_size=64, lr=1e-3, patience=10, seed=42):
    torch.manual_seed(seed)
    np.random.seed(seed)
    net = ARCHS[arch](Xtr.shape[2], Xtr.shape[1], n_classes)
    counts = np.bincount(ytr, minlength=n_classes).astype(np.float32)
    weights = torch.tensor(counts.sum() / np.maximum(counts, 1) / n_classes, dtype=torch.float32)
    loss_fn = nn.CrossEntropyLoss(weight=weights)
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-4)
    xt, yt = torch.from_numpy(Xtr), torch.from_numpy(ytr.astype(np.int64))
    xv, yv = torch.from_numpy(Xva), torch.from_numpy(yva.astype(np.int64))
    best, best_state, wait = 1e9, None, 0
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(len(xt))
        for s in range(0, len(xt), batch_size):
            idx = perm[s:s + batch_size]
            if len(idx) < 2:
                continue
            opt.zero_grad()
            loss = loss_fn(net(xt[idx]), yt[idx])
            loss.backward()
            opt.step()
        net.eval()
        with torch.no_grad():
            vl = loss_fn(net(xv), yv).item() if len(xv) else 0.0
        if vl < best - 1e-4:
            best, best_state, wait = vl, copy.deepcopy(net.state_dict()), 0
        else:
            wait += 1
            if wait >= patience:
                break
    if best_state is not None:
        net.load_state_dict(best_state)
    net.eval()
    return net


@torch.no_grad()
def predict_proba(net, X, batch=4096):
    out = []
    for s in range(0, len(X), batch):
        out.append(torch.softmax(net(torch.from_numpy(X[s:s + batch])), dim=1).numpy())
    return np.concatenate(out) if out else np.zeros((0, 1), dtype=np.float32)


def build(arch, n_features, n_periods, n_classes, state_dict):
    net = ARCHS[arch](n_features, n_periods, n_classes)
    net.load_state_dict(state_dict)
    net.eval()
    return net
