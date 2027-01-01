// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

import assert from 'node:assert/strict';
import test from 'node:test';
import { TransactionManager } from '../src/lib/simulation/locks.ts';

test('detects mutual deadlock cycle and rolls back lowest-priority unit', () => {
  const tm = new TransactionManager();
  const txPolice = tm.beginTransaction('police_1', 'police', ['a', 'b']);
  const txAmbulance = tm.beginTransaction('ambulance_1', 'ambulance', ['b', 'a']);

  assert.equal(tm.acquireLock(txPolice, 'a'), true);
  assert.equal(tm.acquireLock(txAmbulance, 'b'), true);

  // Police (P3) waits on b (held by Ambulance P1).
  assert.equal(tm.acquireLock(txPolice, 'b'), false);
  // Ambulance (P1) waits on a (held by Police P3) -> cycle -> Ambulance rolled back.
  assert.equal(tm.acquireLock(txAmbulance, 'a'), false);

  assert.equal(tm.stats.deadlocksResolved, 1);
  assert.equal(tm.stats.rollbacksExecuted, 1);
  assert.equal(tm.activeTransactions.get(txAmbulance)?.status, 'rolled_back');
  assert.equal(tm.activeTransactions.get(txAmbulance)?.waitingForIntersection, 'a');
  // Police retries automatically and acquires b once Ambulance rolls back.
  assert.equal(tm.locks.get('a'), txPolice);
  assert.equal(tm.locks.get('b'), txPolice);
  assert.equal(tm.activeTransactions.get(txPolice)?.status, 'running');
});

test('READ_COMMITTED bypasses blocking wait and records conflict anomaly', () => {
  const tm = new TransactionManager();
  tm.setIsolationLevel('READ_COMMITTED');

  const tx1 = tm.beginTransaction('police_1', 'police', ['int_1']);
  const tx2 = tm.beginTransaction('fire_1', 'fire', ['int_1']);

  assert.equal(tm.acquireLock(tx1, 'int_1'), true);
  assert.equal(tm.acquireLock(tx2, 'int_1'), true);
  assert.equal(tm.stats.conflictsWarned, 1);
  assert.equal(tm.stats.deadlocksResolved, 0);
});

test('commitTransaction releases locks and unblocks waiting transactions', () => {
  const tm = new TransactionManager();
  const tx1 = tm.beginTransaction('fire_1', 'fire', ['x', 'y']);
  const tx2 = tm.beginTransaction('police_1', 'police', ['x']);

  assert.equal(tm.acquireLock(tx1, 'x'), true);
  assert.equal(tm.acquireLock(tx2, 'x'), false);

  tm.commitTransaction(tx1);
  assert.equal(tm.stats.commitsCompleted, 1);
  assert.equal(tm.locks.get('x'), tx2);
  assert.equal(tm.activeTransactions.get(tx2)?.status, 'running');
});

test('reset clears locks, transactions, logs, and counters', () => {
  const tm = new TransactionManager();
  const tx1 = tm.beginTransaction('police_1', 'police', ['x']);
  tm.acquireLock(tx1, 'x');
  tm.reset();

  assert.equal(tm.locks.size, 0);
  assert.equal(tm.activeTransactions.size, 0);
  assert.equal(tm.stats.deadlocksResolved, 0);
  assert.equal(tm.stats.commitsCompleted, 0);
  assert.equal(tm.getLogs().length, 1);
  assert.equal(tm.verifyInvariants(), true);
});

test('rollback aging prevents indefinite starvation of lower-priority units', () => {
  const tm = new TransactionManager();
  const txAmb = tm.beginTransaction('ambulance_1', 'ambulance', ['a', 'b']);
  const txPol = tm.beginTransaction('police_1', 'police', ['b', 'a']);
  const amb = tm.activeTransactions.get(txAmb)!;
  const pol = tm.activeTransactions.get(txPol)!;

  // Simulate 2 prior rollbacks on Ambulance -> effective priority rises from 1 to 5 (> Police 3).
  amb.rollbackCount = 2;
  assert.equal(tm.getEffectivePriority(amb), 5);
  assert.equal(tm.getEffectivePriority(pol), 3);

  tm.acquireLock(txAmb, 'a');
  tm.acquireLock(txPol, 'b');
  tm.acquireLock(txAmb, 'b');
  tm.acquireLock(txPol, 'a');

  // Now Police yields instead of Ambulance!
  assert.equal(pol.status, 'rolled_back');
  assert.equal(amb.status, 'running');
  assert.equal(tm.verifyInvariants(), true);
});
