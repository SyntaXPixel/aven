// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

import { SIGNAL_MODEL_ARTIFACT } from './signalModelData.ts';

export interface SignalFeatureVector {
  targetQueue: number;
  crossQueueTotal: number;
  crossQueueMax: number;
  waitAgeSec: number;
  isAvenue: number; // 1 for 4-lane avenue, 0 for 2-lane street
  arrivalRateProxy: number; // smoothed recent arrivals per second
}

export const MIN_GREEN_MS = 6000;
export const MAX_GREEN_MS = 28000;

/**
 * Pure zero-dependency forward pass for aven-SignalMLP-v1 (6 -> 12 tanh -> 1).
 * Predicts optimal green-phase duration in milliseconds to minimize cumulative delay
 * while discouraging cross-traffic starvation.
 */
export function predictOptimalGreenMs(features: SignalFeatureVector): number {
  const { mean, std } = SIGNAL_MODEL_ARTIFACT.scaler;
  const { W1, b1, W2, b2 } = SIGNAL_MODEL_ARTIFACT.weights;

  const raw = [
    features.targetQueue,
    features.crossQueueTotal,
    features.crossQueueMax,
    features.waitAgeSec,
    features.isAvenue,
    features.arrivalRateProxy,
  ];

  // Standardize inputs using training-split statistics.
  const x = raw.map((val, idx) => (val - mean[idx]) / (std[idx] || 1));

  let output = b2;
  for (let h = 0; h < b1.length; h++) {
    let sum = b1[h];
    for (let i = 0; i < x.length; i++) {
      sum += x[i] * W1[i][h];
    }
    output += Math.tanh(sum) * W2[h];
  }

  const clampedSec = Math.max(MIN_GREEN_MS / 1000, Math.min(MAX_GREEN_MS / 1000, output));
  return Math.round(clampedSec * 1000);
}

export function getSignalModelMetadata(): {
  name: string;
  architecture: string;
  parameterCount: number;
} {
  return {
    name: SIGNAL_MODEL_ARTIFACT.modelName,
    architecture: SIGNAL_MODEL_ARTIFACT.architecture,
    parameterCount: SIGNAL_MODEL_ARTIFACT.parameterCount,
  };
}
