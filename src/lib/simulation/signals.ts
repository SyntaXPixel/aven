// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

import { CITY_EDGES, EDGE_MAP, INTERSECTION_NODES, getEdgeByNodes } from './graph.ts';
import type { TransactionManager } from './locks.ts';
import { predictOptimalGreenMs } from './model/signalPredictor.ts';

export type SignalPhase = 'GREEN' | 'AMBER' | 'ALL_RED' | 'OVERRIDE_GREEN';
export type SignalAxis = 'NS' | 'EW';
export type SignalControllerMode = 'ml' | 'rule' | 'fixed';
export type PreemptionStage = 'none' | 'armed' | 'preempting';

export interface PreemptionDecision {
  intersectionId: string;
  txId: string;
  unitId: string;
  incomingEdgeId: string;
  distanceMeters: number;
  etaSec: number;
  queueAhead: number;
  crossQueue: number;
  leadTimeSec: number;
  stage: PreemptionStage;
}

export interface SignalState {
  intersectionId: string;
  activeAxis: SignalAxis;
  activeIncomingEdgeIds: string[]; // Both opposing edges on activeAxis (or single override edge)
  state: SignalPhase;
  timerRemainingMs: number;
  currentGreenDurationMs: number;
  incomingEdges: string[];
  nsEdges: string[];
  ewEdges: string[];
  axisWaitMs: Record<SignalAxis, number>;
  smoothedArrivalRate: Record<string, number>;
  prevEdgeQueue: Record<string, number>;
  preemption: PreemptionDecision | null;
  lastDecisionReason: string;
}

export interface SignalMetrics {
  mode: SignalControllerMode;
  decisionsMade: number;
  lastPredictedGreenMs: number;
  avgGreenDurationMs: number;
  starvationSaves: number;
  armedCount: number;
  preemptingCount: number;
}

// Calm, realistic Manhattan 2-phase timings (opposing directions run together).
export const CALM_MIN_GREEN_MS = 10000;
export const CALM_MAX_GREEN_MS = 24000;
export const AMBER_INTERVAL_MS = 3000;
export const ALL_RED_INTERVAL_MS = 1200;
export const FIXED_CYCLE_GREEN_MS = 16000;

function classifyEdgeAxis(edgeId: string): SignalAxis {
  const edge = EDGE_MAP.get(edgeId);
  if (!edge) return 'NS';
  // Roughly horizontal (cos larger than sin) -> EW; vertical or Broadway diagonal -> NS.
  return Math.abs(Math.cos(edge.angle)) > Math.abs(Math.sin(edge.angle)) ? 'EW' : 'NS';
}

export function isEdgeGreenForSignal(signal: SignalState, edgeId: string): boolean {
  if (signal.state !== 'GREEN' && signal.state !== 'OVERRIDE_GREEN') return false;
  return signal.activeIncomingEdgeIds.includes(edgeId);
}

export function isEdgeAmberForSignal(signal: SignalState, edgeId: string): boolean {
  if (signal.state !== 'AMBER') return false;
  return signal.activeIncomingEdgeIds.includes(edgeId);
}

/**
 * Realistic 2-phase urban traffic-signal controller:
 *  - Opposing directions (`NS` together or `EW` together) receive GREEN simultaneously
 *  - Safe progression: GREEN (10s–24s) -> AMBER (3.0s) -> ALL_RED (1.2s) -> opposite axis
 *  - Supports `ml` (aven-SignalMLP-v1), `rule` (linear queue), and `fixed` (16s baseline, no preemption)
 */
export class SignalManager {
  signals = new Map<string, SignalState>();
  mode: SignalControllerMode = 'ml';
  baseGreenMs = 10000;
  queueWeightMs = 1800;
  maxRedWaitMs = 34000;

  private decisionsMade = 0;
  private totalGreenAssignedMs = 0;
  private lastPredictedGreenMs = 14000;
  private starvationSaves = 0;
  private armedCount = 0;
  private preemptingCount = 0;

  constructor() {
    this.initializeSignals();
  }

  setMode(mode: SignalControllerMode): void {
    this.mode = mode;
  }

  getMetrics(): SignalMetrics {
    return {
      mode: this.mode,
      decisionsMade: this.decisionsMade,
      lastPredictedGreenMs: this.lastPredictedGreenMs,
      avgGreenDurationMs:
        this.decisionsMade > 0 ? Math.round(this.totalGreenAssignedMs / this.decisionsMade) : 0,
      starvationSaves: this.starvationSaves,
      armedCount: this.armedCount,
      preemptingCount: this.preemptingCount,
    };
  }

  reset(): void {
    this.signals.clear();
    this.decisionsMade = 0;
    this.totalGreenAssignedMs = 0;
    this.lastPredictedGreenMs = 14000;
    this.starvationSaves = 0;
    this.armedCount = 0;
    this.preemptingCount = 0;
    this.initializeSignals();
  }

  private initializeSignals(): void {
    let idx = 0;
    for (const node of INTERSECTION_NODES) {
      const incoming = CITY_EDGES.filter((edge) => edge.to === node.id).map((edge) => edge.id);
      if (incoming.length === 0) continue;

      const nsEdges = incoming.filter((id) => classifyEdgeAxis(id) === 'NS');
      const ewEdges = incoming.filter((id) => classifyEdgeAxis(id) === 'EW');

      const smoothedArrivalRate: Record<string, number> = {};
      const prevEdgeQueue: Record<string, number> = {};
      for (const edgeId of incoming) {
        smoothedArrivalRate[edgeId] = 0.18;
        prevEdgeQueue[edgeId] = 0;
      }

      // Gentle Manhattan green-wave stagger across avenues and streets.
      const startAxis: SignalAxis = idx % 2 === 0 ? 'NS' : 'EW';
      const activeList = startAxis === 'NS' ? nsEdges : ewEdges;
      const offsetRemaining = 4000 + ((idx * 2900) % 12000);
      idx++;

      this.signals.set(node.id, {
        intersectionId: node.id,
        activeAxis: startAxis,
        activeIncomingEdgeIds: activeList.length > 0 ? activeList : incoming,
        state: 'GREEN',
        timerRemainingMs: offsetRemaining,
        currentGreenDurationMs: FIXED_CYCLE_GREEN_MS,
        incomingEdges: incoming,
        nsEdges,
        ewEdges,
        axisWaitMs: { NS: 0, EW: 0 },
        smoothedArrivalRate,
        prevEdgeQueue,
        preemption: null,
        lastDecisionReason: `Steady 2-phase (${startAxis} open)`,
      });
    }
  }

  private computeAxisGreenMs(
    signal: SignalState,
    axis: SignalAxis,
    edgeQueues: Record<string, number>,
  ): { durationMs: number; reason: string } {
    const activeEdges = axis === 'NS' ? signal.nsEdges : signal.ewEdges;
    const crossEdges = axis === 'NS' ? signal.ewEdges : signal.nsEdges;

    const targetQueue = activeEdges.reduce((sum, id) => sum + (edgeQueues[id] ?? 0), 0);
    let crossQueueTotal = 0;
    let crossQueueMax = 0;
    for (const id of crossEdges) {
      const q = edgeQueues[id] ?? 0;
      crossQueueTotal += q;
      if (q > crossQueueMax) crossQueueMax = q;
    }

    if (this.mode === 'fixed') {
      this.decisionsMade++;
      this.totalGreenAssignedMs += FIXED_CYCLE_GREEN_MS;
      this.lastPredictedGreenMs = FIXED_CYCLE_GREEN_MS;
      return {
        durationMs: FIXED_CYCLE_GREEN_MS,
        reason: `Fixed 2-phase ${axis} (${FIXED_CYCLE_GREEN_MS / 1000}s, no adaptation)`,
      };
    }

    const waitAgeSec = signal.axisWaitMs[axis] / 1000;
    const arrivalRateProxy =
      activeEdges.length > 0
        ? activeEdges.reduce((sum, id) => sum + (signal.smoothedArrivalRate[id] ?? 0.18), 0) /
          activeEdges.length
        : 0.18;

    let durationMs: number;
    let reason: string;
    if (this.mode === 'ml') {
      const rawMs = predictOptimalGreenMs({
        targetQueue,
        crossQueueTotal,
        crossQueueMax,
        waitAgeSec,
        isAvenue: axis === 'NS' ? 1 : 0,
        arrivalRateProxy,
      });
      durationMs = Math.min(CALM_MAX_GREEN_MS, Math.max(CALM_MIN_GREEN_MS, rawMs));
      reason = `ML ${axis} ${(durationMs / 1000).toFixed(0)}s (Q=${targetQueue}, Cross=${crossQueueTotal})`;
    } else {
      durationMs = Math.min(
        CALM_MAX_GREEN_MS,
        Math.max(CALM_MIN_GREEN_MS, this.baseGreenMs + targetQueue * this.queueWeightMs),
      );
      reason = `Rule ${axis} ${(durationMs / 1000).toFixed(0)}s (10 + 1.8 x ${targetQueue})`;
    }

    this.decisionsMade++;
    this.totalGreenAssignedMs += durationMs;
    this.lastPredictedGreenMs = durationMs;
    return { durationMs, reason };
  }

  private switchAxis(signal: SignalState, edgeQueues: Record<string, number>): void {
    const opposite: SignalAxis = signal.activeAxis === 'NS' ? 'EW' : 'NS';
    const nextAxis =
      (opposite === 'NS' && signal.nsEdges.length === 0)
        ? 'EW'
        : (opposite === 'EW' && signal.ewEdges.length === 0)
          ? 'NS'
          : opposite;

    const { durationMs, reason } = this.computeAxisGreenMs(signal, nextAxis, edgeQueues);
    signal.activeAxis = nextAxis;
    signal.activeIncomingEdgeIds = nextAxis === 'NS' ? signal.nsEdges : signal.ewEdges;
    signal.state = 'GREEN';
    signal.currentGreenDurationMs = durationMs;
    signal.timerRemainingMs = durationMs;
    signal.axisWaitMs[nextAxis] = 0;
    signal.lastDecisionReason = reason;
  }

  tick(
    deltaTimeMs: number,
    edgeQueues: Record<string, number>,
    transactionManager: TransactionManager,
    preemptionMap?: ReadonlyMap<string, PreemptionDecision>,
  ): void {
    const dtSec = Math.max(deltaTimeMs / 1000, 0.001);
    const decay = Math.exp(-dtSec / 12.0);
    let armed = 0;
    let preempting = 0;

    for (const [intersectionId, signal] of this.signals) {
      for (const edgeId of signal.incomingEdges) {
        const currentQ = edgeQueues[edgeId] ?? 0;
        const prevQ = signal.prevEdgeQueue[edgeId] ?? 0;
        const arrivals = Math.max(0, currentQ - prevQ);
        signal.smoothedArrivalRate[edgeId] = Math.min(
          2.0,
          (signal.smoothedArrivalRate[edgeId] ?? 0.18) * decay + arrivals / 12.0,
        );
        signal.prevEdgeQueue[edgeId] = currentQ;
      }

      const nsQueue = signal.nsEdges.reduce((s, id) => s + (edgeQueues[id] ?? 0), 0);
      const ewQueue = signal.ewEdges.reduce((s, id) => s + (edgeQueues[id] ?? 0), 0);
      if (nsQueue > 0 && !(signal.activeAxis === 'NS' && (signal.state === 'GREEN' || signal.state === 'OVERRIDE_GREEN'))) {
        signal.axisWaitMs.NS += deltaTimeMs;
      } else {
        signal.axisWaitMs.NS = 0;
      }
      if (ewQueue > 0 && !(signal.activeAxis === 'EW' && (signal.state === 'GREEN' || signal.state === 'OVERRIDE_GREEN'))) {
        signal.axisWaitMs.EW += deltaTimeMs;
      } else {
        signal.axisWaitMs.EW = 0;
      }

      let decision: PreemptionDecision | null = null;
      if (this.mode !== 'fixed') {
        decision = preemptionMap?.get(intersectionId) ?? null;
        if (!decision && !preemptionMap) {
          const lockingTxId = transactionManager.locks.get(intersectionId);
          if (lockingTxId) {
            const tx = transactionManager.activeTransactions.get(lockingTxId);
            if (tx) {
              const searchStart = Math.max(0, tx.currentPathIndex);
              let nodeIndex = tx.route.indexOf(intersectionId, searchStart);
              if (nodeIndex <= 0) nodeIndex = tx.route.indexOf(intersectionId);
              if (nodeIndex > 0) {
                const activeEdge = getEdgeByNodes(tx.route[nodeIndex - 1], intersectionId);
                if (activeEdge) {
                  decision = {
                    intersectionId,
                    txId: lockingTxId,
                    unitId: tx.unitId,
                    incomingEdgeId: activeEdge.id,
                    distanceMeters: 0,
                    etaSec: 0,
                    queueAhead: edgeQueues[activeEdge.id] ?? 0,
                    crossQueue: 0,
                    leadTimeSec: 3.5,
                    stage: 'preempting',
                  };
                }
              }
            }
          }
        }
      }

      signal.preemption = decision;

      if (decision?.stage === 'preempting') {
        preempting++;
        const axis = classifyEdgeAxis(decision.incomingEdgeId);
        const wasOverride =
          signal.state === 'OVERRIDE_GREEN' &&
          signal.activeIncomingEdgeIds.includes(decision.incomingEdgeId);
        if (!wasOverride && preemptionMap) {
          transactionManager.addLog(
            `[BEFORE UPDATE TRIGGER] ${decision.unitId} @ ${intersectionId}: ETA=${decision.etaSec.toFixed(1)}s <= lead=${decision.leadTimeSec.toFixed(1)}s (flush Q=${decision.queueAhead}, cross Q=${decision.crossQueue}) -> OVERRIDE_GREEN (${axis}).`,
            'info',
            'trigger',
          );
        }
        signal.activeAxis = axis;
        signal.activeIncomingEdgeIds = [decision.incomingEdgeId];
        signal.state = 'OVERRIDE_GREEN';
        signal.timerRemainingMs = Number.POSITIVE_INFINITY;
        signal.axisWaitMs[axis] = 0;
        signal.lastDecisionReason = `Preempting (${decision.unitId}): ETA ${decision.etaSec.toFixed(1)}s <= lead ${decision.leadTimeSec.toFixed(1)}s`;
        continue;
      }

      if (decision?.stage === 'armed') {
        armed++;
      }

      if (signal.state === 'OVERRIDE_GREEN') {
        signal.state = 'ALL_RED';
        signal.timerRemainingMs = ALL_RED_INTERVAL_MS;
        signal.lastDecisionReason = 'Safety clearance (all-red 1.2s)';
        continue;
      }

      signal.timerRemainingMs -= deltaTimeMs;

      if (signal.timerRemainingMs <= 0) {
        if (signal.state === 'GREEN') {
          signal.state = 'AMBER';
          signal.timerRemainingMs = AMBER_INTERVAL_MS;
          signal.lastDecisionReason = `Amber clearance (${signal.activeAxis}, 3.0s)`;
        } else if (signal.state === 'AMBER') {
          signal.state = 'ALL_RED';
          signal.timerRemainingMs = ALL_RED_INTERVAL_MS;
          signal.lastDecisionReason = 'All-red safety interval (1.2s)';
        } else {
          this.switchAxis(signal, edgeQueues);
        }
      }
    }

    this.armedCount = armed;
    this.preemptingCount = preempting;
  }
}
