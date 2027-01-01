// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

import assert from 'node:assert/strict';
import test from 'node:test';
import { runBaselineVsAvenComparison } from '../src/lib/simulation/benchmark.ts';
import { TransactionManager } from '../src/lib/simulation/locks.ts';
import {
  ALL_RED_INTERVAL_MS,
  AMBER_INTERVAL_MS,
  CALM_MAX_GREEN_MS,
  CALM_MIN_GREEN_MS,
  SignalManager,
  isEdgeGreenForSignal,
} from '../src/lib/simulation/signals.ts';
import type { PreemptionDecision } from '../src/lib/simulation/signals.ts';

test('signals run calm 2-phase cycles with AMBER and ALL_RED clearance intervals', () => {
  const sm = new SignalManager();
  sm.setMode('rule');
  const tm = new TransactionManager();
  const signal = sm.signals.get('int_42nd_6th');
  assert.ok(signal);
  assert.equal(signal.state, 'GREEN');
  const initialAxis = signal.activeAxis;

  // Expire current GREEN -> AMBER
  sm.tick(signal.timerRemainingMs + 10, {}, tm);
  assert.equal(signal.state, 'AMBER');
  assert.equal(signal.timerRemainingMs, AMBER_INTERVAL_MS);

  // Expire AMBER -> ALL_RED
  sm.tick(AMBER_INTERVAL_MS + 10, {}, tm);
  assert.equal(signal.state, 'ALL_RED');
  assert.equal(signal.timerRemainingMs, ALL_RED_INTERVAL_MS);

  // Expire ALL_RED -> opposite axis GREEN within calm bounds
  sm.tick(ALL_RED_INTERVAL_MS + 10, {}, tm);
  assert.equal(signal.state, 'GREEN');
  assert.notEqual(signal.activeAxis, initialAxis);
  assert.ok(signal.currentGreenDurationMs >= CALM_MIN_GREEN_MS);
  assert.ok(signal.currentGreenDurationMs <= CALM_MAX_GREEN_MS);
});

test('fixed baseline mode ignores emergency preemption completely', () => {
  const sm = new SignalManager();
  sm.setMode('fixed');
  const tm = new TransactionManager();
  const target = 'int_42nd_6th';
  const signal = sm.signals.get(target);
  assert.ok(signal);

  const preemptMap = new Map<string, PreemptionDecision>([
    [
      target,
      {
        intersectionId: target,
        txId: 'tx_amb_1',
        unitId: 'amb_1',
        incomingEdgeId: signal.incomingEdges[0],
        distanceMeters: 20,
        etaSec: 1.0,
        queueAhead: 0,
        crossQueue: 0,
        leadTimeSec: 2.8,
        stage: 'preempting',
      },
    ],
  ]);

  sm.tick(100, {}, tm, preemptMap);
  assert.notEqual(signal.state, 'OVERRIDE_GREEN');
  assert.equal(sm.getMetrics().preemptingCount, 0);
});

test('ETA-gated preemption holds LOCK_ARMED without forcing green until ETA <= lead time', () => {
  const sm = new SignalManager();
  sm.setMode('ml');
  const tm = new TransactionManager();
  const target = 'int_42nd_6th';
  const signal = sm.signals.get(target);
  assert.ok(signal);

  const evEdge = signal.ewEdges[0];
  const armedMap = new Map<string, PreemptionDecision>([
    [
      target,
      {
        intersectionId: target,
        txId: 'tx_police_1',
        unitId: 'police_1',
        incomingEdgeId: evEdge,
        distanceMeters: 900,
        etaSec: 8.4,
        queueAhead: 1,
        crossQueue: 4,
        leadTimeSec: 3.55,
        stage: 'armed',
      },
    ],
  ]);

  sm.tick(100, {}, tm, armedMap);
  assert.notEqual(signal.state, 'OVERRIDE_GREEN');
  assert.equal(sm.getMetrics().armedCount, 1);

  const triggerMap = new Map<string, PreemptionDecision>([
    [target, { ...armedMap.get(target)!, etaSec: 3.1, stage: 'preempting' }],
  ]);
  sm.tick(100, {}, tm, triggerMap);
  assert.equal(signal.state, 'OVERRIDE_GREEN');
  assert.equal(isEdgeGreenForSignal(signal, evEdge), true);
  assert.equal(sm.getMetrics().preemptingCount, 1);
});

test('paired A/B benchmark shows aven beats Baseline (No Solution)', () => {
  const report = runBaselineVsAvenComparison('int_59th_10th', 'int_34th_1st', 'ambulance', 2027);
  assert.equal(report.baseline.completed, true);
  assert.equal(report.aven.completed, true);
  assert.ok(
    report.aven.travelTimeSec < report.baseline.travelTimeSec,
    `Expected aven (${report.aven.travelTimeSec}s) faster than Baseline (${report.baseline.travelTimeSec}s)`,
  );
});
