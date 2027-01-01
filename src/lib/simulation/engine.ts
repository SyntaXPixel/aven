// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

import {
  AVENUES,
  CITY_EDGES,
  EDGE_MAP,
  INTERSECTION_NODES,
  LANDMARK_NODES,
  NODE_MAP,
  STREET_LABELS,
  STREETS,
  WORLD_HEIGHT,
  WORLD_WIDTH,
  findShortestPath,
  getPathDistance,
  sampleEdgePoint,
} from './graph.ts';
import type { CityEdge, CityNode } from './graph.ts';
import { TransactionManager } from './locks.ts';
import type { EmergencyUnitType, Transaction } from './locks.ts';
import { SignalManager, isEdgeAmberForSignal, isEdgeGreenForSignal } from './signals.ts';
import type { PreemptionDecision, SignalControllerMode } from './signals.ts';
import { VehicleManager } from './vehicles.ts';
import type { CompletedMission } from './vehicles.ts';

export interface MissionEffect {
  x: number;
  y: number;
  radius: number;
  maxRadius: number;
  opacity: number;
}

export interface HoverInfo {
  nodeId: string;
  name: string;
  coordsLabel: string;
  screenX: number;
  screenY: number;
  phaseLabel: string;
  analysisText: string;
  isLocked: boolean;
  preemptionStage: 'none' | 'armed' | 'preempting';
  lockOwner: string | null;
  roleHint: string;
}

export interface TelemetrySnapshot {
  civilianCount: number;
  emergencyCount: number;
  activeLocks: number;
  deadlocksResolved: number;
  commitsCompleted: number;
  conflictsWarned: number;
  startNode: string;
  endNode: string;
  previewDistance: number;
  previewHops: number;
  activeTransactions: {
    id: string;
    unitId: string;
    unitType: EmergencyUnitType;
    priority: number;
    status: Transaction['status'];
    lockedCount: number;
    waitingFor: string | null;
  }[];
  recentMissions: CompletedMission[];
  isPaused: boolean;
  zoomPercent: number;
  signalMode: SignalControllerMode;
  solutionEnabled: boolean;
  mlDecisions: number;
  lastGreenSec: number;
  avgGreenSec: number;
  armedCount: number;
  preemptingCount: number;
}

const GLYPH_COLORS: Readonly<Record<string, string>> = {
  hospital: '#dc2626',
  transit: '#0369a1',
  plaza: '#e11d48',
  park: '#15803d',
  tower: '#1d4ed8',
  library: '#166534',
  arena: '#7e22ce',
  market: '#c2410c',
  district: '#4338ca',
};

const BROADWAY_SEGMENTS = [
  { x1: 390, y1: 140, x2: 575, y2: 300 },
  { x1: 575, y1: 455, x2: 760, y2: 605 },
  { x1: 760, y1: 605, x2: 945, y2: 745 },
  { x1: 945, y1: 745, x2: 1120, y2: 865 },
] as const;

function distToSegment(px: number, py: number, x1: number, y1: number, x2: number, y2: number): number {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const lenSq = dx * dx + dy * dy;
  if (lenSq === 0) return Math.hypot(px - x1, py - y1);
  const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / lenSq));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

function formatLatLon(lat: number, lon: number): string {
  return `${Math.abs(lat).toFixed(4)}°${lat >= 0 ? 'N' : 'S'}, ${Math.abs(lon).toFixed(4)}°${lon >= 0 ? 'E' : 'W'}`;
}

function getLandmarkPinCoords(node: CityNode): { x: number; y: number } {
  return {
    x: node.x + (node.pinOffsetX ?? 0),
    y: node.y + (node.pinOffsetY ?? 0),
  };
}

function drawLandmarkGlyph(ctx: CanvasRenderingContext2D, glyph: string, x: number, y: number): void {
  ctx.save();
  ctx.translate(x, y);
  ctx.fillStyle = '#ffffff';
  ctx.strokeStyle = '#ffffff';
  ctx.lineWidth = 1.3;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';

  switch (glyph) {
    case 'hospital':
      ctx.fillRect(-1.2, -4.2, 2.4, 8.4);
      ctx.fillRect(-4.2, -1.2, 8.4, 2.4);
      break;
    case 'transit':
      ctx.strokeRect(-3.4, -3.8, 6.8, 6.2);
      ctx.fillRect(-1.8, -1.8, 3.6, 1.7);
      ctx.beginPath();
      ctx.moveTo(-2, 4.1);
      ctx.lineTo(-0.8, 2.4);
      ctx.moveTo(2, 4.1);
      ctx.lineTo(0.8, 2.4);
      ctx.stroke();
      break;
    case 'park':
      ctx.beginPath();
      ctx.arc(0, -1.6, 3, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillRect(-0.8, 1.1, 1.6, 3.3);
      break;
    case 'tower':
      ctx.beginPath();
      ctx.moveTo(0, -4.8);
      ctx.lineTo(0, -2.3);
      ctx.stroke();
      ctx.fillRect(-2.2, -2.3, 4.4, 6.7);
      break;
    case 'library':
      ctx.beginPath();
      ctx.moveTo(-4.4, -1.2);
      ctx.lineTo(0, -4.1);
      ctx.lineTo(4.4, -1.2);
      ctx.closePath();
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(-2.7, -1);
      ctx.lineTo(-2.7, 3);
      ctx.moveTo(0, -1);
      ctx.lineTo(0, 3);
      ctx.moveTo(2.7, -1);
      ctx.lineTo(2.7, 3);
      ctx.stroke();
      break;
    case 'arena':
      ctx.beginPath();
      ctx.ellipse(0, 0, 4.2, 2.6, 0, 0, Math.PI * 2);
      ctx.stroke();
      break;
    case 'market':
      ctx.strokeRect(-3.6, -1.4, 7.2, 5.2);
      ctx.beginPath();
      ctx.moveTo(-4, -1.4);
      ctx.lineTo(0, -4);
      ctx.lineTo(4, -1.4);
      ctx.stroke();
      break;
    case 'district':
      ctx.fillRect(-3.6, -3.2, 2.2, 7.2);
      ctx.fillRect(-0.8, -1.1, 2.2, 5.1);
      ctx.fillRect(2, -4, 1.7, 8);
      break;
    default:
      ctx.beginPath();
      ctx.arc(0, 0, 3.5, 0, Math.PI * 2);
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(0, 0, 1.3, 0, Math.PI * 2);
      ctx.fill();
      break;
  }
  ctx.restore();
}

/**
 * Clean, minimal, Apple-Maps-style Midtown Manhattan canvas engine.
 * - Offscreen-cached static basemap (zero jitter, 60 FPS)
 * - Off-road landmark pins with subtle stems (roads stay unobstructed)
 * - Calm 2-phase signal stop bars (zero flickering G 3s background text)
 * - Live toggle between aven engine and Baseline (No Solution)
 */
export class SimulationEngine {
  private canvas: HTMLCanvasElement | null = null;
  private ctx: CanvasRenderingContext2D | null = null;
  private basemapCanvas: HTMLCanvasElement | null = null;
  private cssWidth = WORLD_WIDTH;
  private cssHeight = WORLD_HEIGHT;
  private dpr = 1;

  readonly transactionManager = new TransactionManager();
  readonly signalManager = new SignalManager();
  readonly vehicleManager = new VehicleManager();

  selectedStartId: string | null = null;
  selectedEndId: string | null = null;
  previewRoute: string[] | null = null;
  hoveredNodeId: string | null = null;

  private missionEffects: MissionEffect[] = [];
  private lastPreemptions: Map<string, PreemptionDecision> = new Map();
  private dashPhase = 0;

  zoom = 0.9;
  panX = 0;
  panY = 0;
  private isDragging = false;
  private dragStartX = 0;
  private dragStartY = 0;
  private dragMoved = false;

  isRunning = false;
  isPaused = false;
  reducedMotion = false;
  private lastTime = 0;
  private animationFrameId: number | null = null;
  private lastUiNotifyTime = 0;

  onTelemetry: ((snapshot: TelemetrySnapshot) => void) | null = null;
  onLogsChange: (() => void) | null = null;
  onHoverChange: ((hover: HoverInfo | null) => void) | null = null;

  constructor() {
    this.transactionManager.subscribe(() => {
      if (this.onLogsChange) {
        this.onLogsChange();
      }
      this.emitTelemetry();
    });
  }

  private ensureBasemap(): HTMLCanvasElement | null {
    if (this.basemapCanvas) return this.basemapCanvas;
    if (typeof document === 'undefined') return null;

    const pad = 260;
    const off = document.createElement('canvas');
    off.width = WORLD_WIDTH + pad * 2;
    off.height = WORLD_HEIGHT + pad * 2;
    const ctx = off.getContext('2d');
    if (!ctx) return null;

    ctx.translate(pad, pad);

    // 1. Soft water surrounding Manhattan
    ctx.fillStyle = '#cbe3f2';
    ctx.fillRect(-pad, -pad, off.width, off.height);

    // 2. Organic Manhattan Island coastline (Hudson River west, East River east)
    ctx.fillStyle = '#f5f4ef';
    ctx.beginPath();
    ctx.moveTo(108, -pad);
    ctx.lineTo(1378, -pad);
    ctx.bezierCurveTo(1395, 220, 1388, 520, 1372, 740);
    ctx.bezierCurveTo(1366, 840, 1358, 940, 1348, WORLD_HEIGHT + pad);
    ctx.lineTo(96, WORLD_HEIGHT + pad);
    ctx.bezierCurveTo(92, 690, 98, 430, 108, -pad);
    ctx.closePath();
    ctx.fill();

    ctx.strokeStyle = '#9fc7e2';
    ctx.lineWidth = 3;
    ctx.stroke();

    // River labels
    ctx.save();
    ctx.font = 'italic 700 16px system-ui, -apple-system, sans-serif';
    ctx.fillStyle = 'rgba(30, 96, 145, 0.55)';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.save();
    ctx.translate(46, 480);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText('HUDSON RIVER', 0, 0);
    ctx.restore();
    ctx.save();
    ctx.translate(1432, 480);
    ctx.rotate(Math.PI / 2);
    ctx.fillText('EAST RIVER', 0, 0);
    ctx.restore();
    ctx.restore();

    // 3. Parks (Central Park, Hudson River Park, Bryant Park, Madison Sq, Union Sq)
    const drawPark = (x: number, y: number, w: number, h: number, label: string, r = 8) => {
      ctx.fillStyle = '#d3ebd0';
      ctx.strokeStyle = '#b4d8af';
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.roundRect(x, y, w, h, r);
      ctx.fill();
      ctx.stroke();
      if (label) {
        ctx.fillStyle = '#3f6f46';
        ctx.font = label === 'CENTRAL PARK'
          ? '700 13px system-ui, -apple-system, sans-serif'
          : '600 8.5px system-ui, -apple-system, sans-serif';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(label, x + w / 2, y + h / 2);
      }
    };

    drawPark(404, 16, 526, 106, 'CENTRAL PARK', 10);
    drawPark(112, 16, 62, WORLD_HEIGHT - 32, '', 8);
    drawPark(776, 469, 152, 104, '', 6);
    drawPark(962, 622, 138, 104, '', 6);

    // 4. Calm architectural city blocks (skip Broadway corridor & parks)
    for (let i = 0; i < AVENUES.length - 1; i++) {
      for (let j = 0; j < STREETS.length - 1; j++) {
        const bx = AVENUES[i].x + 22;
        const by = STREETS[j].y + 22;
        const bw = AVENUES[i + 1].x - AVENUES[i].x - 44;
        const bh = STREETS[j + 1].y - STREETS[j].y - 44;

        const subCols = 3;
        const subRows = 2;
        const gap = 8;
        const cw = (bw - gap * (subCols - 1)) / subCols;
        const ch = (bh - gap * (subRows - 1)) / subRows;

        for (let cx = 0; cx < subCols; cx++) {
          for (let cy = 0; cy < subRows; cy++) {
            const rx = bx + cx * (cw + gap);
            const ry = by + cy * (ch + gap);
            const midX = rx + cw / 2;
            const midY = ry + ch / 2;
            const hitsBroadway = BROADWAY_SEGMENTS.some(
              (s) => distToSegment(midX, midY, s.x1, s.y1, s.x2, s.y2) < 28,
            );
            if (hitsBroadway) continue;

            // Keep Bryant Park green patch soft & uncluttered
            if (i === 3 && j === 2) continue;
            // Madison Sq park corner
            if (i === 4 && j === 3) continue;

            ctx.fillStyle = '#e9e6de';
            ctx.beginPath();
            ctx.roundRect(rx, ry, cw, ch, 4);
            ctx.fill();
            ctx.fillStyle = '#f0ede7';
            ctx.fillRect(rx + 2, ry + 2, cw - 4, 3);
          }
        }
      }
    }

    // 5. Crisp minimal roads (casing pass -> asphalt fill -> subtle markings)
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';

    for (const edge of CITY_EDGES) {
      if (edge.from > edge.to) continue;
      const p0 = edge.polyline[0];
      const p1 = edge.polyline[edge.polyline.length - 1];
      ctx.strokeStyle = edge.type === 'diagonal' ? '#cbd5e1' : '#d2d8e2';
      ctx.lineWidth = edge.lanes === 4 ? 26 : 16;
      ctx.beginPath();
      ctx.moveTo(p0[0], p0[1]);
      ctx.lineTo(p1[0], p1[1]);
      ctx.stroke();
    }

    for (const edge of CITY_EDGES) {
      if (edge.from > edge.to) continue;
      const p0 = edge.polyline[0];
      const p1 = edge.polyline[edge.polyline.length - 1];
      ctx.strokeStyle = edge.type === 'diagonal' ? '#fffcf2' : '#ffffff';
      ctx.lineWidth = edge.lanes === 4 ? 22.5 : 13;
      ctx.beginPath();
      ctx.moveTo(p0[0], p0[1]);
      ctx.lineTo(p1[0], p1[1]);
      ctx.stroke();
    }

    for (const edge of CITY_EDGES) {
      if (edge.from > edge.to) continue;
      const p0 = edge.polyline[0];
      const p1 = edge.polyline[edge.polyline.length - 1];
      if (edge.lanes === 4) {
        ctx.strokeStyle = '#efd281';
        ctx.lineWidth = 1.2;
        ctx.setLineDash([7, 7]);
      } else {
        ctx.strokeStyle = edge.type === 'diagonal' ? '#e2b768' : '#e2e8f0';
        ctx.lineWidth = 1;
        ctx.setLineDash([5, 6]);
      }
      ctx.beginPath();
      ctx.moveTo(p0[0], p0[1]);
      ctx.lineTo(p1[0], p1[1]);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // 6. Clean street labels
    ctx.save();
    ctx.font = '600 9.5px system-ui, -apple-system, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    for (const lbl of STREET_LABELS) {
      ctx.save();
      ctx.translate(lbl.x, lbl.y);
      ctx.rotate(lbl.angle);
      const tw = ctx.measureText(lbl.name).width + 10;
      ctx.fillStyle = lbl.isDiagonal ? 'rgba(254, 243, 199, 0.96)' : 'rgba(255, 255, 255, 0.92)';
      ctx.beginPath();
      ctx.roundRect(-tw / 2, -6.5, tw, 13, 3.5);
      ctx.fill();
      ctx.fillStyle = lbl.isDiagonal ? '#92400e' : '#475569';
      ctx.fillText(lbl.name, 0, 0.5);
      ctx.restore();
    }
    ctx.restore();

    // Gentle park micro-labels shifted clear of off-road landmark pins
    ctx.fillStyle = '#3f6f46';
    ctx.font = '600 9px system-ui, -apple-system, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('Bryant Park', 876, 548);
    ctx.fillText('Madison Sq', 1054, 706);

    // Subtle map footer caption
    ctx.fillStyle = '#475569';
    ctx.font = '500 9.5px system-ui, -apple-system, sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText('aven · Midtown Manhattan Test Harness', 1352, 926);

    this.basemapCanvas = off;
    return off;
  }

  setCanvas(canvas: HTMLCanvasElement): void {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.resize(canvas.clientWidth || WORLD_WIDTH, canvas.clientHeight || WORLD_HEIGHT);
    this.fitToView();
    this.render();
  }

  resize(width: number, height: number): void {
    if (!this.canvas || width <= 0 || height <= 0) return;
    this.cssWidth = width;
    this.cssHeight = height;
    this.dpr = Math.min(window.devicePixelRatio || 1, 2);

    this.canvas.width = Math.round(width * this.dpr);
    this.canvas.height = Math.round(height * this.dpr);
    this.render();
  }

  fitToView(): void {
    const isWide = this.cssWidth >= 1024;
    const padLeft = isWide ? 256 : 16;
    const padRight = isWide ? 228 : 16;
    const padTop = 74;
    const padBottom = 56;

    const availW = Math.max(260, this.cssWidth - padLeft - padRight);
    const availH = Math.max(220, this.cssHeight - padTop - padBottom);

    this.zoom = Math.max(0.42, Math.min(availW / 1320, availH / 920, 1.4));
    this.panX = padLeft + availW / 2 - (WORLD_WIDTH / 2) * this.zoom;
    this.panY = padTop + availH / 2 - (WORLD_HEIGHT / 2) * this.zoom;
    this.emitTelemetry();
    this.render();
  }

  start(): void {
    if (this.isRunning) return;
    this.isRunning = true;
    this.lastTime = performance.now();
    if (this.vehicleManager.vehicles.length === 0) {
      for (let i = 0; i < 18; i++) {
        this.vehicleManager.spawnCivilian();
      }
      this.transactionManager.addLog(
        `[SYSTEM] aven engine ready (${this.vehicleManager.solutionEnabled ? 'aven Active' : 'Baseline — No Solution'}).`,
        'info',
        'system',
      );
    }
    this.emitTelemetry();
    this.loop(this.lastTime);
  }

  stop(): void {
    this.isRunning = false;
    if (this.animationFrameId !== null) {
      cancelAnimationFrame(this.animationFrameId);
      this.animationFrameId = null;
    }
  }

  setSolutionEnabled(enabled: boolean): void {
    this.vehicleManager.solutionEnabled = enabled;
    if (!enabled) {
      this.signalManager.setMode('fixed');
      this.transactionManager.locks.clear();
      this.transactionManager.activeTransactions.clear();
      this.lastPreemptions.clear();
      this.transactionManager.addLog(
        '[MODE] Baseline (No Solution): Fixed 2-phase 16s lights; EVs obey red lights & queues.',
        'warning',
        'system',
      );
    } else {
      this.signalManager.setMode('ml');
      this.transactionManager.addLog(
        '[MODE] aven enabled: ML adaptive signals + ETA-gated preemption + corridor locks.',
        'success',
        'system',
      );
    }
    this.emitTelemetry();
    this.render();
  }

  setSignalMode(mode: SignalControllerMode): void {
    if (!this.vehicleManager.solutionEnabled && mode !== 'fixed') {
      this.vehicleManager.solutionEnabled = true;
    }
    this.signalManager.setMode(mode);
    this.transactionManager.addLog(
      mode === 'ml'
        ? '[CONFIG] Signal controller -> ML ADAPTIVE (aven SignalMLP, calm 10–24s 2-phase).'
        : mode === 'rule'
          ? '[CONFIG] Signal controller -> RULE BASED (10s + 1.8s/veh 2-phase).'
          : '[CONFIG] Signal controller -> FIXED 2-PHASE BASELINE (16s, no preemption).',
      mode === 'fixed' ? 'warning' : 'info',
      'system',
    );
    this.emitTelemetry();
  }

  togglePause(): boolean {
    this.isPaused = !this.isPaused;
    this.lastTime = performance.now();
    this.emitTelemetry();
    return this.isPaused;
  }

  resetSimulation(): void {
    this.vehicleManager.reset();
    this.signalManager.reset();
    this.transactionManager.reset();
    this.lastPreemptions.clear();
    this.missionEffects = [];
    this.selectedStartId = null;
    this.selectedEndId = null;
    this.previewRoute = null;
    this.isPaused = false;
    for (let i = 0; i < 18; i++) {
      this.vehicleManager.spawnCivilian();
    }
    this.emitTelemetry();
    this.render();
  }

  private loop = (time: number): void => {
    if (!this.isRunning) return;
    const deltaMs = Math.min(Math.max(time - this.lastTime, 0), 80);
    this.lastTime = time;

    if (!this.isPaused) {
      this.update(deltaMs);
    }
    this.render();

    if (time - this.lastUiNotifyTime >= 200) {
      this.emitTelemetry();
      this.lastUiNotifyTime = time;
    }
    this.animationFrameId = requestAnimationFrame(this.loop);
  };

  update(deltaTimeMs: number): void {
    const edgeQueues: Record<string, number> = {};
    for (const edge of CITY_EDGES) edgeQueues[edge.id] = 0;
    for (const vehicle of this.vehicleManager.vehicles) {
      if (vehicle.state === 'queuing') {
        edgeQueues[vehicle.currentEdgeId] = (edgeQueues[vehicle.currentEdgeId] ?? 0) + 1;
      }
    }

    const preemptionMap = this.vehicleManager.solutionEnabled
      ? this.vehicleManager.computePreemptionDecisions(
          this.transactionManager,
          edgeQueues,
          this.signalManager.signals,
        )
      : new Map<string, PreemptionDecision>();
    this.lastPreemptions = preemptionMap;

    this.signalManager.tick(deltaTimeMs, edgeQueues, this.transactionManager, preemptionMap);

    const emergencyBefore = this.vehicleManager.vehicles.filter((v) => v.type !== 'civilian');
    this.vehicleManager.tick(deltaTimeMs, this.transactionManager, this.signalManager.signals);
    const emergencyAfterIds = new Set(
      this.vehicleManager.vehicles.filter((v) => v.type !== 'civilian').map((v) => v.id),
    );

    for (const ev of emergencyBefore) {
      if (!emergencyAfterIds.has(ev.id)) {
        const destNode = NODE_MAP.get(ev.path[ev.path.length - 1]);
        if (destNode) {
          this.missionEffects.push({
            x: destNode.x,
            y: destNode.y,
            radius: 10,
            maxRadius: 56,
            opacity: 0.9,
          });
        }
      }
    }

    if (!this.reducedMotion) {
      this.dashPhase = (this.dashPhase - deltaTimeMs * 0.03) % 20;
    }

    this.missionEffects = this.missionEffects.filter((effect) => {
      effect.radius += deltaTimeMs * 0.075;
      effect.opacity -= deltaTimeMs * 0.0011;
      return effect.opacity > 0 && effect.radius < effect.maxRadius;
    });
  }

  emitTelemetry(): void {
    if (!this.onTelemetry) return;

    const activeTransactions = Array.from(this.transactionManager.activeTransactions.values()).map(
      (tx) => ({
        id: tx.id,
        unitId: tx.unitId,
        unitType: tx.unitType,
        priority: tx.priority,
        status: tx.status,
        lockedCount: tx.lockedIntersections.size,
        waitingFor: tx.waitingForIntersection,
      }),
    );

    const signalMetrics = this.signalManager.getMetrics();
    this.onTelemetry({
      civilianCount: this.vehicleManager.civilianCount,
      emergencyCount: this.vehicleManager.vehicles.length - this.vehicleManager.civilianCount,
      activeLocks: this.transactionManager.locks.size,
      deadlocksResolved: this.transactionManager.stats.deadlocksResolved,
      commitsCompleted: this.transactionManager.stats.commitsCompleted,
      conflictsWarned: this.transactionManager.stats.conflictsWarned,
      startNode: this.selectedStartId ?? '',
      endNode: this.selectedEndId ?? '',
      previewDistance: this.previewRoute ? Math.round(getPathDistance(this.previewRoute)) : 0,
      previewHops: this.previewRoute ? Math.max(0, this.previewRoute.length - 1) : 0,
      activeTransactions,
      recentMissions: this.vehicleManager.completedMissions.slice(0, 4),
      isPaused: this.isPaused,
      zoomPercent: Math.round(this.zoom * 100),
      signalMode: signalMetrics.mode,
      solutionEnabled: this.vehicleManager.solutionEnabled,
      mlDecisions: signalMetrics.decisionsMade,
      lastGreenSec: Number((signalMetrics.lastPredictedGreenMs / 1000).toFixed(0)),
      avgGreenSec: Number((signalMetrics.avgGreenDurationMs / 1000).toFixed(0)),
      armedCount: signalMetrics.armedCount,
      preemptingCount: signalMetrics.preemptingCount,
    });
  }

  private screenToWorld(clientX: number, clientY: number, rect: DOMRect): { x: number; y: number } {
    return {
      x: (clientX - rect.left - this.panX) / this.zoom,
      y: (clientY - rect.top - this.panY) / this.zoom,
    };
  }

  private findNodeAt(worldX: number, worldY: number): CityNode | null {
    // Allow clicking/hovering either the off-road landmark badge OR its intersection anchor.
    for (const node of LANDMARK_NODES) {
      const pin = getLandmarkPinCoords(node);
      if (Math.hypot(pin.x - worldX, pin.y - worldY) <= 24) return node;
      if (Math.hypot(node.x - worldX, node.y - worldY) <= 14) return node;
    }
    for (const node of INTERSECTION_NODES) {
      if (node.type === 'landmark') continue;
      if (Math.hypot(node.x - worldX, node.y - worldY) <= 14) return node;
    }
    return null;
  }

  handlePointerDown(clientX: number, clientY: number, rect: DOMRect): void {
    this.isDragging = true;
    this.dragStartX = clientX - rect.left - this.panX;
    this.dragStartY = clientY - rect.top - this.panY;
    this.dragMoved = false;
  }

  handlePointerMove(clientX: number, clientY: number, rect: DOMRect): void {
    if (this.isDragging) {
      const nextX = clientX - rect.left - this.dragStartX;
      const nextY = clientY - rect.top - this.dragStartY;
      if (Math.hypot(nextX - this.panX, nextY - this.panY) > 3) this.dragMoved = true;
      this.panX = nextX;
      this.panY = nextY;
      if (this.onHoverChange) this.onHoverChange(null);
      this.render();
      return;
    }

    const world = this.screenToWorld(clientX, clientY, rect);
    const hovered = this.findNodeAt(world.x, world.y);
    const nextHoverId = hovered?.id ?? null;
    if (nextHoverId !== this.hoveredNodeId) {
      this.hoveredNodeId = nextHoverId;
      this.render();
    }

    if (this.onHoverChange) {
      if (hovered) {
        const signal = this.signalManager.signals.get(hovered.id);
        const preemption = signal?.preemption ?? null;
        const ownerTxId = this.transactionManager.locks.get(hovered.id) ?? null;
        const ownerUnit = ownerTxId
          ? (this.transactionManager.activeTransactions.get(ownerTxId)?.unitId ?? ownerTxId)
          : null;

        let phaseLabel = signal ? `${signal.state} (${signal.activeAxis})` : 'JUNCTION';
        if (signal && (signal.state === 'GREEN' || signal.state === 'AMBER')) {
          phaseLabel = `${signal.activeAxis} ${signal.state} · ${Math.max(0, Math.ceil(signal.timerRemainingMs / 1000))}s`;
        } else if (preemption?.stage === 'armed') {
          phaseLabel = `LOCK ARMED · ETA ${preemption.etaSec.toFixed(1)}s`;
        } else if (preemption?.stage === 'preempting') {
          phaseLabel = `OVERRIDE GREEN · ETA ${preemption.etaSec.toFixed(1)}s`;
        }

        const roleHint =
          hovered.type === 'landmark'
            ? !this.selectedStartId
              ? 'Click pin to set Start'
              : !this.selectedEndId && hovered.id !== this.selectedStartId
                ? 'Click pin to set Destination'
                : 'Click pin to restart selection'
            : 'Click any landmark pin to route';

        this.onHoverChange({
          nodeId: hovered.id,
          name: hovered.name,
          coordsLabel: formatLatLon(hovered.lat, hovered.lon),
          screenX: clientX - rect.left,
          screenY: clientY - rect.top,
          phaseLabel,
          analysisText: signal?.lastDecisionReason ?? 'Normal 2-phase intersection',
          isLocked: Boolean(ownerTxId),
          preemptionStage: preemption?.stage ?? 'none',
          lockOwner: ownerUnit,
          roleHint,
        });
      } else {
        this.onHoverChange(null);
      }
    }
  }

  handlePointerUp(clientX: number, clientY: number, rect: DOMRect): void {
    const wasDragging = this.dragMoved;
    this.isDragging = false;
    this.dragMoved = false;
    if (wasDragging) return;

    const world = this.screenToWorld(clientX, clientY, rect);
    const clicked = this.findNodeAt(world.x, world.y);
    if (!clicked || clicked.type !== 'landmark') return;

    if (!this.selectedStartId) {
      this.selectedStartId = clicked.id;
    } else if (!this.selectedEndId && clicked.id !== this.selectedStartId) {
      this.selectedEndId = clicked.id;
    } else {
      this.selectedStartId = clicked.id;
      this.selectedEndId = null;
    }
    this.updatePreviewRoute();
    this.emitTelemetry();
    this.render();
  }

  handleWheel(deltaY: number, clientX: number, clientY: number, rect: DOMRect): void {
    const localX = clientX - rect.left;
    const localY = clientY - rect.top;
    const worldX = (localX - this.panX) / this.zoom;
    const worldY = (localY - this.panY) / this.zoom;

    const factor = deltaY < 0 ? 1.12 : 0.89;
    this.zoom = Math.max(0.35, Math.min(3.2, this.zoom * factor));
    this.panX = localX - worldX * this.zoom;
    this.panY = localY - worldY * this.zoom;
    this.emitTelemetry();
    this.render();
  }

  zoomIn(): void {
    this.zoomToCenter(Math.min(this.zoom * 1.2, 3.2));
  }

  zoomOut(): void {
    this.zoomToCenter(Math.max(this.zoom / 1.2, 0.35));
  }

  private zoomToCenter(nextZoom: number): void {
    const cx = this.cssWidth / 2;
    const cy = this.cssHeight / 2;
    const worldX = (cx - this.panX) / this.zoom;
    const worldY = (cy - this.panY) / this.zoom;
    this.zoom = nextZoom;
    this.panX = cx - worldX * this.zoom;
    this.panY = cy - worldY * this.zoom;
    this.emitTelemetry();
    this.render();
  }

  selectStart(nodeId: string | null): void {
    this.selectedStartId = nodeId;
    this.updatePreviewRoute();
    this.emitTelemetry();
    this.render();
  }

  selectEnd(nodeId: string | null): void {
    this.selectedEndId = nodeId;
    this.updatePreviewRoute();
    this.emitTelemetry();
    this.render();
  }

  clearSelection(): void {
    this.selectedStartId = null;
    this.selectedEndId = null;
    this.previewRoute = null;
    this.emitTelemetry();
    this.render();
  }

  private updatePreviewRoute(): void {
    if (this.selectedStartId && this.selectedEndId && this.selectedStartId !== this.selectedEndId) {
      this.previewRoute = findShortestPath(this.selectedStartId, this.selectedEndId);
    } else {
      this.previewRoute = null;
    }
  }

  dispatch(type: EmergencyUnitType): string | null {
    if (!this.selectedStartId || !this.selectedEndId) return null;
    if (this.selectedStartId === this.selectedEndId) return null;

    const unitId = this.vehicleManager.dispatchEmergency(
      type,
      this.selectedStartId,
      this.selectedEndId,
      this.transactionManager,
    );

    this.selectedStartId = null;
    this.selectedEndId = null;
    this.previewRoute = null;
    this.emitTelemetry();
    this.render();
    return unitId;
  }

  triggerDeadlockDemo(): void {
    if (!this.vehicleManager.solutionEnabled) {
      this.setSolutionEnabled(true);
    }
    const unitA = this.vehicleManager.dispatchEmergency(
      'ambulance',
      'int_42nd_7th', // Times Square
      'int_34th_5th', // Empire State Building
      this.transactionManager,
    );
    const unitB = this.vehicleManager.dispatchEmergency(
      'police',
      'int_34th_5th', // Empire State Building
      'int_42nd_7th', // Times Square
      this.transactionManager,
    );

    if (unitA && unitB) {
      const txA = `tx_${unitA}`;
      const txB = `tx_${unitB}`;
      this.transactionManager.addLog(
        `[DEMO] Opposing dispatches (${unitA} P1 vs ${unitB} P3) competing at Bryant Park & Herald Sq.`,
        'warning',
        'deadlock',
      );
      const interX = 'int_42nd_6th';
      const interY = 'int_34th_6th';
      const txObjA = this.transactionManager.activeTransactions.get(txA);
      const txObjB = this.transactionManager.activeTransactions.get(txB);
      if (txObjA && txObjB) {
        for (const id of [interX, interY]) {
          const prevOwnerId = this.transactionManager.locks.get(id);
          if (prevOwnerId) {
            this.transactionManager.activeTransactions.get(prevOwnerId)?.lockedIntersections.delete(id);
            this.transactionManager.locks.delete(id);
          }
        }
        txObjA.status = 'running';
        txObjA.waitingForIntersection = null;
        txObjB.status = 'running';
        txObjB.waitingForIntersection = null;

        this.transactionManager.acquireLock(txA, interX);
        this.transactionManager.acquireLock(txB, interY);
        this.transactionManager.acquireLock(txA, interY);
        this.transactionManager.acquireLock(txB, interX);
      }
    }

    this.emitTelemetry();
    this.render();
  }

  render(): void {
    const ctx = this.ctx;
    if (!ctx) return;

    ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    ctx.fillStyle = '#cbe3f2';
    ctx.fillRect(0, 0, this.cssWidth, this.cssHeight);

    ctx.save();
    ctx.translate(this.panX, this.panY);
    ctx.scale(this.zoom, this.zoom);

    const basemap = this.ensureBasemap();
    if (basemap) {
      ctx.drawImage(basemap, -260, -260);
    }

    this.drawCorridors(ctx);
    this.drawCalmSignals(ctx);
    this.drawSelectionRings(ctx);
    this.drawMissionEffects(ctx);
    this.drawVehicles(ctx);
    this.drawOffRoadLandmarkPins(ctx);

    ctx.restore();
  }

  private drawEdgeCurve(ctx: CanvasRenderingContext2D, edge: CityEdge): void {
    const p0 = edge.polyline[0];
    const p1 = edge.polyline[edge.polyline.length - 1];
    ctx.beginPath();
    ctx.moveTo(p0[0], p0[1]);
    ctx.lineTo(p1[0], p1[1]);
    ctx.stroke();
  }

  private drawCorridors(ctx: CanvasRenderingContext2D): void {
    // Active emergency routes with truthful per-segment states
    for (const tx of this.transactionManager.activeTransactions.values()) {
      if (tx.status !== 'running' && tx.status !== 'waiting') continue;
      for (let i = 0; i < tx.route.length - 1; i++) {
        const edge = EDGE_MAP.get(`${tx.route[i]}_to_${tx.route[i + 1]}`);
        if (!edge) continue;

        ctx.save();
        ctx.lineCap = 'round';
        if (i < tx.currentPathIndex) {
          ctx.strokeStyle = 'rgba(100, 116, 139, 0.25)';
          ctx.lineWidth = 4;
          this.drawEdgeCurve(ctx, edge);
        } else {
          const decision = this.lastPreemptions.get(edge.to);
          const isOwned = this.transactionManager.locks.get(edge.to) === tx.id;
          if (isOwned && decision?.stage === 'preempting') {
            ctx.strokeStyle = 'rgba(16, 185, 129, 0.28)';
            ctx.lineWidth = 20;
            this.drawEdgeCurve(ctx, edge);
            ctx.strokeStyle = '#059669';
            ctx.lineWidth = 3;
            ctx.setLineDash([8, 10]);
            ctx.lineDashOffset = this.dashPhase;
            this.drawEdgeCurve(ctx, edge);
          } else if (isOwned && decision?.stage === 'armed') {
            ctx.strokeStyle = 'rgba(245, 158, 11, 0.25)';
            ctx.lineWidth = 14;
            this.drawEdgeCurve(ctx, edge);
            ctx.strokeStyle = '#d97706';
            ctx.lineWidth = 2.4;
            ctx.setLineDash([6, 8]);
            this.drawEdgeCurve(ctx, edge);
          } else {
            ctx.strokeStyle = 'rgba(37, 99, 235, 0.48)';
            ctx.lineWidth = 2.5;
            ctx.setLineDash([4, 6]);
            this.drawEdgeCurve(ctx, edge);
          }
        }
        ctx.restore();
      }
    }

    // Also show simple amber dashed route for baseline EVs (no locks, no preemption)
    if (!this.vehicleManager.solutionEnabled) {
      for (const v of this.vehicleManager.vehicles) {
        if (v.type === 'civilian') continue;
        ctx.save();
        ctx.strokeStyle = 'rgba(220, 38, 38, 0.45)';
        ctx.lineWidth = 2.5;
        ctx.setLineDash([5, 6]);
        for (let i = v.currentPathIndex; i < v.path.length - 1; i++) {
          const edge = EDGE_MAP.get(`${v.path[i]}_to_${v.path[i + 1]}`);
          if (edge) this.drawEdgeCurve(ctx, edge);
        }
        ctx.restore();
      }
    }

    // Route selection preview
    if (this.previewRoute && this.previewRoute.length >= 2) {
      ctx.save();
      ctx.lineCap = 'round';
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.92)';
      ctx.lineWidth = 11;
      for (let i = 0; i < this.previewRoute.length - 1; i++) {
        const edge = EDGE_MAP.get(`${this.previewRoute[i]}_to_${this.previewRoute[i + 1]}`);
        if (edge) this.drawEdgeCurve(ctx, edge);
      }
      ctx.strokeStyle = '#2563eb';
      ctx.lineWidth = 6.5;
      for (let i = 0; i < this.previewRoute.length - 1; i++) {
        const edge = EDGE_MAP.get(`${this.previewRoute[i]}_to_${this.previewRoute[i + 1]}`);
        if (edge) this.drawEdgeCurve(ctx, edge);
      }
      ctx.restore();
    }
  }

  /**
   * Minimal calm signal stop bars (no flickering G 3s / A 2s text across the city).
   * Only active emergency intersections show a steady whole-second pill (`HOLD` / `CLEAR`).
   */
  private drawCalmSignals(ctx: CanvasRenderingContext2D): void {
    for (const [intersectionId, signal] of this.signalManager.signals) {
      const node = NODE_MAP.get(intersectionId);
      if (!node) continue;

      for (const edgeId of signal.incomingEdges) {
        const edge = EDGE_MAP.get(edgeId);
        if (!edge) continue;

        const stop = sampleEdgePoint(edge, Math.max(0, edge.weight - 14));
        const px = -Math.sin(stop.angle);
        const py = Math.cos(stop.angle);
        const halfW = edge.lanes === 4 ? 9.5 : 5.5;

        let color = '#e11d48'; // subtle muted red
        if (isEdgeGreenForSignal(signal, edgeId)) {
          color = signal.state === 'OVERRIDE_GREEN' ? '#059669' : '#16a34a';
        } else if (isEdgeAmberForSignal(signal, edgeId)) {
          color = '#d97706';
        } else if (signal.state === 'ALL_RED') {
          color = '#991b1b';
        }

        ctx.strokeStyle = color;
        ctx.lineWidth = 3;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(stop.x - halfW * px, stop.y - halfW * py);
        ctx.lineTo(stop.x + halfW * px, stop.y + halfW * py);
        ctx.stroke();
      }

      // Steady whole-second pill strictly for active emergency intersections.
      if (signal.preemption) {
        const isPre = signal.preemption.stage === 'preempting';
        const secs = Math.max(0, Math.ceil(signal.preemption.etaSec));
        const label = isPre ? `CLEAR ${secs}s` : `HOLD ${secs}s`;
        const bg = isPre ? '#059669' : '#d97706';

        ctx.fillStyle = isPre ? 'rgba(16, 185, 129, 0.22)' : 'rgba(245, 158, 11, 0.22)';
        ctx.beginPath();
        ctx.arc(node.x, node.y, 16, 0, Math.PI * 2);
        ctx.fill();

        ctx.font = 'bold 8px ui-monospace, SFMono-Regular, monospace';
        const tw = ctx.measureText(label).width + 8;
        ctx.fillStyle = bg;
        ctx.beginPath();
        ctx.roundRect(node.x - tw / 2, node.y - 24, tw, 12.5, 3.5);
        ctx.fill();
        ctx.fillStyle = '#ffffff';
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText(label, node.x, node.y - 17.5);
      } else if (this.hoveredNodeId === node.id) {
        ctx.fillStyle = 'rgba(37, 99, 235, 0.16)';
        ctx.beginPath();
        ctx.arc(node.x, node.y, 13, 0, Math.PI * 2);
        ctx.fill();
      }
    }
  }

  private drawMissionEffects(ctx: CanvasRenderingContext2D): void {
    for (const effect of this.missionEffects) {
      ctx.strokeStyle = `rgba(16, 185, 129, ${effect.opacity.toFixed(3)})`;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.arc(effect.x, effect.y, effect.radius, 0, Math.PI * 2);
      ctx.stroke();
    }
  }

  private drawSelectionRings(ctx: CanvasRenderingContext2D): void {
    const drawRing = (nodeId: string | null, color: string) => {
      if (!nodeId) return;
      const node = NODE_MAP.get(nodeId);
      if (!node) return;
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.8;
      ctx.setLineDash([4, 3]);
      ctx.beginPath();
      ctx.arc(node.x, node.y, 16, 0, Math.PI * 2);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
    };
    drawRing(this.selectedStartId, '#2563eb');
    drawRing(this.selectedEndId, '#ea580c');
  }

  /**
   * Renders every landmark cleanly OFF the road inside its adjacent block or park,
   * tethered to its exact intersection entrance by a delicate stem and curb dot.
   */
  private drawOffRoadLandmarkPins(ctx: CanvasRenderingContext2D): void {
    for (const node of LANDMARK_NODES) {
      const pin = getLandmarkPinCoords(node);
      const isSelectedStart = this.selectedStartId === node.id;
      const isSelectedEnd = this.selectedEndId === node.id;
      const isHovered = this.hoveredNodeId === node.id;
      const color = isSelectedStart
        ? '#2563eb'
        : isSelectedEnd
          ? '#ea580c'
          : (GLYPH_COLORS[node.glyph ?? 'plaza'] ?? '#334155');

      // Delicate leader stem from intersection curb to off-road badge
      ctx.strokeStyle = 'rgba(71, 85, 105, 0.55)';
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      ctx.moveTo(node.x, node.y);
      ctx.lineTo(pin.x, pin.y);
      ctx.stroke();

      // Tiny intersection anchor dot
      ctx.fillStyle = color;
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.arc(node.x, node.y, 3.6, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      // Subtle hover halo behind off-road badge
      if (isHovered || isSelectedStart || isSelectedEnd) {
        ctx.fillStyle = isSelectedEnd
          ? 'rgba(234, 88, 12, 0.2)'
          : 'rgba(37, 99, 235, 0.2)';
        ctx.beginPath();
        ctx.arc(pin.x, pin.y, 16, 0, Math.PI * 2);
        ctx.fill();
      }

      // Off-road circular badge
      ctx.fillStyle = color;
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.arc(pin.x, pin.y, 10, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      drawLandmarkGlyph(ctx, node.glyph ?? 'plaza', pin.x, pin.y);

      // Crisp pill label tucked neatly beneath badge
      const label = node.shortLabel ?? node.name;
      ctx.font = '600 8.5px system-ui, -apple-system, sans-serif';
      const tw = ctx.measureText(label).width + 8;
      ctx.fillStyle = 'rgba(255, 255, 255, 0.94)';
      ctx.strokeStyle = isSelectedStart
        ? '#2563eb'
        : isSelectedEnd
          ? '#ea580c'
          : isHovered
            ? '#2563eb'
            : '#cbd5e1';
      ctx.lineWidth = 0.9;
      ctx.beginPath();
      ctx.roundRect(pin.x - tw / 2, pin.y + 11.5, tw, 13.5, 3.5);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = '#0f172a';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(label, pin.x, pin.y + 18.5);
    }
  }

  private drawVehicles(ctx: CanvasRenderingContext2D): void {
    for (const vehicle of this.vehicleManager.vehicles) {
      ctx.save();
      ctx.globalAlpha = vehicle.opacity;
      ctx.translate(vehicle.x, vehicle.y);
      ctx.rotate(vehicle.angle);

      if (vehicle.type === 'civilian') {
        ctx.fillStyle = vehicle.isEvacuating ? '#0284c7' : '#3b82f6';
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.roundRect(-5.2, -3.1, 10.4, 6.2, 2.4);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = 'rgba(255, 255, 255, 0.78)';
        ctx.fillRect(1.5, -1.9, 1.9, 3.8);
      } else {
        const blink = this.reducedMotion ? true : vehicle.blinkState;
        let fill = '#dc2626';
        let glow = 'rgba(220, 38, 38, 0.25)';
        if (vehicle.type === 'ambulance') {
          fill = blink ? '#dc2626' : '#ef4444';
        } else if (vehicle.type === 'fire') {
          fill = blink ? '#ea580c' : '#f97316';
          glow = 'rgba(234, 88, 12, 0.25)';
        } else {
          fill = blink ? '#dc2626' : '#2563eb';
          glow = blink ? 'rgba(220, 38, 38, 0.25)' : 'rgba(37, 99, 235, 0.25)';
        }

        ctx.fillStyle = glow;
        ctx.beginPath();
        ctx.arc(0, 0, 12.5, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = fill;
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.roundRect(-8, -4.8, 16, 9.6, 3.6);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = '#ffffff';
        ctx.fillRect(-1.4, -2.8, 2.8, 5.6);
      }

      ctx.restore();
    }
  }
}
