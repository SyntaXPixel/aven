// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

import {
  ADJACENCY_LIST,
  CITY_EDGES,
  EDGE_MAP,
  NODE_MAP,
  PX_PER_METER,
  SPAWN_NODES,
  findShortestPath,
  getEdgeByNodes,
  sampleEdgePoint,
} from './graph.ts';
import type { EmergencyUnitType, TransactionManager } from './locks.ts';
import { isEdgeAmberForSignal, isEdgeGreenForSignal } from './signals.ts';
import type { PreemptionDecision, SignalState } from './signals.ts';

export type VehicleType = 'civilian' | EmergencyUnitType;
export type VehicleState = 'moving' | 'queuing' | 'pulled_over' | 'despawning';

export interface CompletedMission {
  id: string;
  type: EmergencyUnitType;
  elapsedSec: number;
  stoppedSec: number;
  redLightStops: number;
  withSolution: boolean;
}

export interface Vehicle {
  id: string;
  type: VehicleType;
  x: number;
  y: number;
  angle: number;
  speed: number;
  baseSpeed: number;
  state: VehicleState;
  path: string[];
  currentPathIndex: number;
  currentEdgeId: string;
  progress: number;
  laneIndex: number;
  laneOffset: number;
  visualOffset: number;
  opacity: number;
  blinkState: boolean;
  blinkTimer: number;
  isEvacuating: boolean;
  hasDiverted: boolean;
  color: string;
  elapsedSec: number;
  stoppedSec: number;
  redLightStops: number;
  wasStoppedAtRed: boolean;
}

const VEHICLE_COLORS: Readonly<Record<VehicleType, string>> = {
  civilian: '#2563eb',
  ambulance: '#dc2626',
  fire: '#ea580c',
  police: '#1d4ed8',
};

// Strobe toggle capped at <= 2 Hz (full cycle 1 Hz) to stay safely under WCAG 2.3.1 (max 3 flashes/sec).
const BEACON_TOGGLE_MS: Readonly<Record<EmergencyUnitType, number>> = {
  police: 320,
  fire: 420,
  ambulance: 450,
};

function isLockableNode(nodeId: string): boolean {
  const node = NODE_MAP.get(nodeId);
  return node?.type === 'intersection' || node?.type === 'landmark';
}

/**
 * Manages civilian traffic spawning, emergency dispatches, lane queuing,
 * preemptive clearing, dynamic diversion, and transaction-coupled movement.
 */
export class VehicleManager {
  vehicles: Vehicle[] = [];
  civilianCount = 0;
  civilianIdCounter = 0;
  emergencyIdCounter = 0;
  spawnAccumulatorMs = 0;

  maxCivilians = 95;
  spawnRatePerSec = 1.2;
  speedMultiplier = 1.0;
  solutionEnabled = true; // false = Baseline (No Solution: EV obeys red lights & queues, no yielding)
  completedMissions: CompletedMission[] = [];
  private rng: () => number = Math.random;

  setRng(rng: () => number): void {
    this.rng = rng;
  }

  reset(): void {
    this.vehicles = [];
    this.civilianCount = 0;
    this.civilianIdCounter = 0;
    this.emergencyIdCounter = 0;
    this.spawnAccumulatorMs = 0;
    this.completedMissions = [];
  }

  spawnCivilian(): void {
    if (this.civilianCount >= this.maxCivilians) return;
    if (SPAWN_NODES.length < 2) return;

    const startNode = SPAWN_NODES[Math.floor(this.rng() * SPAWN_NODES.length)];
    let endNode = startNode;
    while (endNode.id === startNode.id) {
      endNode = SPAWN_NODES[Math.floor(this.rng() * SPAWN_NODES.length)];
    }

    const path = findShortestPath(startNode.id, endNode.id);
    if (!path || path.length < 2) return;

    const startEdge = getEdgeByNodes(path[0], path[1]);
    if (!startEdge) return;

    this.civilianIdCounter++;
    const laneIndex = Math.floor(this.rng() * (startEdge.lanes === 4 ? 2 : 1));
    const laneOffset = startEdge.lanes === 4 ? (laneIndex === 0 ? 3.5 : 8.5) : 3.5;
    const baseSpeed = 0.72 + this.rng() * 0.34;

    this.vehicles.push({
      id: `civ_${this.civilianIdCounter}`,
      type: 'civilian',
      x: startNode.x,
      y: startNode.y,
      angle: startEdge.angle,
      speed: baseSpeed,
      baseSpeed,
      state: 'moving',
      path,
      currentPathIndex: 0,
      currentEdgeId: startEdge.id,
      progress: 0,
      laneIndex,
      laneOffset,
      visualOffset: laneOffset,
      opacity: 1.0,
      blinkState: false,
      blinkTimer: 0,
      isEvacuating: false,
      hasDiverted: false,
      color: VEHICLE_COLORS.civilian,
      elapsedSec: 0,
      stoppedSec: 0,
      redLightStops: 0,
      wasStoppedAtRed: false,
    });
    this.civilianCount++;
  }

  dispatchEmergency(
    type: EmergencyUnitType,
    startNodeId: string,
    endNodeId: string,
    transactionManager: TransactionManager,
  ): string | null {
    const startNode = NODE_MAP.get(startNodeId);
    if (!startNode) {
      transactionManager.addLog(`[ROUTING ERROR] Unknown start node: ${startNodeId}.`, 'error', 'system');
      return null;
    }

    const path = findShortestPath(startNodeId, endNodeId);
    if (!path || path.length < 2) {
      transactionManager.addLog(
        `[ROUTING ERROR] No path found between ${startNodeId} and ${endNodeId}.`,
        'error',
        'system',
      );
      return null;
    }

    const startEdge = getEdgeByNodes(path[0], path[1]);
    if (!startEdge) return null;

    this.emergencyIdCounter++;
    const id = `${type}_${this.emergencyIdCounter}`;
    const baseSpeed = type === 'police' ? 1.55 : type === 'ambulance' ? 1.45 : 1.35;

    const vehicle: Vehicle = {
      id,
      type,
      x: startNode.x,
      y: startNode.y,
      angle: startEdge.angle,
      speed: baseSpeed,
      baseSpeed,
      state: 'moving',
      path,
      currentPathIndex: 0,
      currentEdgeId: startEdge.id,
      progress: 0,
      laneIndex: 0,
      laneOffset: 3.5,
      visualOffset: 3.5,
      opacity: 1.0,
      blinkState: true,
      blinkTimer: 0,
      isEvacuating: false,
      hasDiverted: false,
      color: VEHICLE_COLORS[type],
      elapsedSec: 0,
      stoppedSec: 0,
      redLightStops: 0,
      wasStoppedAtRed: false,
    };

    if (this.solutionEnabled) {
      const txId = transactionManager.beginTransaction(id, type, path);
      const nextNodeId = path[1];
      let firstHopAcquired = true;
      if (isLockableNode(nextNodeId)) {
        firstHopAcquired = transactionManager.acquireLock(txId, nextNodeId);
      }
      if (
        firstHopAcquired &&
        transactionManager.isolationLevel === 'SERIALIZABLE' &&
        path.length > 2
      ) {
        const twoHopId = path[2];
        if (isLockableNode(twoHopId)) {
          transactionManager.acquireLock(txId, twoHopId);
        }
      }
    } else {
      transactionManager.addLog(
        `[BASELINE] Dispatched ${id} WITHOUT preemption or corridor locks (obeys normal signals).`,
        'warning',
        'system',
      );
    }

    this.vehicles.push(vehicle);
    return id;
  }

  /**
   * Computes live ETA-gated preemption analysis for every locked intersection on active EV routes.
   * Intersections remain `armed` (cross-traffic runs normally) until `etaSec <= leadTimeSec`.
   */
  computePreemptionDecisions(
    transactionManager: TransactionManager,
    edgeQueues: Record<string, number>,
    signalsState: Map<string, SignalState>,
  ): Map<string, PreemptionDecision> {
    const decisions = new Map<string, PreemptionDecision>();

    for (const vehicle of this.vehicles) {
      if (vehicle.type === 'civilian') continue;
      const txId = `tx_${vehicle.id}`;
      const tx = transactionManager.activeTransactions.get(txId);
      if (!tx) continue;

      const speedPxPerSec = Math.max(vehicle.baseSpeed * this.speedMultiplier, 0.5) * 60;
      const currentEdge = EDGE_MAP.get(vehicle.currentEdgeId);
      if (!currentEdge) continue;

      let cumulativePx = Math.max(0, currentEdge.weight - vehicle.progress);

      for (let idx = vehicle.currentPathIndex + 1; idx < vehicle.path.length; idx++) {
        const nodeId = vehicle.path[idx];
        const prevNodeId = vehicle.path[idx - 1];
        if (idx > vehicle.currentPathIndex + 1) {
          const seg = getEdgeByNodes(prevNodeId, nodeId);
          if (seg) cumulativePx += seg.weight;
        }

        const ownerTxId = transactionManager.locks.get(nodeId);
        if (ownerTxId !== txId) continue;

        const incomingEdge = getEdgeByNodes(prevNodeId, nodeId);
        if (!incomingEdge) continue;

        const signal = signalsState.get(nodeId);
        const queueAhead = edgeQueues[incomingEdge.id] ?? 0;
        let crossQueue = 0;
        if (signal) {
          for (const eId of signal.incomingEdges) {
            if (eId !== incomingEdge.id) {
              crossQueue += edgeQueues[eId] ?? 0;
            }
          }
        }

        const distanceMeters = cumulativePx / PX_PER_METER;
        const etaSec = cumulativePx / speedPxPerSec;
        const leadTimeSec = Math.min(8.5, Math.max(2.8, queueAhead * 1.35 + 2.2));
        const stage = etaSec <= leadTimeSec ? 'preempting' : 'armed';

        const existing = decisions.get(nodeId);
        if (!existing || etaSec < existing.etaSec) {
          decisions.set(nodeId, {
            intersectionId: nodeId,
            txId,
            unitId: vehicle.id,
            incomingEdgeId: incomingEdge.id,
            distanceMeters,
            etaSec,
            queueAhead,
            crossQueue,
            leadTimeSec,
            stage,
          });
        }
      }
    }

    return decisions;
  }

  tick(
    deltaTimeMs: number,
    transactionManager: TransactionManager,
    signalsState: Map<string, SignalState>,
  ): void {
    const dtSeconds = deltaTimeMs / 1000;

    // Preserve fractional overflow when spawning so spawnRatePerSec stays accurate across framerates.
    const spawnIntervalMs = 1000 / Math.max(this.spawnRatePerSec, 0.1);
    this.spawnAccumulatorMs += deltaTimeMs;
    let spawnedThisTick = 0;
    while (this.spawnAccumulatorMs >= spawnIntervalMs && spawnedThisTick < 3) {
      this.spawnCivilian();
      this.spawnAccumulatorMs -= spawnIntervalMs;
      spawnedThisTick++;
    }

    const emergencyVehicles = this.solutionEnabled
      ? this.vehicles.filter(
          (vehicle): vehicle is Vehicle & { type: EmergencyUnitType } => vehicle.type !== 'civilian',
        )
      : [];

    // Update emergency beacons gently (WCAG 2.3.1 compliant) even in baseline mode.
    for (const vehicle of this.vehicles) {
      if (vehicle.type === 'civilian') continue;
      vehicle.elapsedSec += dtSeconds;
      vehicle.blinkTimer += deltaTimeMs;
      const togglePeriod = BEACON_TOGGLE_MS[vehicle.type];
      if (vehicle.blinkTimer >= togglePeriod) {
        vehicle.blinkState = !vehicle.blinkState;
        vehicle.blinkTimer -= togglePeriod;
      }
    }

    // Snapshot prior-tick queues per edge to drive congestion-aware emergency rerouting.
    const congestionPenalties = new Map<string, number>();
    for (const vehicle of this.vehicles) {
      if (vehicle.state === 'queuing') {
        congestionPenalties.set(
          vehicle.currentEdgeId,
          (congestionPenalties.get(vehicle.currentEdgeId) ?? 0) + 45,
        );
      }
    }

    // Precompute upcoming edge sets for preemptive clearing (police & fire) once per tick.
    const preemptiveData = emergencyVehicles
      .filter((ev) => ev.type === 'police' || ev.type === 'fire')
      .map((ev) => {
        const upcomingEdgeIds = new Set<string>();
        const upcomingNodes = ev.path.slice(ev.currentPathIndex + 1);
        for (let k = 0; k < upcomingNodes.length - 1; k++) {
          upcomingEdgeIds.add(`${upcomingNodes[k]}_to_${upcomingNodes[k + 1]}`);
        }
        return {
          ev,
          upcomingEdgeIds,
        };
      });

    const edgeQueues: Record<string, number> = {};
    const intersectionQueues: Record<string, number> = {};
    const edgeLaneMap = new Map<string, [Vehicle[], Vehicle[]]>();

    for (const edge of CITY_EDGES) {
      edgeQueues[edge.id] = 0;
      edgeLaneMap.set(edge.id, [[], []]);
    }

    for (const vehicle of this.vehicles) {
      const lanes = edgeLaneMap.get(vehicle.currentEdgeId);
      if (lanes) {
        const bucket = vehicle.laneIndex === 1 ? lanes[1] : lanes[0];
        bucket.push(vehicle);
      }
    }

    for (const edge of CITY_EDGES) {
      const lanes = edgeLaneMap.get(edge.id);
      if (!lanes) continue;

      for (let laneIdx = 0; laneIdx < 2; laneIdx++) {
        const laneVehicles = lanes[laneIdx];
        if (laneVehicles.length === 0) continue;

        laneVehicles.sort((a, b) => b.progress - a.progress);

        for (let i = 0; i < laneVehicles.length; i++) {
          const vehicle = laneVehicles[i];
          if (vehicle.type === 'civilian') {
            vehicle.isEvacuating = false;
          }

          const emergencyBehind = emergencyVehicles.find(
            (ev) =>
              ev.currentEdgeId === vehicle.currentEdgeId &&
              ev.progress < vehicle.progress &&
              vehicle.progress - ev.progress < 220,
          );

          const precedingEdgeEmergency = emergencyVehicles.find((ev) => {
            const evEdge = EDGE_MAP.get(ev.currentEdgeId);
            return evEdge !== undefined && evEdge.to === edge.from && evEdge.weight - ev.progress < 150;
          });

          const preemptiveMatch = preemptiveData.find(({ ev, upcomingEdgeIds }) => {
            if (ev.currentEdgeId === vehicle.currentEdgeId) {
              return ev.progress < vehicle.progress;
            }
            return upcomingEdgeIds.has(vehicle.currentEdgeId);
          });

          const isImmediateEmergency = Boolean(emergencyBehind || precedingEdgeEmergency);
          const isPreemptiveEmergency = Boolean(preemptiveMatch);
          const isEmergencyApproaching = isImmediateEmergency || isPreemptiveEmergency;

          if (vehicle.type === 'civilian' && isEmergencyApproaching) {
            vehicle.isEvacuating = true;
          }

          let targetSpeed = vehicle.baseSpeed * this.speedMultiplier;
          if (vehicle.type === 'civilian' && vehicle.isEvacuating) {
            targetSpeed *= isPreemptiveEmergency && !isImmediateEmergency ? 2.2 : 1.85;
          }

          // Emergency transaction status & dynamic rollback rerouting
          let txStatus: 'running' | 'waiting' | 'rolled_back' = 'running';
          if (vehicle.type !== 'civilian') {
            const txId = `tx_${vehicle.id}`;
            const tx = transactionManager.activeTransactions.get(txId);
            if (tx) {
              if (tx.status === 'waiting') {
                txStatus = 'waiting';
              } else if (tx.status === 'rolled_back') {
                const blockedNodeId = tx.waitingForIntersection;
                const destinationNodeId = vehicle.path[vehicle.path.length - 1];
                const searchFromNodeId = vehicle.path[vehicle.currentPathIndex + 1];

                const altSubPath = findShortestPath(
                  searchFromNodeId,
                  destinationNodeId,
                  blockedNodeId ? [blockedNodeId] : undefined,
                  congestionPenalties,
                );

                if (altSubPath && altSubPath.length > 1) {
                  const traveled = vehicle.path.slice(0, vehicle.currentPathIndex + 2);
                  vehicle.path = [...traveled, ...altSubPath.slice(1)];
                  tx.route = vehicle.path;
                  tx.status = 'running';
                  tx.waitingForIntersection = null;

                  const nextNodeId = vehicle.path[vehicle.currentPathIndex + 2];
                  if (nextNodeId && isLockableNode(nextNodeId)) {
                    transactionManager.acquireLock(txId, nextNodeId);
                  }

                  transactionManager.addLog(
                    `[REROUTE] ${vehicle.id} avoided ${blockedNodeId ?? 'blocked node'} (${vehicle.path.length - vehicle.currentPathIndex - 1} hops remaining).`,
                    'success',
                    'deadlock',
                  );
                } else {
                  tx.status = 'running';
                  tx.waitingForIntersection = null;
                  transactionManager.addLog(
                    `[REROUTE FALLBACK] No alternate route for ${vehicle.id}; yielding and retrying.`,
                    'warning',
                    'deadlock',
                  );
                }
                const updatedTx = transactionManager.activeTransactions.get(txId);
                txStatus = updatedTx?.status === 'waiting' ? 'waiting' : 'running';
              }
            }
          }

          let shouldStop = false;

          if (this.solutionEnabled && vehicle.type !== 'civilian' && txStatus === 'waiting') {
            if (vehicle.progress >= edge.weight - 26) {
              shouldStop = true;
              intersectionQueues[edge.to] = (intersectionQueues[edge.to] ?? 0) + 1;
            }
          }

          // Civilians always obey signals; emergency units also obey signals in Baseline (No Solution) mode.
          if (vehicle.type === 'civilian' || !this.solutionEnabled) {
            const signal = signalsState.get(edge.to);
            if (signal) {
              const isGreen = isEdgeGreenForSignal(signal, edge.id);
              const isAmber = isEdgeAmberForSignal(signal, edge.id);

              if ((!isGreen && !isAmber) || (isAmber && vehicle.progress > edge.weight - 58)) {
                if (vehicle.progress >= edge.weight - 26 && vehicle.progress < edge.weight) {
                  shouldStop = true;
                  edgeQueues[edge.id]++;
                  intersectionQueues[edge.to] = (intersectionQueues[edge.to] ?? 0) + 1;
                }
              }
            }
          }

          let frontVehicle: Vehicle | null = null;
          for (let j = i - 1; j >= 0; j--) {
            if (laneVehicles[j].state !== 'pulled_over') {
              frontVehicle = laneVehicles[j];
              break;
            }
          }

          if (frontVehicle) {
            const headway = frontVehicle.progress - vehicle.progress;
            if (headway < 22) {
              if (frontVehicle.state === 'queuing' || frontVehicle.speed === 0 || shouldStop) {
                shouldStop = true;
                if (vehicle.type === 'civilian' && frontVehicle.state === 'queuing') {
                  edgeQueues[edge.id]++;
                  intersectionQueues[edge.to] = (intersectionQueues[edge.to] ?? 0) + 1;
                }
              }
              if (headway < 30 && targetSpeed > frontVehicle.speed) {
                targetSpeed = frontVehicle.speed;
              }
            }
          }

          // Civilian evacuation / dynamic divert
          if (vehicle.type === 'civilian' && vehicle.isEvacuating) {
            const nearIntersection = vehicle.progress >= edge.weight - 80 && !vehicle.hasDiverted;
            if (nearIntersection && isLockableNode(edge.to)) {
              const activeEv = emergencyBehind ?? precedingEdgeEmergency ?? preemptiveMatch?.ev;
              const avoidedNodes = new Set<string>();
              for (const ev of emergencyVehicles) {
                for (let n = ev.currentPathIndex; n < ev.path.length; n++) {
                  avoidedNodes.add(ev.path[n]);
                }
              }

              const outgoingEdges = (ADJACENCY_LIST.get(edge.to) ?? []).filter(
                (oe) => oe.to !== edge.from,
              );
              const altEdges = outgoingEdges.filter(
                (oe) =>
                  !transactionManager.locks.has(oe.to) &&
                  !transactionManager.locks.has(edge.to) &&
                  !avoidedNodes.has(oe.to),
              );

              if (altEdges.length > 0) {
                const chosenEdge = altEdges[Math.floor(this.rng() * altEdges.length)];
                const destCandidates = SPAWN_NODES.filter((n) => n.id !== chosenEdge.to);
                const randomDest = destCandidates[Math.floor(this.rng() * destCandidates.length)];
                const subPath = findShortestPath(chosenEdge.to, randomDest.id);

                // Fix: preserve edge.from -> edge.to as the active segment so vehicle transitions smoothly instead of teleporting.
                if (subPath && subPath.length >= 1) {
                  vehicle.path = [edge.from, edge.to, chosenEdge.to, ...subPath.slice(1)];
                  vehicle.currentPathIndex = 0;
                  vehicle.hasDiverted = true;
                  if (activeEv) {
                    transactionManager.addLog(
                      `[DIVERT] ${vehicle.id} cleared corridor at ${edge.to} for ${activeEv.id}.`,
                      'info',
                      'trigger',
                    );
                  }
                }
              } else if (vehicle.state !== 'pulled_over') {
                vehicle.state = 'pulled_over';
              }
            } else if (isImmediateEmergency && vehicle.state !== 'pulled_over') {
              vehicle.state = 'pulled_over';
            }
          }

          if (vehicle.state === 'pulled_over') {
            if (!isEmergencyApproaching) {
              vehicle.state = 'moving';
              vehicle.hasDiverted = false;
            } else {
              vehicle.speed = vehicle.baseSpeed * 0.28 * this.speedMultiplier;
              vehicle.opacity = 0.35;
              const shoulderOffset = vehicle.laneOffset + 8;
              vehicle.visualOffset += (shoulderOffset - vehicle.visualOffset) * 0.14;
            }
          }

          if (vehicle.state !== 'pulled_over') {
            vehicle.opacity = 1.0;
            vehicle.visualOffset += (vehicle.laneOffset - vehicle.visualOffset) * 0.14;

            if (shouldStop) {
              vehicle.state = 'queuing';
              vehicle.speed = 0;
              if (vehicle.type !== 'civilian') {
                vehicle.stoppedSec += dtSeconds;
                if (!vehicle.wasStoppedAtRed) {
                  vehicle.redLightStops++;
                  vehicle.wasStoppedAtRed = true;
                }
              }
            } else {
              vehicle.state = 'moving';
              vehicle.speed = targetSpeed;
              if (vehicle.type !== 'civilian') {
                vehicle.wasStoppedAtRed = false;
              }
            }
          }

          if (vehicle.state === 'moving' || vehicle.state === 'pulled_over') {
            vehicle.progress += vehicle.speed * dtSeconds * 60;
          }

          if (vehicle.progress >= edge.weight) {
            const nextIndex = vehicle.currentPathIndex + 1;
            if (nextIndex < vehicle.path.length - 1) {
              const nextFromId = vehicle.path[nextIndex];
              const nextToId = vehicle.path[nextIndex + 1];
              const newEdge = getEdgeByNodes(nextFromId, nextToId);

              if (newEdge) {
                if (this.solutionEnabled && vehicle.type !== 'civilian') {
                  const txId = `tx_${vehicle.id}`;
                  const tx = transactionManager.activeTransactions.get(txId);
                  if (tx) {
                    tx.currentPathIndex = nextIndex;
                  }

                  // Release the node just cleared and acquire the next hop.
                  transactionManager.releaseLock(nextFromId, txId);

                  const lookaheadId = vehicle.path[nextIndex + 1];
                  let nextHopAcquired = true;
                  if (lookaheadId && isLockableNode(lookaheadId)) {
                    nextHopAcquired = transactionManager.acquireLock(txId, lookaheadId);
                  }

                  // In SERIALIZABLE mode, pre-acquire one extra hop ahead only after securing the immediate hop.
                  if (
                    nextHopAcquired &&
                    transactionManager.isolationLevel === 'SERIALIZABLE' &&
                    nextIndex + 2 < vehicle.path.length
                  ) {
                    const twoHopId = vehicle.path[nextIndex + 2];
                    if (isLockableNode(twoHopId)) {
                      transactionManager.acquireLock(txId, twoHopId);
                    }
                  }
                }

                vehicle.currentEdgeId = newEdge.id;
                vehicle.progress = Math.max(0, vehicle.progress - edge.weight);
                vehicle.currentPathIndex = nextIndex;
                vehicle.hasDiverted = false;
                vehicle.angle = newEdge.angle;

                if (vehicle.type === 'civilian') {
                  vehicle.laneIndex = Math.floor(this.rng() * (newEdge.lanes === 4 ? 2 : 1));
                  vehicle.laneOffset = newEdge.lanes === 4 ? (vehicle.laneIndex === 0 ? 3.5 : 8.5) : 3.5;
                } else {
                  vehicle.laneIndex = 0;
                  vehicle.laneOffset = 3.5;
                }
              } else {
                vehicle.state = 'despawning';
              }
            } else {
              if (vehicle.type !== 'civilian') {
                if (this.solutionEnabled) {
                  transactionManager.commitTransaction(`tx_${vehicle.id}`);
                }
                this.completedMissions.unshift({
                  id: vehicle.id,
                  type: vehicle.type,
                  elapsedSec: Number(vehicle.elapsedSec.toFixed(1)),
                  stoppedSec: Number(vehicle.stoppedSec.toFixed(1)),
                  redLightStops: vehicle.redLightStops,
                  withSolution: this.solutionEnabled,
                });
                if (this.completedMissions.length > 12) {
                  this.completedMissions.pop();
                }
              }
              vehicle.state = 'despawning';
            }
          }

          const activeEdge = EDGE_MAP.get(vehicle.currentEdgeId) ?? edge;
          const sampled = sampleEdgePoint(activeEdge, vehicle.progress);
          const px = -Math.sin(sampled.angle);
          const py = Math.cos(sampled.angle);
          vehicle.x = sampled.x + vehicle.visualOffset * px;
          vehicle.y = sampled.y + vehicle.visualOffset * py;
          vehicle.angle = sampled.angle;
        }
      }
    }

    this.vehicles = this.vehicles.filter((vehicle) => vehicle.state !== 'despawning');
    this.civilianCount = this.vehicles.reduce(
      (count, vehicle) => count + (vehicle.type === 'civilian' ? 1 : 0),
      0,
    );

    const activeEmergencyTxIds = new Set(
      this.vehicles
        .filter((vehicle) => vehicle.type !== 'civilian')
        .map((vehicle) => `tx_${vehicle.id}`),
    );
    for (const [txId] of transactionManager.activeTransactions) {
      if (!activeEmergencyTxIds.has(txId)) {
        transactionManager.commitTransaction(txId);
      }
    }

    transactionManager.updateLocksAndCheckTimeouts(intersectionQueues);
  }
}
