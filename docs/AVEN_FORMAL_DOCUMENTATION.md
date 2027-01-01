# aven — Formal Architecture & System Documentation

**Title:** `aven` — Emergency Traffic Corridor & Transaction Locking Engine
**Category:** Literary Work — Computer Software (Section 2(o), Copyright Act, 1957)
**Repository:** `https://github.com/SyntaXPixel/aven`

---

## 1. Design Boundary: Core Engine vs Test Harness

`aven` separates the core scheduling system from its browser UI:

- **Core Engine (primary copyrighted software, zero UI dependency):**
  `src/lib/simulation/{graph,locks,signals,vehicles,benchmark}.ts`,
  `src/lib/simulation/model/{signalPredictor,signalModelData,signal_model.json}`,
  and `ml/train_signal_model.py`.
- **Interactive Test Harness (same repository, visual verification only):**
  `src/lib/simulation/engine.ts`, `src/app/`, and `src/components/`.

All core algorithms execute headlessly via Node.js (`npm test`) and Python
(`ml/train_signal_model.py`).

---

## 2. Core Subsystems

1. **Graph & Routing (`src/lib/simulation/graph.ts`)**
   Procedural Midtown Manhattan road graph (`1480x960`), 7 avenues, 6 crosstown
   streets, diagonal Broadway, 18 off-road landmarks (`pinOffsetX`/`pinOffsetY`),
   and Binary Min-Heap Dijkstra with excluded nodes and edge queue penalties.
2. **Transaction Locking (`src/lib/simulation/locks.ts`)**
   `SERIALIZABLE` (2-hop sliding window + DFS wait-for cycle detection),
   `REPEATABLE_READ` (1-hop), and `READ_COMMITTED` (non-blocking conflict
   anomalies). Includes rollback aging and `verifyInvariants()`.
3. **Calm 2-Phase Signal Controller (`src/lib/simulation/signals.ts`)**
   Opposing `NS`/`EW` phases (10-24 s calm bounds), `AMBER` (3.0 s), and
   `ALL_RED` (1.2 s) clearance intervals. ETA-gated preemption holds `armed`
   until `etaSec <= leadTimeSec` before activating `OVERRIDE_GREEN`.
4. **Vehicle Physics & Preemption (`src/lib/simulation/vehicles.ts`)**
   Continuous kinematics, civilian yielding, rollback-safe rerouting, seeded
   RNG support, and a `solutionEnabled` toggle to compare against a fixed 16 s
   no-preemption baseline.
5. **Paired A/B Benchmark (`src/lib/simulation/benchmark.ts`)**
   Deterministic 20 Hz paired simulations comparing `Baseline` vs `aven` over
   identical traffic (seed `2027`).
6. **Compact ML Controller (`ml/train_signal_model.py` -> `signalPredictor.ts`)**
   `6 -> 12 (tanh) -> 1` MLP (97 parameters) trained on 3,600 synthetic
   counterfactual horizon rollouts.

---

## 3. Evaluation Summary

### Held-Out Test Split (`ml/evaluation_report.json`, 540 unseen states)

| Controller | MAE (s) | RMSE (s) | R^2 | Mean Delay (veh-s) |
| --- | --- | --- | --- | --- |
| Oracle | -- | -- | -- | 1260.75 |
| Fixed 15 s | 8.563 | 9.544 | -0.4952 | 1345.23 |
| Rule Baseline | 6.211 | 8.260 | -0.1198 | 1294.46 |
| **aven-SignalMLP-v1** | **1.223** | **1.740** | **0.9503** | **1264.39** |

*Limitation:* Synthetic fluid-queue rollouts, not real-world loop-detector data.

### Deterministic Paired A/B Corridor Benchmarks (seed `2027`)

| Route | Unit | Baseline | aven | Speedup |
| --- | --- | --- | --- | --- |
| Mount Sinai West -> NYU Langone (3.39 km) | Ambulance | 108.7s (6 stops) | 15.7s (0 stops) | 85.6% |
| Times Square -> Union Square (1.71 km) | Fire | 16.6s (1 stop) | 8.4s (0 stops) | 49.4% |
| Chelsea Market -> Grand Central (3.33 km) | Police | 109.5s (6 stops) | 14.4s (0 stops) | 86.8% |

---

## 4. Authors (ZCOER, Pune — Dept. of AIML)

- Ajinkya Ganesh Deore (`TA30`)
- Shivasai Shankar Ametwar (`TA02`)
- Pratik Maruti Dalvi (`TA28`)
- Sarvesh Ramesh Jadhav (`TA62`)
- Kartik Rajesh Adkar (`TA01`)
- Divesh Ramesh Chawre (`TA22`)

*(Contact details are intentionally omitted from public documentation.)*
