# aven — Individual Viva Guide (CIE-II Activity 3: 8 Marks)

Use this guide so every member can clearly explain the project, the copyright
filing process, and the real-world legal distinction between Copyright and
Patents.

---

## 1. Quick Elevator Pitch

> "**aven** is an interface-agnostic traffic corridor scheduling engine that
> applies DBMS concurrency primitives — row locks, wait-for deadlock detection,
> rollback aging, and isolation levels — to calm 2-phase urban signals, paired
> with a 97-parameter MLP green-time predictor. The bundled web app is simply a
> live test harness to visualize and benchmark the engine."

---

## 2. Expected Viva Questions & Crisp Answers

### Q1. What does Copyright protect — and does it protect our idea?
- **Answer:** No. Copyright protects **original expression** (our written source
  code and technical documentation), **not the underlying idea** or abstract
  algorithm. Someone can re-implement the same concept in their own code without
  infringing copyright. Protecting a functional technical method requires a
  **Patent** (Activity 5), which in India must also satisfy Section 3(k)
  (cannot claim pure software / computer programme *per se*).

### Q2. Why did we deposit the 8 core files instead of CSS/UI boilerplate?
- **Answer:** Per the Copyright Office rule, when source code exceeds 20 pages
  we submit the **first 10 and last 10 unredacted pages**. Putting the 8 core
  headless engine and ML files (`2,884` lines) in the deposit ensures the
  submitted pages document the core scheduling, locking, and ML logic rather
  than layout styling.

### Q3. Why aren't Next.js, React, Tailwind, or fonts claimed?
- **Answer:** They are third-party open-source packages (MIT / Apache-2.0 /
  OFL-1.1), documented and explicitly excluded in `NOTICE.md`. You can only
  claim copyright over original code you authored.

### Q4. How does aven prevent chaotic signal flickering?
- **Answer:** Signals use realistic **2-phase (`NS` / `EW`)** operation with
  calm 10-24 s green bounds, mandatory **3.0 s `AMBER`** and **1.2 s `ALL_RED`**
  clearance intervals, and **ETA-gated preemption**: a locked intersection stays
  `armed` until `etaSec <= leadTimeSec`, only then forcing `OVERRIDE_GREEN`.

### Q5. How does deadlock resolution work?
- **Answer:** Under `SERIALIZABLE`, each unit holds a 2-hop sliding corridor
  lock. If unit A waits for unit B's lock while B waits for A's, DFS detects the
  cycle in the wait-for graph, rolls back the lowest effective-priority victim
  (using rollback aging `priority + min(rollbacks * 2, 4)` to prevent
  starvation), and reroutes via min-heap Dijkstra excluding the contended node.

### Q6. Is the ML model real, and what are its limitations?
- **Answer:** Yes — `aven-SignalMLP-v1` is a `6 -> 12 (tanh) -> 1` MLP
  (97 parameters) trained offline in NumPy (`ml/train_signal_model.py`, seed 42)
  on 3,600 counterfactual 60 s rollouts. On 540 held-out test states, it achieves
  **MAE 1.223 s**, **RMSE 1.740 s**, **R^2 0.9503**, and mean delay
  **1264.39 veh-s** (-2.32% vs rule-based, -6.01% vs fixed 15 s).
  *Limitation:* Trained on synthetic fluid-queue data, not real road sensors.

### Q7. How much faster is aven vs No Solution?
- **Answer:** Using deterministic paired headless runs (`benchmark.ts`, seed
  2027) on identical Midtown traffic:
  - Mt Sinai West -> NYU Langone (3.39 km, ambulance): **108.7s -> 15.7s** (85.6% faster, 6 -> 0 stops)
  - Times Square -> Union Square (1.71 km, fire): **16.6s -> 8.4s** (49.4% faster, 1 -> 0 stops)
  - Chelsea Market -> Grand Central (3.33 km, police): **109.5s -> 14.4s** (86.8% faster, 6 -> 0 stops)

### Q8. What documents must we submit for CIE-II Activity 3?
- **Answer:** Actual online filing on `copyright.gov.in` (Form XIV, Statement of
  Particulars, Statement of Further Particulars, source code deposit, signed
  declarations/NOC, department approval, fee payment). Mandatory proof:
  **official Diary Number**, **filing acknowledgement**, **fee receipt**, and
  **submitted Form XIV copy**. A 30-day objection window follows; final grant is
  not required for CIE-II completion.
