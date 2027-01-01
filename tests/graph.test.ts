// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

import assert from 'node:assert/strict';
import test from 'node:test';
import {
  CITY_EDGES,
  CITY_NODES,
  EDGE_MAP,
  LANDMARK_NODES,
  NODE_MAP,
  findShortestPath,
  getEdgeByNodes,
  getPathDistance,
  sampleEdgePoint,
} from '../src/lib/simulation/graph.ts';

test('all clean Manhattan edges reference valid nodes with reverse edges', () => {
  assert.ok(CITY_NODES.length > 40);
  assert.ok(CITY_EDGES.length > 100);
  assert.equal(NODE_MAP.size, CITY_NODES.length);
  assert.equal(EDGE_MAP.size, CITY_EDGES.length);

  for (const edge of CITY_EDGES) {
    assert.ok(NODE_MAP.has(edge.from), `Missing source node: ${edge.from}`);
    assert.ok(NODE_MAP.has(edge.to), `Missing target node: ${edge.to}`);
    assert.ok(edge.weight > 0);
    assert.ok(edge.distanceMeters > 0);
    assert.ok(getEdgeByNodes(edge.to, edge.from), `Missing reverse edge for ${edge.id}`);
  }
});

test('all landmark badges are placed off-road away from their intersection anchor', () => {
  for (const node of LANDMARK_NODES) {
    const offsetDist = Math.hypot(node.pinOffsetX ?? 0, node.pinOffsetY ?? 0);
    assert.ok(offsetDist >= 25, `Landmark ${node.id} sits too close to the road center`);
  }
});

test('shortest path connects every Manhattan landmark pair without duplicate nodes', () => {
  for (let i = 0; i < LANDMARK_NODES.length; i++) {
    const start = LANDMARK_NODES[i];
    const end = LANDMARK_NODES[(i + 5) % LANDMARK_NODES.length];
    const path = findShortestPath(start.id, end.id);
    assert.ok(path && path.length >= 2);
    assert.equal(path[0], start.id);
    assert.equal(path[path.length - 1], end.id);
    assert.ok(getPathDistance(path) > 0);

    for (let k = 0; k < path.length - 1; k++) {
      assert.notEqual(path[k], path[k + 1]);
      assert.ok(getEdgeByNodes(path[k], path[k + 1]));
    }
  }
});

test('excluded intermediate nodes and congestion penalties reroute cleanly', () => {
  const direct = findShortestPath('int_59th_5th', 'int_23rd_5th');
  assert.ok(direct && direct.includes('int_42nd_5th'));

  const detour = findShortestPath('int_59th_5th', 'int_23rd_5th', ['int_42nd_5th']);
  assert.ok(detour && !detour.includes('int_42nd_5th'));

  const penalized = findShortestPath(
    'int_59th_5th',
    'int_23rd_5th',
    undefined,
    new Map([['int_48th_5th_to_int_42nd_5th', 5000]]),
  );
  assert.ok(penalized && !penalized.join('->').includes('int_48th_5th->int_42nd_5th'));
});

test('sampleEdgePoint stays finite along edge endpoints', () => {
  const edge = CITY_EDGES[0];
  const s = sampleEdgePoint(edge, 0);
  const e = sampleEdgePoint(edge, edge.weight);
  assert.ok(Number.isFinite(s.x) && Number.isFinite(e.y) && Number.isFinite(s.angle));
});

test('returns null for unknown nodes', () => {
  assert.equal(findShortestPath('nonexistent_a', 'int_42nd_7th'), null);
});
