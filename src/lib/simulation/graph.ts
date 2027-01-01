// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.
//
// Original procedural Midtown Manhattan layout referencing public factual street
// and landmark geography (no third-party map tiles or external vector datasets).

export type NodeType = 'intersection' | 'landmark' | 'spawn';
export type RoadType = 'avenue' | 'street' | 'diagonal';

export interface CityNode {
  id: string;
  name: string;
  shortLabel?: string;
  glyph?: string;
  type: NodeType;
  lat: number;
  lon: number;
  x: number; // Road intersection / anchor coordinate (px)
  y: number;
  pinOffsetX?: number; // Off-road badge offset so pins never sit on roads
  pinOffsetY?: number;
}

export interface CityEdge {
  id: string;
  from: string;
  to: string;
  roadName: string;
  lanes: 2 | 4;
  type: RoadType;
  weight: number; // Polyline length in world px
  distanceMeters: number; // Ground-scale distance in meters
  angle: number; // Overall chord heading in radians
  polyline: readonly (readonly [number, number])[];
  cumLengths: readonly number[];
}

export interface StreetLabel {
  name: string;
  x: number;
  y: number;
  angle: number;
  isDiagonal?: boolean;
}

export const WORLD_WIDTH = 1480;
export const WORLD_HEIGHT = 960;
// Approximate Midtown Manhattan scale: ~1065 px across ~2.6 km river-to-river.
export const PX_PER_METER = 0.40;

export const AVENUES = [
  { key: '10th', label: '10th Ave', x: 200, lanes: 4 as const, lon: -74.0005 },
  { key: '8th', label: '8th Ave', x: 390, lanes: 4 as const, lon: -73.9896 },
  { key: '7th', label: '7th Ave', x: 575, lanes: 4 as const, lon: -73.9854 },
  { key: '6th', label: '6th Ave', x: 760, lanes: 4 as const, lon: -73.9818 },
  { key: '5th', label: '5th Ave', x: 945, lanes: 4 as const, lon: -73.9781 },
  { key: 'park', label: 'Park Ave', x: 1120, lanes: 4 as const, lon: -73.9746 },
  { key: '1st', label: '1st Ave', x: 1290, lanes: 4 as const, lon: -73.9708 },
] as const;

export const STREETS = [
  { key: '59th', label: '59th St', y: 140, lanes: 4 as const, lat: 40.7662 },
  { key: '48th', label: '48th St', y: 300, lanes: 2 as const, lat: 40.7586 },
  { key: '42nd', label: '42nd St', y: 455, lanes: 4 as const, lat: 40.7536 },
  { key: '34th', label: '34th St', y: 605, lanes: 4 as const, lat: 40.7484 },
  { key: '23rd', label: '23rd St', y: 745, lanes: 2 as const, lat: 40.7412 },
  { key: '14th', label: '14th St', y: 865, lanes: 4 as const, lat: 40.7355 },
] as const;

interface LandmarkSpec {
  name: string;
  shortLabel: string;
  glyph: string;
  pinOffsetX: number;
  pinOffsetY: number;
  lat?: number;
  lon?: number;
}

// Every landmark badge sits cleanly inside its adjacent city block or park,
// never in the middle of the intersection or covering moving traffic.
const LANDMARK_SPECS: Readonly<Record<string, LandmarkSpec>> = {
  int_59th_10th: { name: 'Mount Sinai West', shortLabel: 'Mt Sinai W', glyph: 'hospital', pinOffsetX: -48, pinOffsetY: -36, lat: 40.7702, lon: -73.9875 },
  int_59th_8th: { name: 'Columbus Circle', shortLabel: 'Columbus Cir', glyph: 'plaza', pinOffsetX: -46, pinOffsetY: -34, lat: 40.7681, lon: -73.9818 },
  int_59th_5th: { name: 'Central Park Plaza', shortLabel: 'Central Pk S', glyph: 'park', pinOffsetX: 48, pinOffsetY: -34, lat: 40.7644, lon: -73.9730 },
  int_48th_6th: { name: 'Radio City Music Hall', shortLabel: 'Radio City', glyph: 'arena', pinOffsetX: -50, pinOffsetY: -36 },
  int_48th_5th: { name: 'Rockefeller Center', shortLabel: 'Rockefeller', glyph: 'tower', pinOffsetX: 48, pinOffsetY: -36, lat: 40.7586, lon: -73.9792 },
  int_42nd_8th: { name: 'Port Authority Terminal', shortLabel: 'Port Auth', glyph: 'transit', pinOffsetX: -50, pinOffsetY: -38, lat: 40.7572, lon: -73.9897 },
  int_42nd_7th: { name: 'Times Square', shortLabel: 'Times Sq', glyph: 'plaza', pinOffsetX: 46, pinOffsetY: -36, lat: 40.7575, lon: -73.9858 },
  int_42nd_6th: { name: 'Bryant Park / NYPL', shortLabel: 'Bryant Park', glyph: 'library', pinOffsetX: 52, pinOffsetY: 36, lat: 40.7539, lon: -73.9839 },
  int_42nd_park: { name: 'Grand Central Terminal', shortLabel: 'Grand Central', glyph: 'transit', pinOffsetX: 48, pinOffsetY: -38, lat: 40.7527, lon: -73.9772 },
  int_42nd_1st: { name: 'UN Plaza', shortLabel: 'UN Plaza', glyph: 'district', pinOffsetX: 48, pinOffsetY: -36 },
  int_34th_10th: { name: 'Hudson Yards', shortLabel: 'Hudson Yards', glyph: 'district', pinOffsetX: -50, pinOffsetY: 36, lat: 40.7531, lon: -74.0002 },
  int_34th_8th: { name: 'Penn Station / MSG', shortLabel: 'Penn Station', glyph: 'arena', pinOffsetX: -48, pinOffsetY: 36, lat: 40.7506, lon: -73.9939 },
  int_34th_6th: { name: 'Herald Square', shortLabel: 'Herald Sq', glyph: 'plaza', pinOffsetX: -48, pinOffsetY: 36, lat: 40.7503, lon: -73.9877 },
  int_34th_5th: { name: 'Empire State Building', shortLabel: 'Empire State', glyph: 'tower', pinOffsetX: 48, pinOffsetY: 36, lat: 40.7484, lon: -73.9856 },
  int_34th_1st: { name: 'NYU Langone Health', shortLabel: 'NYU Langone', glyph: 'hospital', pinOffsetX: 52, pinOffsetY: 36, lat: 40.7420, lon: -73.9740 },
  int_23rd_5th: { name: 'Flatiron / Madison Sq', shortLabel: 'Flatiron', glyph: 'tower', pinOffsetX: 52, pinOffsetY: -34, lat: 40.7410, lon: -73.9897 },
  int_14th_10th: { name: 'Chelsea Market', shortLabel: 'Chelsea Mkt', glyph: 'market', pinOffsetX: -48, pinOffsetY: -34, lat: 40.7425, lon: -74.0061 },
  int_14th_park: { name: 'Union Square', shortLabel: 'Union Sq', glyph: 'park', pinOffsetX: 48, pinOffsetY: -34, lat: 40.7356, lon: -73.9906 },
};

export const CITY_NODES: CityNode[] = (() => {
  const nodes: CityNode[] = [];

  for (const st of STREETS) {
    for (const ave of AVENUES) {
      const id = `int_${st.key}_${ave.key}`;
      const spec = LANDMARK_SPECS[id];
      nodes.push({
        id,
        name: spec ? `${spec.name} (${st.label} & ${ave.label})` : `${st.label} & ${ave.label}`,
        shortLabel: spec?.shortLabel,
        glyph: spec?.glyph,
        type: spec ? 'landmark' : 'intersection',
        lat: spec?.lat ?? st.lat,
        lon: spec?.lon ?? ave.lon,
        x: ave.x,
        y: st.y,
        pinOffsetX: spec?.pinOffsetX,
        pinOffsetY: spec?.pinOffsetY,
      });
    }
  }

  // Clean outer spawn portals
  for (const ave of AVENUES) {
    nodes.push({
      id: `spawn_${ave.key}_n`,
      name: `${ave.label} North`,
      type: 'spawn',
      lat: 40.771,
      lon: ave.lon,
      x: ave.x,
      y: 36,
    });
    nodes.push({
      id: `spawn_${ave.key}_s`,
      name: `${ave.label} South`,
      type: 'spawn',
      lat: 40.731,
      lon: ave.lon,
      x: ave.x,
      y: 930,
    });
  }
  for (const st of STREETS) {
    nodes.push({
      id: `spawn_${st.key}_w`,
      name: `${st.label} West`,
      type: 'spawn',
      lat: st.lat,
      lon: -74.006,
      x: 112,
      y: st.y,
    });
    nodes.push({
      id: `spawn_${st.key}_e`,
      name: `${st.label} East`,
      type: 'spawn',
      lat: st.lat,
      lon: -73.966,
      x: 1368,
      y: st.y,
    });
  }

  return nodes;
})();

export const NODE_MAP: ReadonlyMap<string, CityNode> = new Map(
  CITY_NODES.map((node) => [node.id, node]),
);

function buildCumLengths(polyline: readonly (readonly [number, number])[]): number[] {
  const cum = [0];
  let total = 0;
  for (let i = 0; i < polyline.length - 1; i++) {
    total += Math.hypot(
      polyline[i + 1][0] - polyline[i][0],
      polyline[i + 1][1] - polyline[i][1],
    );
    cum.push(total);
  }
  return cum;
}

function buildEdgePairs(): { from: string; to: string; roadName: string; lanes: 2 | 4; type: RoadType }[] {
  const pairs: { from: string; to: string; roadName: string; lanes: 2 | 4; type: RoadType }[] = [];

  // Crosstown streets (W -> E)
  for (const st of STREETS) {
    pairs.push({
      from: `spawn_${st.key}_w`,
      to: `int_${st.key}_${AVENUES[0].key}`,
      roadName: st.label,
      lanes: st.lanes,
      type: st.lanes === 4 ? 'avenue' : 'street',
    });
    for (let i = 0; i < AVENUES.length - 1; i++) {
      pairs.push({
        from: `int_${st.key}_${AVENUES[i].key}`,
        to: `int_${st.key}_${AVENUES[i + 1].key}`,
        roadName: st.label,
        lanes: st.lanes,
        type: st.lanes === 4 ? 'avenue' : 'street',
      });
    }
    pairs.push({
      from: `int_${st.key}_${AVENUES[AVENUES.length - 1].key}`,
      to: `spawn_${st.key}_e`,
      roadName: st.label,
      lanes: st.lanes,
      type: st.lanes === 4 ? 'avenue' : 'street',
    });
  }

  // Avenues (N -> S)
  for (const ave of AVENUES) {
    pairs.push({
      from: `spawn_${ave.key}_n`,
      to: `int_${STREETS[0].key}_${ave.key}`,
      roadName: ave.label,
      lanes: ave.lanes,
      type: 'avenue',
    });
    for (let i = 0; i < STREETS.length - 1; i++) {
      pairs.push({
        from: `int_${STREETS[i].key}_${ave.key}`,
        to: `int_${STREETS[i + 1].key}_${ave.key}`,
        roadName: ave.label,
        lanes: ave.lanes,
        type: 'avenue',
      });
    }
    pairs.push({
      from: `int_${STREETS[STREETS.length - 1].key}_${ave.key}`,
      to: `spawn_${ave.key}_s`,
      roadName: ave.label,
      lanes: ave.lanes,
      type: 'avenue',
    });
  }

  // Iconic Broadway diagonal corridor
  const broadwayStops = [
    'int_59th_8th',
    'int_48th_7th',
    'int_42nd_7th',
    'int_34th_6th',
    'int_23rd_5th',
    'int_14th_park',
  ];
  for (let i = 0; i < broadwayStops.length - 1; i++) {
    // Skip straight vertical segment int_48th_7th -> int_42nd_7th (already on 7th Ave)
    if (broadwayStops[i] === 'int_48th_7th' && broadwayStops[i + 1] === 'int_42nd_7th') continue;
    pairs.push({
      from: broadwayStops[i],
      to: broadwayStops[i + 1],
      roadName: 'Broadway',
      lanes: 2,
      type: 'diagonal',
    });
  }

  return pairs;
}

export const CITY_EDGES: CityEdge[] = (() => {
  const edges: CityEdge[] = [];

  for (const raw of buildEdgePairs()) {
    const fromNode = NODE_MAP.get(raw.from);
    const toNode = NODE_MAP.get(raw.to);
    if (!fromNode || !toNode) continue;

    const fwdPoly: readonly (readonly [number, number])[] = [
      [fromNode.x, fromNode.y],
      [toNode.x, toNode.y],
    ];
    const fwdCum = buildCumLengths(fwdPoly);
    const weight = Math.max(1, fwdCum[fwdCum.length - 1]);
    const dx = toNode.x - fromNode.x;
    const dy = toNode.y - fromNode.y;

    edges.push({
      id: `${raw.from}_to_${raw.to}`,
      from: raw.from,
      to: raw.to,
      roadName: raw.roadName,
      lanes: raw.lanes,
      type: raw.type,
      weight,
      distanceMeters: weight / PX_PER_METER,
      angle: Math.atan2(dy, dx),
      polyline: fwdPoly,
      cumLengths: fwdCum,
    });

    const bwdPoly: readonly (readonly [number, number])[] = [
      [toNode.x, toNode.y],
      [fromNode.x, fromNode.y],
    ];
    edges.push({
      id: `${raw.to}_to_${raw.from}`,
      from: raw.to,
      to: raw.from,
      roadName: raw.roadName,
      lanes: raw.lanes,
      type: raw.type,
      weight,
      distanceMeters: weight / PX_PER_METER,
      angle: Math.atan2(-dy, -dx),
      polyline: bwdPoly,
      cumLengths: buildCumLengths(bwdPoly),
    });
  }

  return edges;
})();

export const STREET_LABELS: readonly StreetLabel[] = [
  { name: '59th St · Central Park S', x: 668, y: 140, angle: 0 },
  { name: '48th St', x: 295, y: 300, angle: 0 },
  { name: '42nd St', x: 1032, y: 455, angle: 0 },
  { name: '34th St', x: 1205, y: 605, angle: 0 },
  { name: '23rd St', x: 295, y: 745, angle: 0 },
  { name: '14th St', x: 482, y: 865, angle: 0 },
  { name: '10th Ave', x: 200, y: 530, angle: Math.PI / 2 },
  { name: '8th Ave', x: 390, y: 675, angle: Math.PI / 2 },
  { name: '6th Ave', x: 760, y: 220, angle: Math.PI / 2 },
  { name: 'Park Ave', x: 1120, y: 675, angle: Math.PI / 2 },
  { name: '1st Ave', x: 1290, y: 220, angle: Math.PI / 2 },
  { name: 'Broadway', x: 668, y: 530, angle: Math.atan2(150, 185), isDiagonal: true },
  { name: 'Broadway', x: 852, y: 675, angle: Math.atan2(140, 185), isDiagonal: true },
];

export const EDGE_MAP: ReadonlyMap<string, CityEdge> = new Map(
  CITY_EDGES.map((edge) => [edge.id, edge]),
);

export const ADJACENCY_LIST: ReadonlyMap<string, CityEdge[]> = (() => {
  const map = new Map<string, CityEdge[]>();
  for (const node of CITY_NODES) {
    map.set(node.id, []);
  }
  for (const edge of CITY_EDGES) {
    map.get(edge.from)?.push(edge);
  }
  return map;
})();

export const LANDMARK_NODES: readonly CityNode[] = CITY_NODES.filter(
  (node) => node.type === 'landmark',
);

export const INTERSECTION_NODES: readonly CityNode[] = CITY_NODES.filter(
  (node) => node.type === 'intersection' || node.type === 'landmark',
);

export const SPAWN_NODES: readonly CityNode[] = CITY_NODES.filter(
  (node) => node.type === 'spawn',
);

export function sampleEdgePoint(
  edge: CityEdge,
  distancePx: number,
): { x: number; y: number; angle: number } {
  const clamped = Math.max(0, Math.min(edge.weight, distancePx));
  const poly = edge.polyline;
  const cum = edge.cumLengths;

  for (let i = 0; i < cum.length - 1; i++) {
    const startD = cum[i];
    const endD = cum[i + 1];
    if (clamped <= endD || i === cum.length - 2) {
      const segLen = Math.max(0.0001, endD - startD);
      const t = Math.max(0, Math.min(1, (clamped - startD) / segLen));
      const p0 = poly[i];
      const p1 = poly[i + 1];
      return {
        x: p0[0] + (p1[0] - p0[0]) * t,
        y: p0[1] + (p1[1] - p0[1]) * t,
        angle: Math.atan2(p1[1] - p0[1], p1[0] - p0[0]),
      };
    }
  }

  const last = poly[poly.length - 1];
  return { x: last[0], y: last[1], angle: edge.angle };
}

export function getNodeDisplayName(nodeId: string): string {
  return NODE_MAP.get(nodeId)?.name ?? nodeId;
}

export function getEdgeByNodes(fromId: string, toId: string): CityEdge | undefined {
  return EDGE_MAP.get(`${fromId}_to_${toId}`);
}

export function getPathDistance(path: readonly string[]): number {
  let total = 0;
  for (let i = 0; i < path.length - 1; i++) {
    const edge = getEdgeByNodes(path[i], path[i + 1]);
    if (edge) total += edge.distanceMeters;
  }
  return total;
}

class MinHeap<T> {
  private items: { key: number; value: T }[] = [];

  get size(): number {
    return this.items.length;
  }

  push(key: number, value: T): void {
    this.items.push({ key, value });
    this.bubbleUp(this.items.length - 1);
  }

  pop(): { key: number; value: T } | undefined {
    if (this.items.length === 0) return undefined;
    const min = this.items[0];
    const last = this.items.pop()!;
    if (this.items.length > 0) {
      this.items[0] = last;
      this.sinkDown(0);
    }
    return min;
  }

  private bubbleUp(index: number): void {
    let idx = index;
    while (idx > 0) {
      const parent = (idx - 1) >> 1;
      if (this.items[idx].key >= this.items[parent].key) break;
      [this.items[idx], this.items[parent]] = [this.items[parent], this.items[idx]];
      idx = parent;
    }
  }

  private sinkDown(index: number): void {
    let idx = index;
    const length = this.items.length;
    while (true) {
      const left = idx * 2 + 1;
      const right = left + 1;
      let smallest = idx;
      if (left < length && this.items[left].key < this.items[smallest].key) {
        smallest = left;
      }
      if (right < length && this.items[right].key < this.items[smallest].key) {
        smallest = right;
      }
      if (smallest === idx) break;
      [this.items[idx], this.items[smallest]] = [this.items[smallest], this.items[idx]];
      idx = smallest;
    }
  }
}

/**
 * Computes the shortest weighted path between two Midtown Manhattan nodes using binary-heap Dijkstra.
 * Supports excluding blocked nodes (for deadlock rerouting) and optional per-edge congestion penalties.
 */
export function findShortestPath(
  startNodeId: string,
  endNodeId: string,
  excludeNodeIds?: readonly string[],
  edgePenalties?: ReadonlyMap<string, number>,
): string[] | null {
  const distances = new Map<string, number>();
  const previous = new Map<string, string | null>();
  const settled = new Set<string>();
  const excluded = new Set(excludeNodeIds ?? []);

  if (!NODE_MAP.has(startNodeId) || !NODE_MAP.has(endNodeId)) {
    return null;
  }
  if (startNodeId === endNodeId) {
    return [startNodeId];
  }

  distances.set(startNodeId, 0);
  const heap = new MinHeap<string>();
  heap.push(0, startNodeId);

  while (heap.size > 0) {
    const entry = heap.pop();
    if (!entry) break;
    const currentId = entry.value;

    if (settled.has(currentId)) continue;
    settled.add(currentId);

    if (currentId === endNodeId) {
      break;
    }

    const neighbors = ADJACENCY_LIST.get(currentId) ?? [];
    for (const edge of neighbors) {
      if (settled.has(edge.to)) continue;
      if (excluded.has(edge.to) && edge.to !== endNodeId) continue;

      const penalty = Math.max(0, edgePenalties?.get(edge.id) ?? 0);
      const stepCost = Math.max(0, edge.weight) + penalty;
      const alt = entry.key + stepCost;

      if (alt < (distances.get(edge.to) ?? Infinity)) {
        distances.set(edge.to, alt);
        previous.set(edge.to, currentId);
        heap.push(alt, edge.to);
      }
    }
  }

  if (!previous.has(endNodeId)) {
    return null;
  }

  const path: string[] = [];
  let current: string | null = endNodeId;
  while (current !== null) {
    path.unshift(current);
    current = previous.get(current) ?? null;
  }
  return path;
}
