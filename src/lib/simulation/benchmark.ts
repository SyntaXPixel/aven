// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

import { CITY_EDGES, findShortestPath, getNodeDisplayName, getPathDistance } from './graph.ts';
import type { EmergencyUnitType } from './locks.ts';
import { TransactionManager } from './locks.ts';
import { SignalManager } from './signals.ts';
import { VehicleManager } from './vehicles.ts';

export interface SingleRunResult {
  travelTimeSec: number;
  stoppedSec: number;
  redLightStops: number;
  completed: boolean;
}

export interface ComparisonReport {
  startName: string;
  endName: string;
  distanceKm: number;
  unitType: EmergencyUnitType;
  baseline: SingleRunResult; // No Solution (fixed 20s cycle, no preemption, no yielding)
  aven: SingleRunResult; // With aven (ML adaptive + ETA preemption + yielding + locks)
  timeSavedSec: number;
  speedupPercent: number;
}

function createSeededRng(seed: number): () => number {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function runScenario(
  startId: string,
  endId: string,
  unitType: EmergencyUnitType,
  withSolution: boolean,
  seed: number,
): SingleRunResult {
  const tm = new TransactionManager();
  const sm = new SignalManager();
  const vm = new VehicleManager();
  vm.setRng(createSeededRng(seed));
  vm.solutionEnabled = withSolution;
  vm.spawnRatePerSec = 1.6;
  vm.maxCivilians = 70;
  sm.setMode(withSolution ? 'ml' : 'fixed');

  // Pre-warm identical civilian traffic so both runs face the exact same intersection congestion.
  for (let i = 0; i < 36; i++) {
    vm.spawnCivilian();
  }
  const dtMs = 50; // 20 Hz deterministic simulation step
  for (let warmup = 0; warmup < 140; warmup++) {
    const q: Record<string, number> = {};
    for (const e of CITY_EDGES) q[e.id] = 0;
    for (const v of vm.vehicles) {
      if (v.state === 'queuing') q[v.currentEdgeId] = (q[v.currentEdgeId] ?? 0) + 1;
    }
    sm.tick(dtMs, q, tm);
    vm.tick(dtMs, tm, sm.signals);
  }

  const unitId = vm.dispatchEmergency(unitType, startId, endId, tm);
  if (!unitId) {
    return { travelTimeSec: 0, stoppedSec: 0, redLightStops: 0, completed: false };
  }

  const maxSteps = 2400; // up to 120 simulated seconds
  for (let step = 0; step < maxSteps; step++) {
    const q: Record<string, number> = {};
    for (const e of CITY_EDGES) q[e.id] = 0;
    for (const v of vm.vehicles) {
      if (v.state === 'queuing') q[v.currentEdgeId] = (q[v.currentEdgeId] ?? 0) + 1;
    }
    const preemptions = withSolution
      ? vm.computePreemptionDecisions(tm, q, sm.signals)
      : undefined;
    sm.tick(dtMs, q, tm, preemptions);
    vm.tick(dtMs, tm, sm.signals);

    const done = vm.completedMissions.find((m) => m.id === unitId);
    if (done) {
      return {
        travelTimeSec: done.elapsedSec,
        stoppedSec: done.stoppedSec,
        redLightStops: done.redLightStops,
        completed: true,
      };
    }
  }

  const active = vm.vehicles.find((v) => v.id === unitId);
  return {
    travelTimeSec: active ? Number(active.elapsedSec.toFixed(1)) : 120,
    stoppedSec: active ? Number(active.stoppedSec.toFixed(1)) : 0,
    redLightStops: active?.redLightStops ?? 0,
    completed: false,
  };
}

/**
 * Runs a deterministic paired A/B comparison of Baseline (no preemption, fixed lights)
 * versus aven (ML adaptive + ETA preemption + clearing + corridor locks) over the exact same route.
 */
export function runBaselineVsAvenComparison(
  startId = 'int_59th_10th', // Mount Sinai West
  endId = 'int_34th_1st', // NYU Langone Health
  unitType: EmergencyUnitType = 'ambulance',
  seed = 2027,
): ComparisonReport {
  const path = findShortestPath(startId, endId) ?? [startId, endId];
  const distanceKm = Number((getPathDistance(path) / 1000).toFixed(2));
  const baseline = runScenario(startId, endId, unitType, false, seed);
  const aven = runScenario(startId, endId, unitType, true, seed);
  const timeSavedSec = Number((baseline.travelTimeSec - aven.travelTimeSec).toFixed(1));
  const speedupPercent =
    baseline.travelTimeSec > 0
      ? Number(((timeSavedSec / baseline.travelTimeSec) * 100).toFixed(1))
      : 0;

  return {
    startName: getNodeDisplayName(startId),
    endName: getNodeDisplayName(endId),
    distanceKm,
    unitType,
    baseline,
    aven,
    timeSavedSec,
    speedupPercent,
  };
}
