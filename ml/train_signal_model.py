#!/usr/bin/env python3
# Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
# Licensed under the terms in the repository LICENSE file.
"""
Trains a compact 2-layer MLP (6 -> 12 tanh -> 1) that predicts the optimal
green-phase duration (in seconds) for an intersection in aven.

Training data is generated via counterfactual horizon rollouts that minimize
total vehicle-seconds of delay across the active lane and conflicting lanes,
including a fairness penalty against cross-traffic starvation.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

SEED = 42
NUM_SAMPLES = 3600
HORIZON_SEC = 60.0
AMBER_SEC = 2.0
CANDIDATE_GREENS = np.arange(6.0, 29.0, 1.0)  # 6s .. 28s
FEATURE_NAMES = [
    "targetQueue",
    "crossQueueTotal",
    "crossQueueMax",
    "waitAgeSec",
    "isAvenue",
    "arrivalRateProxy",
]


def simulate_delay(
    target_q: float,
    cross_total: float,
    cross_max: float,
    wait_age_sec: float,
    is_avenue: float,
    arrival_rate: float,
    green_sec: float,
) -> float:
    """
    Deterministic fluid-queue counterfactual over HORIZON_SEC evaluating total
    weighted delay for granting `green_sec` to the target approach before
    switching (after AMBER_SEC) to conflicting approaches.
    """
    dt = 0.5
    steps = int(HORIZON_SEC / dt)
    target_service = 0.85 if is_avenue >= 0.5 else 0.48  # veh/sec discharge rate
    cross_service = 0.58  # aggregated conflicting discharge rate
    cross_arrival = max(0.05, 0.14 + 0.018 * cross_total)
    q_t = float(target_q)
    q_c = float(cross_total)
    total_cost = 0.0

    # Slight patience bonus when the target lane has waited a long time.
    urgency_weight = 1.0 + min(wait_age_sec, 45.0) / 90.0

    for step in range(steps):
        t = step * dt
        q_t += arrival_rate * dt
        q_c += cross_arrival * dt

        if t < green_sec:
            q_t = max(0.0, q_t - target_service * dt)
            cross_wait_so_far = wait_age_sec * 0.4 + t
        elif t < green_sec + AMBER_SEC:
            # All-red / amber clearance interval: queues build slightly.
            cross_wait_so_far = wait_age_sec * 0.4 + t
        else:
            q_c = max(0.0, q_c - cross_service * dt)
            cross_wait_so_far = 0.0

        # Non-linear starvation penalty if the worst conflicting lane waits too long.
        starvation_pen = 0.0
        if cross_max > 0 and cross_wait_so_far > 26.0:
            starvation_pen = 0.06 * cross_max * (cross_wait_so_far - 26.0)

        # Penalize holding green open with an empty lane (wasted split).
        empty_waste = 0.45 if (t < green_sec and q_t < 0.15) else 0.0

        total_cost += (urgency_weight * q_t + q_c + starvation_pen + empty_waste) * dt

    return total_cost


def generate_dataset(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generates (X, y_opt_green, baseline_delays_matrix)."""
    X = np.zeros((NUM_SAMPLES, len(FEATURE_NAMES)), dtype=np.float64)
    y = np.zeros(NUM_SAMPLES, dtype=np.float64)
    delay_matrix = np.zeros((NUM_SAMPLES, len(CANDIDATE_GREENS)), dtype=np.float64)

    for i in range(NUM_SAMPLES):
        is_avenue = float(rng.integers(0, 2))
        regime = rng.choice(["light", "moderate", "heavy"], p=[0.35, 0.4, 0.25])
        if regime == "light":
            target_q = float(rng.integers(0, 5))
            cross_total = float(rng.integers(0, 6))
            arrival_rate = float(rng.uniform(0.05, 0.35))
        elif regime == "moderate":
            target_q = float(rng.integers(2, 10))
            cross_total = float(rng.integers(2, 14))
            arrival_rate = float(rng.uniform(0.18, 0.70))
        else:
            target_q = float(rng.integers(5, 18))
            cross_total = float(rng.integers(4, 26))
            arrival_rate = float(rng.uniform(0.35, 1.05))

        if cross_total <= 0:
            cross_max = 0.0
        else:
            cross_max = float(np.clip(rng.uniform(0.4, 0.9) * cross_total, 1.0, cross_total))
        wait_age = float(rng.uniform(0.0, 48.0))

        X[i] = [target_q, cross_total, cross_max, wait_age, is_avenue, arrival_rate]

        for j, g in enumerate(CANDIDATE_GREENS):
            delay_matrix[i, j] = simulate_delay(
                target_q, cross_total, cross_max, wait_age, is_avenue, arrival_rate, float(g)
            )
        y[i] = float(CANDIDATE_GREENS[int(np.argmin(delay_matrix[i]))])

    return X, y, delay_matrix


def eval_green_against_matrix(preds: np.ndarray, delay_matrix: np.ndarray) -> float:
    clipped = np.rint(np.clip(preds, CANDIDATE_GREENS[0], CANDIDATE_GREENS[-1])).astype(int)
    idx = clipped - int(CANDIDATE_GREENS[0])
    return float(np.mean(delay_matrix[np.arange(len(preds)), idx]))


def train_mlp(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    hidden_size: int = 12,
    epochs: int = 900,
    lr: float = 0.02,
    weight_decay: float = 1e-3,
) -> tuple[dict[str, np.ndarray], list[dict[str, float]]]:
    rng = np.random.default_rng(SEED)
    in_dim = X_train.shape[1]

    # Xavier/Glorot initialization for tanh hidden units.
    W1 = rng.normal(0.0, np.sqrt(1.0 / in_dim), size=(in_dim, hidden_size))
    b1 = np.zeros(hidden_size, dtype=np.float64)
    W2 = rng.normal(0.0, np.sqrt(1.0 / hidden_size), size=(hidden_size, 1))
    b2 = np.array([float(np.mean(y_train))], dtype=np.float64)

    params = [W1, b1, W2, b2]
    m = [np.zeros_like(p) for p in params]
    v = [np.zeros_like(p) for p in params]
    beta1, beta2, eps = 0.9, 0.999, 1e-8

    best_val = float("inf")
    best_snapshot = {k: p.copy() for k, p in zip(["W1", "b1", "W2", "b2"], params)}
    history: list[dict[str, float]] = []

    y_tr = y_train[:, None]
    y_v = y_val[:, None]
    n_tr = float(len(X_train))

    for epoch in range(1, epochs + 1):
        # Forward (train)
        z1 = X_train @ W1 + b1
        h1 = np.tanh(z1)
        out = h1 @ W2 + b2
        diff = out - y_tr
        mse = float(np.mean(diff**2))

        # Backprop
        d_out = (2.0 / n_tr) * diff
        gW2 = h1.T @ d_out + 2.0 * weight_decay * W2
        gb2 = np.sum(d_out, axis=0)
        dh1 = d_out @ W2.T
        dz1 = dh1 * (1.0 - h1**2)
        gW1 = X_train.T @ dz1 + 2.0 * weight_decay * W1
        gb1 = np.sum(dz1, axis=0)

        grads = [gW1, gb1, gW2, gb2]
        for idx_p, (p, g) in enumerate(zip(params, grads)):
            m[idx_p] = beta1 * m[idx_p] + (1.0 - beta1) * g
            v[idx_p] = beta2 * v[idx_p] + (1.0 - beta2) * (g**2)
            m_hat = m[idx_p] / (1.0 - beta1**epoch)
            v_hat = v[idx_p] / (1.0 - beta2**epoch)
            p -= lr * m_hat / (np.sqrt(v_hat) + eps)

        # Validation pass
        vh1 = np.tanh(X_val @ W1 + b1)
        vout = vh1 @ W2 + b2
        val_mse = float(np.mean((vout - y_v) ** 2))

        if val_mse < best_val:
            best_val = val_mse
            best_snapshot = {
                "W1": W1.copy(),
                "b1": b1.copy(),
                "W2": W2.copy(),
                "b2": b2.copy(),
            }

        if epoch in {1, 50, 150, 300, 500, 700, epochs}:
            history.append(
                {
                    "epoch": float(epoch),
                    "train_mae": float(np.mean(np.abs(diff))),
                    "train_rmse": float(np.sqrt(mse)),
                    "val_rmse": float(np.sqrt(val_mse)),
                }
            )

    return best_snapshot, history


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    ml_dir = root / "ml"
    model_out = root / "src" / "lib" / "simulation" / "model" / "signal_model.json"
    report_out = ml_dir / "evaluation_report.json"
    model_out.parent.mkdir(parents=True, exist_ok=True)
    ml_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(SEED)
    X, y, delay_matrix = generate_dataset(rng)

    perm = rng.permutation(NUM_SAMPLES)
    X, y, delay_matrix = X[perm], y[perm], delay_matrix[perm]

    n_train = int(0.70 * NUM_SAMPLES)
    n_val = int(0.85 * NUM_SAMPLES)

    X_train_raw, y_train = X[:n_train], y[:n_train]
    X_val_raw, y_val = X[n_train:n_val], y[n_train:n_val]
    X_test_raw, y_test = X[n_val:], y[n_val:]
    delay_test = delay_matrix[n_val:]

    # Standardize strictly using training split statistics (no leakage).
    mean = X_train_raw.mean(axis=0)
    std = np.where(X_train_raw.std(axis=0) < 1e-6, 1.0, X_train_raw.std(axis=0))

    X_train = (X_train_raw - mean) / std
    X_val = (X_val_raw - mean) / std
    X_test = (X_test_raw - mean) / std

    weights, history = train_mlp(X_train, y_train, X_val, y_val)

    # Test evaluation
    test_h = np.tanh(X_test @ weights["W1"] + weights["b1"])
    mlp_preds = np.clip((test_h @ weights["W2"] + weights["b2"]).ravel(), 6.0, 28.0)

    fixed_preds = np.full_like(y_test, 15.0)
    rule_preds = np.clip(10.0 + 2.5 * X_test_raw[:, 0], 6.0, 28.0)

    def metrics(preds: np.ndarray) -> dict[str, float]:
        err = preds - y_test
        mae = float(np.mean(np.abs(err)))
        rmse = float(np.sqrt(np.mean(err**2)))
        ss_res = float(np.sum(err**2))
        ss_tot = float(np.sum((y_test - y_test.mean()) ** 2))
        r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
        avg_delay = eval_green_against_matrix(preds, delay_test)
        return {
            "mae_sec": round(mae, 3),
            "rmse_sec": round(rmse, 3),
            "r2": round(r2, 4),
            "mean_cumulative_delay_veh_sec": round(avg_delay, 2),
        }

    oracle_delay = float(np.mean(np.min(delay_test, axis=1)))
    fixed_metrics = metrics(fixed_preds)
    rule_metrics = metrics(rule_preds)
    mlp_metrics = metrics(mlp_preds)

    delay_gain_vs_rule_pct = round(
        (rule_metrics["mean_cumulative_delay_veh_sec"] - mlp_metrics["mean_cumulative_delay_veh_sec"])
        / rule_metrics["mean_cumulative_delay_veh_sec"]
        * 100.0,
        2,
    )
    delay_gain_vs_fixed_pct = round(
        (fixed_metrics["mean_cumulative_delay_veh_sec"] - mlp_metrics["mean_cumulative_delay_veh_sec"])
        / fixed_metrics["mean_cumulative_delay_veh_sec"]
        * 100.0,
        2,
    )

    param_count = int(
        weights["W1"].size + weights["b1"].size + weights["W2"].size + weights["b2"].size
    )

    artifact = {
        "modelName": "aven-SignalMLP-v1",
        "architecture": "MLP 6 -> 12 (tanh) -> 1 (linear, clamped 6-28s)",
        "parameterCount": param_count,
        "seed": SEED,
        "trainingSamples": n_train,
        "validationSamples": n_val - n_train,
        "testSamples": NUM_SAMPLES - n_val,
        "featureNames": FEATURE_NAMES,
        "scaler": {
            "mean": [round(float(x), 6) for x in mean],
            "std": [round(float(x), 6) for x in std],
        },
        "weights": {
            "W1": [[round(float(v), 6) for v in row] for row in weights["W1"]],
            "b1": [round(float(v), 6) for v in weights["b1"]],
            "W2": [round(float(v), 6) for v in weights["W2"].ravel()],
            "b2": round(float(weights["b2"][0]), 6),
        },
        "metrics": {
            "oracle_delay_veh_sec": round(oracle_delay, 2),
            "fixed_15s": fixed_metrics,
            "rule_based": rule_metrics,
            "ml_adaptive": mlp_metrics,
            "delay_reduction_vs_rule_pct": delay_gain_vs_rule_pct,
            "delay_reduction_vs_fixed_pct": delay_gain_vs_fixed_pct,
        },
    }

    report = {
        **{k: v for k, v in artifact.items() if k not in {"weights", "scaler"}},
        "trainingHistory": history,
    }

    model_ts_out = root / "src" / "lib" / "simulation" / "model" / "signalModelData.ts"
    ts_payload = (
        "// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.\n"
        "// Auto-generated by ml/train_signal_model.py — do not edit by hand.\n\n"
        "export interface SignalModelArtifact {\n"
        "  readonly modelName: string;\n"
        "  readonly architecture: string;\n"
        "  readonly parameterCount: number;\n"
        "  readonly seed: number;\n"
        "  readonly trainingSamples: number;\n"
        "  readonly validationSamples: number;\n"
        "  readonly testSamples: number;\n"
        "  readonly featureNames: readonly string[];\n"
        "  readonly scaler: {\n"
        "    readonly mean: readonly number[];\n"
        "    readonly std: readonly number[];\n"
        "  };\n"
        "  readonly weights: {\n"
        "    readonly W1: readonly (readonly number[])[];\n"
        "    readonly b1: readonly number[];\n"
        "    readonly W2: readonly number[];\n"
        "    readonly b2: number;\n"
        "  };\n"
        "}\n\n"
        f"export const SIGNAL_MODEL_ARTIFACT: SignalModelArtifact = {json.dumps({k: v for k, v in artifact.items() if k != 'metrics'}, indent=2)};\n"
    )
    model_out.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    model_ts_out.write_text(ts_payload, encoding="utf-8")
    report_out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(f"Saved model to {model_out} ({model_out.stat().st_size} bytes, {param_count} params)")
    print(f"Saved TS module to {model_ts_out}")
    print(f"Saved report to {report_out}")
    print(json.dumps(report["metrics"], indent=2))


if __name__ == "__main__":
    main()
