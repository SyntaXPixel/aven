// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

import assert from 'node:assert/strict';
import test from 'node:test';
import {
  MAX_GREEN_MS,
  MIN_GREEN_MS,
  getSignalModelMetadata,
  predictOptimalGreenMs,
} from '../src/lib/simulation/model/signalPredictor.ts';

test('model metadata matches exported 97-parameter MLP', () => {
  const meta = getSignalModelMetadata();
  assert.equal(meta.name, 'aven-SignalMLP-v1');
  assert.equal(meta.parameterCount, 97);
});

test('predicted green duration increases with target demand and respects bounds', () => {
  const lightMs = predictOptimalGreenMs({
    targetQueue: 1,
    crossQueueTotal: 10,
    crossQueueMax: 6,
    waitAgeSec: 2,
    isAvenue: 0,
    arrivalRateProxy: 0.1,
  });
  const heavyMs = predictOptimalGreenMs({
    targetQueue: 14,
    crossQueueTotal: 2,
    crossQueueMax: 2,
    waitAgeSec: 30,
    isAvenue: 0,
    arrivalRateProxy: 0.85,
  });

  assert.ok(lightMs >= MIN_GREEN_MS && lightMs <= MAX_GREEN_MS);
  assert.ok(heavyMs >= MIN_GREEN_MS && heavyMs <= MAX_GREEN_MS);
  assert.ok(heavyMs > lightMs, `Expected heavy (${heavyMs}) > light (${lightMs})`);
});

test('extreme out-of-distribution inputs stay safely clamped and finite', () => {
  const out = predictOptimalGreenMs({
    targetQueue: 999,
    crossQueueTotal: 0,
    crossQueueMax: 0,
    waitAgeSec: 500,
    isAvenue: 1,
    arrivalRateProxy: 50,
  });
  assert.ok(Number.isFinite(out));
  assert.ok(out >= MIN_GREEN_MS && out <= MAX_GREEN_MS);
});
