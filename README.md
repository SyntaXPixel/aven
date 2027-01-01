# aven

**Interface-Agnostic Emergency Traffic Corridor & Transaction Locking Engine**

**aven** coordinates emergency vehicle corridors through signalized urban road
networks by adapting classic DBMS concurrency primitives alongside a compact
on-device ML signal-timing controller.

The core engine (`src/lib/simulation/` + `ml/`) has **zero UI dependencies** and
runs identically in headless Node.js benchmarks and unit tests. The bundled
Next.js + Canvas web application (`src/app/`, `src/components/`) serves strictly
as an interactive **test harness and visualization interface** for inspecting,
dispatching, and benchmarking the engine in real time.

---

## Core Architecture

### 1. Core System Engine (Primary Work)

| File | Responsibility |
| --- | --- |
| `src/lib/simulation/graph.ts` | Procedural Midtown Manhattan directed road graph, off-road landmark anchors, and Binary Min-Heap Dijkstra with excluded nodes and edge congestion penalties. |
| `src/lib/simulation/locks.ts` | `TransactionManager` supporting `SERIALIZABLE` (2-hop sliding locks), `REPEATABLE_READ` (1-hop), and `READ_COMMITTED` (non-blocking conflict logging), wait-for graph DFS deadlock detection, rollback aging, and invariant checks. |
| `src/lib/simulation/signals.ts` | Calm 2-phase (`NS` / `EW`) traffic signal controller with `AMBER` (3.0 s) and `ALL_RED` (1.2 s) clearance intervals, anti-starvation caps, and ETA-gated preemption (`armed` vs `preempting`). |
| `src/lib/simulation/vehicles.ts` | Continuous kinematic vehicle physics, yielding/clearing behavior, baseline toggle (`solutionEnabled`), rerouting on congestion/rollback, and preemption lead-time estimation. |
| `src/lib/simulation/benchmark.ts` | Deterministic paired headless A/B runner comparing **Baseline (No Solution)** vs **aven** over identical seeded traffic and routes. |
| `src/lib/simulation/model/signalPredictor.ts` | Zero-dependency TypeScript forward pass for `aven-SignalMLP-v1` (6 -> 12 tanh -> 1, 97 parameters). |
| `src/lib/simulation/model/signalModelData.ts` | Exported scaler statistics and trained weights (`ml/train_signal_model.py`). |
| `ml/train_signal_model.py` | Offline NumPy trainer generating 3,600 counterfactual horizon rollouts (70/15/15 split, seed 42). |

### 2. Bundled Interactive Test Harness

- `src/lib/simulation/engine.ts` -- Canvas loop, offscreen-cached vector basemap, off-road landmark pins, pan/zoom, and telemetry snapshots.
- `src/app/` & `src/components/` -- Material 3 Expressive control shell with live `aven` / `No Solution` toggle, `Compare A/B` paired benchmark dialog, SQL Transaction Console, and architecture reference tabs.

---

## Tiny ML Model Results (`aven-SignalMLP-v1`)

Evaluated on 540 held-out synthetic counterfactual test states (`ml/evaluation_report.json`):

| Controller | MAE (s) | RMSE (s) | R^2 | Mean Delay (veh-s) |
| --- | --- | --- | --- | --- |
| Oracle (upper bound) | -- | -- | -- | 1260.75 |
| Fixed 15s baseline | 8.563 | 9.544 | -0.4952 | 1345.23 |
| Rule-based linear | 6.211 | 8.260 | -0.1198 | 1294.46 |
| **aven-SignalMLP-v1** | **1.223** | **1.740** | **0.9503** | **1264.39** |

*Limitation:* Trained on synthetic counterfactual fluid-queue rollouts, not field loop-detector telemetry.

---

## Getting Started

```bash
npm ci
npm run dev
```

Open `http://localhost:3000` in your browser.

---

## Verification

```bash
npm test            # Node built-in test runner (graph, locks, signals, ML, benchmark)
npm run typecheck   # Strict TypeScript check
npm run lint        # ESLint
npm run build       # Production Next.js build
```

To retrain the compact MLP offline:

```bash
python3 ml/train_signal_model.py
```

---

## Owner, Authors & Copyright

Copyright (c) 2026-2027 **Ajinkya Ganesh Deore** (`TA30`) — Sole Owner & Copyright Holder.
All rights reserved. See [`LICENSE`](LICENSE) and [`NOTICE.md`](NOTICE.md).

Owner & Collaborators:

- Ajinkya Ganesh Deore (`TA30`) — Owner & Author
- Kartik Rajesh Adkar (`TA01`) — Collaborator
- Shivasai Shankar Ametwar (`TA02`) — Collaborator
- Divesh Ramesh Chawre (`TA22`) — Collaborator
- Pratik Maruti Dalvi (`TA28`) — Collaborator
- Sarvesh Ramesh Jadhav (`TA62`) — Collaborator
