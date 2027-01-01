// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

export type EmergencyUnitType = 'police' | 'ambulance' | 'fire';
export type IsolationLevel = 'SERIALIZABLE' | 'REPEATABLE_READ' | 'READ_COMMITTED';
export type TransactionStatus = 'running' | 'waiting' | 'committed' | 'rolled_back';
export type LogType = 'info' | 'warning' | 'error' | 'success';
export type LogCategory = 'lock' | 'deadlock' | 'trigger' | 'system';

export interface Transaction {
  id: string;
  unitId: string;
  unitType: EmergencyUnitType;
  priority: number; // Base priority: police = 3, fire = 2, ambulance = 1
  rollbackCount: number; // Aging counter preventing indefinite starvation after repeated rollbacks
  status: TransactionStatus;
  lockedIntersections: Set<string>;
  waitingForIntersection: string | null;
  startTimestamp: number;
  route: string[];
  currentPathIndex: number;
}

export interface LockLog {
  id: number;
  timestamp: string;
  message: string;
  type: LogType;
  category: LogCategory;
}

export interface LockStats {
  deadlocksResolved: number;
  commitsCompleted: number;
  rollbacksExecuted: number;
  conflictsWarned: number;
}

export const UNIT_PRIORITY: Readonly<Record<EmergencyUnitType, number>> = {
  police: 3,
  fire: 2,
  ambulance: 1,
};

function formatClock(date: Date): string {
  return date.toTimeString().slice(0, 8);
}

/**
 * Simulates DBMS transaction isolation, exclusive row-level locking on intersections,
 * wait-for graph deadlock detection, priority-based victim rollback, and timeout escalation.
 */
export class TransactionManager {
  activeTransactions = new Map<string, Transaction>();
  // intersectionId -> transactionId currently holding the exclusive lock
  locks = new Map<string, string>();
  logs: LockLog[] = [];
  logVersion = 0;

  private nextLogId = 1;
  private logListeners = new Set<() => void>();
  private isRetrying = false;

  lockTimeoutMs = 15000;
  deadlockTimeoutMs = 30000;
  isolationLevel: IsolationLevel = 'SERIALIZABLE';

  intersectionWaitTimes = new Map<string, number>();
  warningFired = new Set<string>();

  stats: LockStats = {
    deadlocksResolved: 0,
    commitsCompleted: 0,
    rollbacksExecuted: 0,
    conflictsWarned: 0,
  };

  setIsolationLevel(level: IsolationLevel): void {
    this.isolationLevel = level;
    const summary =
      level === 'SERIALIZABLE'
        ? 'Strict two-phase exclusive corridor locking enabled.'
        : level === 'REPEATABLE_READ'
          ? 'Per-node row locks held while crossing; reduced lookahead protection.'
          : 'Short-lived entry checks only; concurrent corridor conflicts may trigger warnings.';
    this.addLog(
      `[CONFIG] SET TRANSACTION ISOLATION LEVEL ${level}; -- ${summary}`,
      level === 'SERIALIZABLE' ? 'info' : 'warning',
      'system',
    );
  }

  addLog(message: string, type: LogType = 'info', category: LogCategory = 'system'): void {
    const log: LockLog = {
      id: this.nextLogId++,
      timestamp: formatClock(new Date()),
      message,
      type,
      category,
    };
    this.logs.unshift(log);
    if (this.logs.length > 250) {
      this.logs.pop();
    }
    this.logVersion++;
    for (const listener of this.logListeners) {
      listener();
    }
  }

  subscribe(listener: () => void): () => void {
    this.logListeners.add(listener);
    return () => {
      this.logListeners.delete(listener);
    };
  }

  getLogs(): readonly LockLog[] {
    return this.logs;
  }

  clearLogs(): void {
    this.logs = [];
    this.logVersion++;
    for (const listener of this.logListeners) {
      listener();
    }
  }

  reset(): void {
    this.activeTransactions.clear();
    this.locks.clear();
    this.intersectionWaitTimes.clear();
    this.warningFired.clear();
    this.stats = {
      deadlocksResolved: 0,
      commitsCompleted: 0,
      rollbacksExecuted: 0,
      conflictsWarned: 0,
    };
    this.clearLogs();
    this.addLog(
      `[SYSTEM] Simulation reset. Active isolation level: ${this.isolationLevel}.`,
      'info',
      'system',
    );
  }

  beginTransaction(unitId: string, unitType: EmergencyUnitType, route: string[]): string {
    const txId = `tx_${unitId}`;
    const priority = UNIT_PRIORITY[unitType];

    const tx: Transaction = {
      id: txId,
      unitId,
      unitType,
      priority,
      rollbackCount: 0,
      status: 'running',
      lockedIntersections: new Set<string>(),
      waitingForIntersection: null,
      startTimestamp: Date.now(),
      route,
      currentPathIndex: 0,
    };

    this.activeTransactions.set(txId, tx);
    this.addLog(
      `[BEGIN] Isolation=${this.isolationLevel} priority=P${priority} route=${unitId} (${route.length} nodes).`,
      'info',
      'lock',
    );
    return txId;
  }

  acquireLock(txId: string, intersectionId: string): boolean {
    const tx = this.activeTransactions.get(txId);
    if (!tx || (tx.status !== 'running' && tx.status !== 'waiting')) {
      return false;
    }

    const currentLockTxId = this.locks.get(intersectionId);

    if (currentLockTxId === txId) {
      return true;
    }

    if (!currentLockTxId) {
      this.locks.set(intersectionId, txId);
      tx.lockedIntersections.add(intersectionId);
      tx.waitingForIntersection = null;
      tx.status = 'running';
      this.addLog(
        `[SELECT FOR UPDATE] Reserved ${intersectionId} (owner=${tx.unitId}, mode=EXCLUSIVE, awaiting ETA window).`,
        'success',
        'lock',
      );
      return true;
    }

    const ownerTx = this.activeTransactions.get(currentLockTxId);
    const ownerName = ownerTx ? ownerTx.unitId : currentLockTxId;

    // Under READ_COMMITTED, units bypass blocking waits and surface a dirty-corridor anomaly.
    if (this.isolationLevel === 'READ_COMMITTED') {
      this.stats.conflictsWarned++;
      tx.status = 'running';
      tx.waitingForIntersection = null;
      this.addLog(
        `[CONFLICT ANOMALY] READ_COMMITTED allowed ${tx.unitId} to bypass lock on ${intersectionId} held by ${ownerName}!`,
        'error',
        'deadlock',
      );
      return true;
    }

    tx.status = 'waiting';
    tx.waitingForIntersection = intersectionId;
    this.addLog(
      `[LOCK WAIT] ${tx.unitId} waiting on ${intersectionId} (held by ${ownerName}).`,
      'warning',
      'lock',
    );

    this.checkAndResolveDeadlocks();
    return false;
  }

  releaseLock(intersectionId: string, ownerTxId?: string): void {
    const currentTxId = this.locks.get(intersectionId);
    if (!currentTxId) return;
    if (ownerTxId && currentTxId !== ownerTxId) return;

    this.locks.delete(intersectionId);
    const tx = this.activeTransactions.get(currentTxId);
    if (tx) {
      tx.lockedIntersections.delete(intersectionId);
      this.addLog(
        `[LOCK RELEASE] Released ${intersectionId} (tx=${currentTxId}).`,
        'info',
        'lock',
      );
    }

    this.retryWaitingTransactions();
  }

  commitTransaction(txId: string): void {
    const tx = this.activeTransactions.get(txId);
    if (!tx) return;

    tx.status = 'committed';
    for (const intersectionId of Array.from(tx.lockedIntersections)) {
      if (this.locks.get(intersectionId) === txId) {
        this.locks.delete(intersectionId);
      }
    }
    tx.lockedIntersections.clear();
    tx.waitingForIntersection = null;

    this.activeTransactions.delete(txId);
    this.stats.commitsCompleted++;
    this.addLog(
      `[COMMIT] ${tx.unitId} reached destination; all corridor locks released.`,
      'success',
      'lock',
    );

    this.retryWaitingTransactions();
  }

  /**
   * Effective priority with rollback aging so repeatedly preempted lower-priority units avoid starvation.
   */
  getEffectivePriority(tx: Transaction): number {
    return tx.priority + Math.min(tx.rollbackCount * 2, 4);
  }

  /**
   * Verifies bidirectional consistency between the lock table and per-transaction lock sets.
   */
  verifyInvariants(): boolean {
    for (const [intersectionId, ownerTxId] of this.locks) {
      const tx = this.activeTransactions.get(ownerTxId);
      if (!tx || !tx.lockedIntersections.has(intersectionId)) {
        return false;
      }
    }
    for (const [txId, tx] of this.activeTransactions) {
      for (const intersectionId of tx.lockedIntersections) {
        if (this.locks.get(intersectionId) !== txId) {
          return false;
        }
      }
    }
    return true;
  }

  rollbackTransaction(txId: string): void {
    const tx = this.activeTransactions.get(txId);
    if (!tx) return;

    tx.status = 'rolled_back';
    tx.rollbackCount++;
    for (const intersectionId of Array.from(tx.lockedIntersections)) {
      if (this.locks.get(intersectionId) === txId) {
        this.locks.delete(intersectionId);
      }
    }
    tx.lockedIntersections.clear();
    // Preserve waitingForIntersection so VehicleManager can compute an alternate path.
    this.stats.rollbacksExecuted++;

    this.addLog(
      `[ROLLBACK] Released locks held by ${tx.unitId} (rollbacks=${tx.rollbackCount}, effective=P${this.getEffectivePriority(tx)}); scheduling alternate route.`,
      'error',
      'deadlock',
    );

    this.retryWaitingTransactions();
  }

  /**
   * Non-reentrant retry pass so cascading lock releases cannot recurse unboundedly.
   */
  private retryWaitingTransactions(): void {
    if (this.isRetrying) return;
    this.isRetrying = true;
    try {
      let progressed = true;
      while (progressed) {
        progressed = false;
        for (const [txId, tx] of this.activeTransactions) {
          if (tx.status === 'waiting' && tx.waitingForIntersection) {
            if (!this.locks.has(tx.waitingForIntersection)) {
              const acquired = this.acquireLock(txId, tx.waitingForIntersection);
              if (acquired) progressed = true;
            }
          }
        }
      }
    } finally {
      this.isRetrying = false;
    }
  }

  buildWaitingForGraph(): Map<string, string> {
    const graph = new Map<string, string>();
    for (const [txId, tx] of this.activeTransactions) {
      if (tx.status === 'waiting' && tx.waitingForIntersection) {
        const lockOwnerTxId = this.locks.get(tx.waitingForIntersection);
        if (lockOwnerTxId && lockOwnerTxId !== txId) {
          graph.set(txId, lockOwnerTxId);
        }
      }
    }
    return graph;
  }

  detectDeadlockCycle(): string[] | null {
    const graph = this.buildWaitingForGraph();
    const visited = new Set<string>();
    const recStack = new Set<string>();
    const parent = new Map<string, string>();

    let cycleStart: string | null = null;
    let cycleEnd: string | null = null;

    const dfs = (node: string): boolean => {
      visited.add(node);
      recStack.add(node);

      const neighbor = graph.get(node);
      if (neighbor) {
        if (!visited.has(neighbor)) {
          parent.set(neighbor, node);
          if (dfs(neighbor)) return true;
        } else if (recStack.has(neighbor)) {
          cycleStart = neighbor;
          cycleEnd = node;
          return true;
        }
      }

      recStack.delete(node);
      return false;
    };

    for (const txId of graph.keys()) {
      if (!visited.has(txId) && dfs(txId)) {
        break;
      }
    }

    if (cycleStart && cycleEnd) {
      const startNode: string = cycleStart;
      const cycle: string[] = [startNode];
      let current: string = cycleEnd;
      const maxSteps = this.activeTransactions.size + 1;
      let guard = 0;
      while (current !== startNode && guard < maxSteps) {
        cycle.unshift(current);
        const prev = parent.get(current);
        if (!prev) break;
        current = prev;
        guard++;
      }
      return cycle;
    }

    return null;
  }

  checkAndResolveDeadlocks(): boolean {
    const cycle = this.detectDeadlockCycle();
    if (!cycle || cycle.length === 0) return false;

    const cycleDesc = cycle
      .map((txId) => {
        const tx = this.activeTransactions.get(txId);
        const waitsFor = tx?.waitingForIntersection ?? 'unknown';
        return `${tx?.unitId ?? txId} -> ${waitsFor}`;
      })
      .join(' <-> ');

    this.stats.deadlocksResolved++;
    this.addLog(`[DEADLOCK DETECTED] Wait-for cycle: ${cycleDesc}.`, 'error', 'deadlock');

    // Lowest effective priority (with rollback aging) yields first; ties break by oldest timestamp.
    let victimTxId = cycle[0];
    let victimTx = this.activeTransactions.get(victimTxId);
    if (!victimTx) return false;

    for (let i = 1; i < cycle.length; i++) {
      const candidateId = cycle[i];
      const candidate = this.activeTransactions.get(candidateId);
      if (!candidate) continue;

      const candidateEff = this.getEffectivePriority(candidate);
      const victimEff = this.getEffectivePriority(victimTx);

      if (
        candidateEff < victimEff ||
        (candidateEff === victimEff && candidate.startTimestamp < victimTx.startTimestamp)
      ) {
        victimTxId = candidateId;
        victimTx = candidate;
      }
    }

    this.addLog(
      `[VICTIM SELECTED] ${victimTx.unitId} (base=P${victimTx.priority}, eff=P${this.getEffectivePriority(victimTx)}, rollbacks=${victimTx.rollbackCount}) rolled back to break cycle.`,
      'error',
      'deadlock',
    );
    this.rollbackTransaction(victimTxId);
    return true;
  }

  updateLocksAndCheckTimeouts(intersectionQueues: Record<string, number>): void {
    const now = Date.now();

    for (const [intersectionId, queueCount] of Object.entries(intersectionQueues)) {
      const ownerTxId = this.locks.get(intersectionId);
      // Only monitor lock-wait timeouts when an active transaction actually holds this intersection lock.
      if (!ownerTxId) {
        this.intersectionWaitTimes.delete(intersectionId);
        this.warningFired.delete(intersectionId);
        continue;
      }

      if (queueCount > 0) {
        if (!this.intersectionWaitTimes.has(intersectionId)) {
          this.intersectionWaitTimes.set(intersectionId, now);
        }

        const waitStart = this.intersectionWaitTimes.get(intersectionId) ?? now;
        const elapsed = now - waitStart;

        if (elapsed > this.deadlockTimeoutMs) {
          this.addLog(
            `[TIMEOUT ROLLBACK] ${intersectionId} exceeded ${Math.round(this.deadlockTimeoutMs / 1000)}s wait limit. Forcing rollback.`,
            'error',
            'deadlock',
          );
          this.rollbackTransaction(ownerTxId);
          this.intersectionWaitTimes.delete(intersectionId);
          this.warningFired.delete(intersectionId);
        } else if (elapsed > this.lockTimeoutMs && !this.warningFired.has(intersectionId)) {
          this.addLog(
            `[LOCK WAIT TIMEOUT] Queue at ${intersectionId} waited ${Math.round(elapsed / 1000)}s.`,
            'warning',
            'lock',
          );
          this.warningFired.add(intersectionId);
        }
      } else {
        this.intersectionWaitTimes.delete(intersectionId);
        this.warningFired.delete(intersectionId);
      }
    }
  }
}
