// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

'use client';

import type { CSSProperties, PointerEvent } from 'react';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import CollapsibleCard from '@/components/CollapsibleCard';
import ReferenceTabs from '@/components/ReferenceTabs';
import ToastRegion, { type ToastMessage } from '@/components/ToastRegion';
import { runBaselineVsAvenComparison, type ComparisonReport } from '@/lib/simulation/benchmark';
import { SimulationEngine, type HoverInfo, type TelemetrySnapshot } from '@/lib/simulation/engine';
import { LANDMARK_NODES, getNodeDisplayName } from '@/lib/simulation/graph';
import type { EmergencyUnitType, IsolationLevel, LogCategory, LockLog } from '@/lib/simulation/locks';
import type { SignalControllerMode } from '@/lib/simulation/signals';

type LogFilter = 'all' | LogCategory;

const INITIAL_TELEMETRY: TelemetrySnapshot = {
  civilianCount: 0,
  emergencyCount: 0,
  activeLocks: 0,
  deadlocksResolved: 0,
  commitsCompleted: 0,
  conflictsWarned: 0,
  startNode: '',
  endNode: '',
  previewDistance: 0,
  previewHops: 0,
  activeTransactions: [],
  recentMissions: [],
  isPaused: false,
  zoomPercent: 90,
  signalMode: 'ml',
  solutionEnabled: true,
  mlDecisions: 0,
  lastGreenSec: 14,
  avgGreenSec: 0,
  armedCount: 0,
  preemptingCount: 0,
};

function sliderVars(value: number, min: number, max: number): CSSProperties {
  return {
    '--control-value': String(value),
    '--attr-min': String(min),
    '--attr-max': String(max),
  } as CSSProperties;
}

const LOG_COLOR: Readonly<Record<LockLog['type'], string>> = {
  info: 'text-[#a8c7fa]',
  success: 'text-[#6dd58c]',
  warning: 'text-[#ffb951]',
  error: 'text-[#f2b8b5]',
};

const UNIT_BADGE: Readonly<Record<EmergencyUnitType, { label: string; className: string }>> = {
  police: { label: 'Police', className: 'bg-[#d3e3fd] text-[#041e49]' },
  fire: { label: 'Fire', className: 'bg-[#ffddb3] text-[#2e1500]' },
  ambulance: { label: 'Ambulance', className: 'bg-[#f9dedc] text-[#410e0b]' },
};

export default function Dashboard() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const engineRef = useRef<SimulationEngine | null>(null);
  const toastIdRef = useRef(1);

  const [isDispatchOpen, setIsDispatchOpen] = useState(true);
  const [isSettingsOpen, setIsSettingsOpen] = useState(false);
  const [isLegendOpen, setIsLegendOpen] = useState(false);
  const [isTxOpen, setIsTxOpen] = useState(true);
  const [isConsoleOpen, setIsConsoleOpen] = useState(false);
  const [isRefOpen, setIsRefOpen] = useState(false);

  const [telemetry, setTelemetry] = useState<TelemetrySnapshot>(INITIAL_TELEMETRY);
  const [comparison, setComparison] = useState<ComparisonReport | null>(null);
  const [logs, setLogs] = useState<readonly LockLog[]>([]);
  const [logFilter, setLogFilter] = useState<LogFilter>('all');
  const [hoverInfo, setHoverInfo] = useState<HoverInfo | null>(null);
  const [toasts, setToasts] = useState<ToastMessage[]>([]);

  const [spawnRate, setSpawnRate] = useState(1.2);
  const [lockTimeout, setLockTimeout] = useState(15);
  const [deadlockTimeout, setDeadlockTimeout] = useState(30);
  const [simSpeed, setSimSpeed] = useState(1.0);
  const [isolationLevel, setIsolationLevel] = useState<IsolationLevel>('SERIALIZABLE');
  const [signalMode, setSignalMode] = useState<SignalControllerMode>('ml');
  const [solutionEnabled, setSolutionEnabled] = useState(true);
  const [timeStr, setTimeStr] = useState('--:--:--');

  const pushToast = useCallback((title: string, body: string, tone: ToastMessage['tone']) => {
    const id = toastIdRef.current++;
    setToasts((prev) => [...prev.slice(-2), { id, title, body, tone }]);
  }, []);

  const dismissToast = useCallback((id: number) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  useEffect(() => {
    const updateClock = () => setTimeStr(new Date().toTimeString().slice(0, 8));
    updateClock();
    const clockInterval = window.setInterval(updateClock, 1000);

    const canvas = canvasRef.current;
    if (!canvas) return () => window.clearInterval(clockInterval);

    const engine = new SimulationEngine();
    engineRef.current = engine;

    const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    engine.reducedMotion = motionQuery.matches;
    const handleMotionChange = (event: MediaQueryListEvent) => {
      engine.reducedMotion = event.matches;
      engine.render();
    };
    motionQuery.addEventListener('change', handleMotionChange);

    engine.onTelemetry = (snapshot) => {
      setTelemetry(snapshot);
      setSolutionEnabled(snapshot.solutionEnabled);
      setSignalMode(snapshot.signalMode);
    };
    engine.onLogsChange = () => setLogs([...engine.transactionManager.getLogs()]);
    engine.onHoverChange = (info) => setHoverInfo(info);

    engine.vehicleManager.spawnRatePerSec = spawnRate;
    engine.transactionManager.lockTimeoutMs = lockTimeout * 1000;
    engine.transactionManager.deadlockTimeoutMs = deadlockTimeout * 1000;
    engine.vehicleManager.speedMultiplier = simSpeed;
    engine.transactionManager.isolationLevel = isolationLevel;
    engine.signalManager.setMode(signalMode);
    engine.vehicleManager.solutionEnabled = solutionEnabled;

    engine.setCanvas(canvas);
    engine.start();
    setLogs([...engine.transactionManager.getLogs()]);

    const resizeObserver = new ResizeObserver((entries) => {
      const entry = entries[0];
      if (!entry) return;
      engine.resize(entry.contentRect.width, entry.contentRect.height);
    });
    resizeObserver.observe(canvas);

    const handleWheel = (event: WheelEvent) => {
      event.preventDefault();
      engine.handleWheel(event.deltaY, event.clientX, event.clientY, canvas.getBoundingClientRect());
    };
    canvas.addEventListener('wheel', handleWheel, { passive: false });

    return () => {
      canvas.removeEventListener('wheel', handleWheel);
      resizeObserver.disconnect();
      motionQuery.removeEventListener('change', handleMotionChange);
      engine.stop();
      engineRef.current = null;
      window.clearInterval(clockInterval);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (engineRef.current) engineRef.current.vehicleManager.spawnRatePerSec = spawnRate;
  }, [spawnRate]);

  useEffect(() => {
    if (engineRef.current) engineRef.current.transactionManager.lockTimeoutMs = lockTimeout * 1000;
  }, [lockTimeout]);

  useEffect(() => {
    if (engineRef.current) engineRef.current.transactionManager.deadlockTimeoutMs = deadlockTimeout * 1000;
  }, [deadlockTimeout]);

  useEffect(() => {
    if (engineRef.current) engineRef.current.vehicleManager.speedMultiplier = simSpeed;
  }, [simSpeed]);

  const handleSolutionToggle = (nextEnabled: boolean) => {
    setSolutionEnabled(nextEnabled);
    engineRef.current?.setSolutionEnabled(nextEnabled);
    pushToast(
      nextEnabled ? 'aven active' : 'Baseline (No Solution) active',
      nextEnabled
        ? 'ETA-gated preemption, ML 2-phase signals, and corridor locks are ON.'
        : 'Fixed 16s signals with NO preemption — emergency units obey red lights.',
      nextEnabled ? 'success' : 'warning',
    );
  };

  const handleRunComparison = () => {
    const startId =
      telemetry.startNode && telemetry.endNode && telemetry.startNode !== telemetry.endNode
        ? telemetry.startNode
        : 'int_59th_10th';
    const endId =
      telemetry.startNode && telemetry.endNode && telemetry.startNode !== telemetry.endNode
        ? telemetry.endNode
        : 'int_34th_1st';
    setComparison(runBaselineVsAvenComparison(startId, endId, 'ambulance', 2027));
  };

  const handleIsolationChange = (nextLevel: IsolationLevel) => {
    setIsolationLevel(nextLevel);
    engineRef.current?.transactionManager.setIsolationLevel(nextLevel);
    pushToast(
      `${nextLevel.replace('_', ' ')} enabled`,
      nextLevel === 'SERIALIZABLE'
        ? '2-hop sliding corridor locking and deadlock detection active.'
        : nextLevel === 'REPEATABLE_READ'
          ? '1-hop row locks held while crossing.'
          : 'Blocking waits bypassed; overlaps log conflict anomalies.',
      nextLevel === 'READ_COMMITTED' ? 'warning' : 'info',
    );
  };

  const handleSignalModeChange = (nextMode: SignalControllerMode) => {
    setSignalMode(nextMode);
    engineRef.current?.setSignalMode(nextMode);
  };

  const handleDispatch = (type: EmergencyUnitType) => {
    const unitId = engineRef.current?.dispatch(type);
    if (unitId) {
      pushToast(
        `Dispatched ${unitId}`,
        solutionEnabled
          ? `${UNIT_BADGE[type].label} corridor reserved (${isolationLevel}, ETA-gated).`
          : `${UNIT_BADGE[type].label} running WITHOUT preemption (baseline test).`,
        solutionEnabled ? 'success' : 'warning',
      );
    }
  };

  const handleDemoDeadlock = () => {
    setIsConsoleOpen(true);
    engineRef.current?.triggerDeadlockDemo();
    pushToast(
      'Deadlock scenario triggered',
      'Watch the SQL Console for cycle detection, rollback, and alternate-route detour.',
      'warning',
    );
  };

  const handlePointerDown = (event: PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas || !engineRef.current) return;
    canvas.setPointerCapture(event.pointerId);
    engineRef.current.handlePointerDown(event.clientX, event.clientY, canvas.getBoundingClientRect());
  };

  const handlePointerMove = (event: PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas || !engineRef.current) return;
    engineRef.current.handlePointerMove(event.clientX, event.clientY, canvas.getBoundingClientRect());
  };

  const handlePointerUp = (event: PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas || !engineRef.current) return;
    if (canvas.hasPointerCapture(event.pointerId)) canvas.releasePointerCapture(event.pointerId);
    engineRef.current.handlePointerUp(event.clientX, event.clientY, canvas.getBoundingClientRect());
  };

  const filteredLogs = useMemo(() => {
    if (logFilter === 'all') return logs;
    return logs.filter((entry) => entry.category === logFilter);
  }, [logs, logFilter]);

  const canDispatch =
    Boolean(telemetry.startNode) &&
    Boolean(telemetry.endNode) &&
    telemetry.startNode !== telemetry.endNode;

  return (
    <main className="relative h-screen w-screen overflow-hidden bg-[#cbe3f2] text-[#1b1f26]">
      {/* Full-Bleed Calm Procedural Midtown Manhattan Map */}
      <div className="absolute inset-0">
        <canvas
          ref={canvasRef}
          role="img"
          aria-label="aven interactive Midtown Manhattan test harness with off-road landmark pins and calm 2-phase traffic signals."
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
          onPointerLeave={() => setHoverInfo(null)}
          className={`aven-canvas block h-full w-full touch-none ${
            hoverInfo ? 'cursor-pointer' : 'cursor-grab active:cursor-grabbing'
          }`}
        />
      </div>

      {/* M3 Rich Hover Card */}
      {hoverInfo && (
        <div
          aria-hidden="true"
          style={{
            left: `min(${hoverInfo.screenX + 16}px, calc(100vw - 18.5rem))`,
            top: Math.max(hoverInfo.screenY - 88, 78),
          }}
          className="m3-dialog pointer-events-none fixed z-30 w-64 rounded-[20px] px-3.5 py-2.5 text-[11px]"
        >
          <p className="font-bold text-[#1b1f26]">{hoverInfo.name}</p>
          <p className="font-mono text-[9.5px] text-[#74777f]">{hoverInfo.coordsLabel}</p>
          <div className="mt-1.5 flex items-center gap-1.5">
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                hoverInfo.preemptionStage === 'preempting'
                  ? 'bg-[#c4eed0] text-[#072711]'
                  : hoverInfo.preemptionStage === 'armed'
                    ? 'bg-[#ffddb3] text-[#2e1500]'
                    : 'bg-[#e8eef6] text-[#1b1f26]'
              }`}
            >
              {hoverInfo.phaseLabel}
            </span>
          </div>
          <p className="mt-1 text-[10.5px] text-[#44474f]">{hoverInfo.analysisText}</p>
          <p className="mt-1.5 border-t border-[#e8eef6] pt-1 text-[10px] font-medium text-[#74777f]">
            {hoverInfo.isLocked ? `Lock owner: ${hoverInfo.lockOwner}` : hoverInfo.roleHint}
          </p>
        </div>
      )}

      {/* M3 Snackbar Region */}
      <ToastRegion toasts={toasts} onDismiss={dismissToast} />

      {/* M3 Expressive Dialog: Without aven vs With aven */}
      {comparison && (
        <div
          role="dialog"
          aria-label="Without aven versus With aven comparison"
          className="m3-dialog fixed top-20 left-1/2 z-40 w-[min(29rem,calc(100vw-2rem))] -translate-x-1/2 rounded-[28px] p-5"
        >
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-[10.5px] font-bold uppercase tracking-[0.08em] text-[#0b57d0]">
                Paired Benchmark
              </p>
              <h2 className="mt-0.5 text-base font-bold text-[#1b1f26]">
                Without aven vs With aven
              </h2>
              <p className="mt-0.5 text-[11.5px] text-[#44474f]">
                {comparison.startName.split(' (')[0]} to {comparison.endName.split(' (')[0]} ·{' '}
                {comparison.distanceKm.toFixed(2)} km ({comparison.unitType})
              </p>
            </div>
            <button
              type="button"
              onClick={() => setComparison(null)}
              aria-label="Close comparison"
              className="m3-press flex h-8 w-8 cursor-pointer items-center justify-center rounded-full bg-[#f0f4f9] text-[#44474f] hover:bg-[#e1e7f0]"
            >
              ×
            </button>
          </div>

          <div className="mt-4 space-y-3 text-xs tabular-nums">
            <div className="rounded-2xl bg-[#f9dedc]/45 p-3">
              <div className="mb-1.5 flex justify-between font-semibold text-[#410e0b]">
                <span>Without aven (Fixed 16s)</span>
                <span className="font-mono font-bold">
                  {comparison.baseline.travelTimeSec.toFixed(1)}s · {comparison.baseline.redLightStops} stops
                </span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#f9dedc]">
                <div className="h-full w-full rounded-full bg-[#b3261e]" />
              </div>
              <p className="mt-1 text-[10.5px] text-[#410e0b]/80">
                Stopped at red lights &amp; queues: {comparison.baseline.stoppedSec.toFixed(1)}s
              </p>
            </div>

            <div className="rounded-2xl bg-[#c4eed0]/50 p-3">
              <div className="mb-1.5 flex justify-between font-semibold text-[#072711]">
                <span>With aven (ML + ETA Preemption)</span>
                <span className="font-mono font-bold">
                  {comparison.aven.travelTimeSec.toFixed(1)}s · {comparison.aven.redLightStops} stops
                </span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#c4eed0]">
                <div
                  className="h-full rounded-full bg-[#146c2e]"
                  style={{
                    width: `${Math.max(
                      6,
                      Math.min(
                        100,
                        (comparison.aven.travelTimeSec /
                          Math.max(0.1, comparison.baseline.travelTimeSec)) *
                          100,
                      ),
                    )}%`,
                  }}
                />
              </div>
              <p className="mt-1 text-[10.5px] text-[#072711]/80">
                Stopped at red lights &amp; queues: {comparison.aven.stoppedSec.toFixed(1)}s
              </p>
            </div>

            <div className="flex items-center justify-between rounded-full bg-[#d3e3fd] px-4 py-2.5 text-[#041e49]">
              <span className="font-bold">Practical Time Saved</span>
              <span className="font-mono font-extrabold">
                {comparison.timeSavedSec > 0
                  ? `${comparison.timeSavedSec.toFixed(1)}s (${comparison.speedupPercent.toFixed(1)}% faster)`
                  : 'Even'}
              </span>
            </div>
          </div>

          <p className="mt-3 text-[10px] text-[#74777f]">
            Computed live via deterministic paired runs (seed 2027) on identical Midtown traffic.
          </p>
        </div>
      )}

      {/* Material 3 Expressive Floating Pill Top App Bar */}
      <header className="m3-surface absolute top-3 left-3 right-3 z-20 flex flex-wrap items-center justify-between gap-2.5 rounded-full px-3.5 py-2">
        <div className="flex items-center gap-3 pl-0.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#0b57d0] shadow-sm">
            <svg viewBox="0 0 64 64" className="h-5 w-5" aria-hidden="true">
              <rect x="27" y="8" width="10" height="48" rx="3" fill="#ffffff" fillOpacity="0.32" />
              <rect x="8" y="27" width="48" height="10" rx="3" fill="#ffffff" fillOpacity="0.32" />
              <rect x="30.5" y="10" width="3" height="44" rx="1.5" fill="#c4eed0" />
              <rect x="10" y="30.5" width="44" height="3" rx="1.5" fill="#ffffff" fillOpacity="0.9" />
              <circle cx="32" cy="32" r="9.5" fill="#041e49" stroke="#ffffff" strokeWidth="2.4" />
              <circle cx="32" cy="32" r="4" fill="#6dd58c" />
            </svg>
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-[15px] font-extrabold tracking-tight text-[#1b1f26]">
                aven
              </h1>
              <span
                className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[10px] font-bold tracking-wide ${
                  solutionEnabled
                    ? 'bg-[#c4eed0] text-[#072711]'
                    : 'bg-[#f9dedc] text-[#410e0b]'
                }`}
              >
                <span className="relative flex h-1.5 w-1.5" aria-hidden="true">
                  {solutionEnabled && !telemetry.isPaused && (
                    <span className="m3-live-ring absolute inline-flex h-full w-full rounded-full bg-[#146c2e]" />
                  )}
                  <span
                    className={`relative inline-flex h-1.5 w-1.5 rounded-full ${
                      solutionEnabled ? 'bg-[#146c2e]' : 'bg-[#b3261e]'
                    }`}
                  />
                </span>
                {solutionEnabled ? 'Active' : 'Baseline'}
              </span>
            </div>
            <p className="text-[10.5px] font-medium text-[#44474f]">
              Midtown Manhattan · ETA-Gated Signals &amp; Corridor Locks
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {/* M3 Segmented Pill Button */}
          <div
            role="group"
            aria-label="System mode"
            className="flex rounded-full bg-[#e8eef6] p-1 text-[11px] font-semibold"
          >
            <button
              type="button"
              aria-pressed={solutionEnabled}
              onClick={() => handleSolutionToggle(true)}
              className={`m3-press cursor-pointer rounded-full px-3 py-1 ${
                solutionEnabled
                  ? 'bg-[#0b57d0] text-white shadow-sm'
                  : 'text-[#44474f] hover:text-[#1b1f26]'
              }`}
            >
              aven
            </button>
            <button
              type="button"
              aria-pressed={!solutionEnabled}
              onClick={() => handleSolutionToggle(false)}
              className={`m3-press cursor-pointer rounded-full px-3 py-1 ${
                !solutionEnabled
                  ? 'bg-[#b3261e] text-white shadow-sm'
                  : 'text-[#44474f] hover:text-[#1b1f26]'
              }`}
            >
              No Solution
            </button>
          </div>

          {/* M3 Filled Tonal Button */}
          <button
            type="button"
            onClick={handleRunComparison}
            className="m3-press min-h-9 cursor-pointer rounded-full bg-[#c2e7ff] px-3.5 py-1.5 text-[11.5px] font-semibold text-[#001d35] hover:bg-[#b1dcfb] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#0b57d0]"
          >
            Compare A/B
          </button>

          {/* M3 Filter Chip Style Selectors */}
          <div className="hidden items-center gap-1.5 rounded-full bg-[#f0f4f9] px-3 py-1.5 text-[11px] xl:flex">
            <label htmlFor="isolation-select" className="font-medium text-[#44474f]">
              Lock
            </label>
            <select
              id="isolation-select"
              value={isolationLevel}
              onChange={(e) => handleIsolationChange(e.target.value as IsolationLevel)}
              className="cursor-pointer bg-transparent font-bold text-[#1b1f26] focus-visible:outline-2 focus-visible:outline-[#0b57d0]"
            >
              <option value="SERIALIZABLE">SERIALIZABLE</option>
              <option value="REPEATABLE_READ">REPEATABLE</option>
              <option value="READ_COMMITTED">READ COMMITTED</option>
            </select>
          </div>

          <div className="hidden items-center gap-1.5 rounded-full bg-[#f0f4f9] px-3 py-1.5 text-[11px] md:flex">
            <label htmlFor="signal-mode-select" className="font-medium text-[#44474f]">
              Signals
            </label>
            <select
              id="signal-mode-select"
              value={signalMode}
              onChange={(e) => handleSignalModeChange(e.target.value as SignalControllerMode)}
              className="cursor-pointer bg-transparent font-bold text-[#1b1f26] focus-visible:outline-2 focus-visible:outline-[#0b57d0]"
            >
              <option value="ml">ML Adaptive</option>
              <option value="rule">Rule</option>
              <option value="fixed">Fixed 16s</option>
            </select>
          </div>

          {/* M3 Outlined Pill Buttons */}
          <button
            type="button"
            onClick={() => engineRef.current?.togglePause()}
            className="m3-press min-h-9 cursor-pointer rounded-full border border-[#c4c7d0] bg-white px-3.5 py-1.5 text-[11.5px] font-semibold text-[#1b1f26] hover:bg-[#f0f4f9]"
          >
            {telemetry.isPaused ? 'Resume' : 'Pause'}
          </button>

          <button
            type="button"
            onClick={() => engineRef.current?.resetSimulation()}
            className="m3-press min-h-9 cursor-pointer rounded-full border border-[#c4c7d0] bg-white px-3 py-1.5 text-[11.5px] font-semibold text-[#44474f] hover:bg-[#f0f4f9] hover:text-[#1b1f26]"
          >
            Reset
          </button>

          <span className="hidden rounded-full bg-[#f0f4f9] px-3 py-1.5 font-mono text-[11px] font-semibold tabular-nums text-[#1b1f26] sm:inline">
            {timeStr}
          </span>
        </div>
      </header>

      {/* Left M3 Expressive Control Rail */}
      <aside
        aria-label="Dispatch and simulation controls"
        className="absolute top-[5rem] left-3 z-20 flex max-h-[calc(100vh-8.75rem)] w-[min(16.25rem,calc(100vw-1.5rem))] flex-col gap-2.5 overflow-y-auto pr-0.5"
      >
        <CollapsibleCard
          id="dispatch"
          title="Dispatch"
          isOpen={isDispatchOpen}
          onToggle={() => setIsDispatchOpen((open) => !open)}
        >
          <div className="space-y-2.5">
            <div>
              <label htmlFor="start-node-select" className="mb-1 block text-[11px] font-semibold text-[#44474f]">
                Start landmark
              </label>
              <select
                id="start-node-select"
                value={telemetry.startNode}
                onChange={(e) => engineRef.current?.selectStart(e.target.value || null)}
                className="w-full cursor-pointer rounded-2xl border border-[#c4c7d0] bg-[#f7f9fc] px-3 py-2 text-[12px] font-medium text-[#1b1f26] focus-visible:outline-2 focus-visible:outline-[#0b57d0]"
              >
                <option value="">Choose or click pin</option>
                {LANDMARK_NODES.map((node) => (
                  <option key={node.id} value={node.id}>
                    {node.shortLabel ?? node.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="end-node-select" className="mb-1 block text-[11px] font-semibold text-[#44474f]">
                Destination
              </label>
              <select
                id="end-node-select"
                value={telemetry.endNode}
                onChange={(e) => engineRef.current?.selectEnd(e.target.value || null)}
                className="w-full cursor-pointer rounded-2xl border border-[#c4c7d0] bg-[#f7f9fc] px-3 py-2 text-[12px] font-medium text-[#1b1f26] focus-visible:outline-2 focus-visible:outline-[#0b57d0]"
              >
                <option value="">Choose or click pin</option>
                {LANDMARK_NODES.map((node) => (
                  <option key={node.id} value={node.id}>
                    {node.shortLabel ?? node.name}
                  </option>
                ))}
              </select>
            </div>

            {telemetry.previewHops > 0 && (
              <div className="flex items-center justify-between rounded-2xl bg-[#d3e3fd] px-3 py-2 text-[11px] text-[#041e49]">
                <span className="font-semibold tabular-nums">
                  {telemetry.previewHops} hops · {(telemetry.previewDistance / 1000).toFixed(2)} km
                </span>
                <button
                  type="button"
                  onClick={() => engineRef.current?.clearSelection()}
                  className="cursor-pointer font-bold hover:underline"
                >
                  Clear
                </button>
              </div>
            )}

            <div className="grid grid-cols-1 gap-1.5 pt-1">
              <button
                type="button"
                disabled={!canDispatch}
                onClick={() => handleDispatch('police')}
                className="m3-press m3-filled-btn flex min-h-10 cursor-pointer items-center justify-between rounded-full bg-[#0b57d0] px-4 py-2 text-[12px] font-semibold text-white shadow-sm hover:bg-[#0842a0]"
              >
                <span>Police</span>
                <span className="rounded-full bg-white/20 px-2 py-0.5 font-mono text-[10px]">P3</span>
              </button>
              <button
                type="button"
                disabled={!canDispatch}
                onClick={() => handleDispatch('fire')}
                className="m3-press m3-filled-btn flex min-h-10 cursor-pointer items-center justify-between rounded-full bg-[#c25100] px-4 py-2 text-[12px] font-semibold text-white shadow-sm hover:bg-[#9c4100]"
              >
                <span>Fire Brigade</span>
                <span className="rounded-full bg-white/20 px-2 py-0.5 font-mono text-[10px]">P2</span>
              </button>
              <button
                type="button"
                disabled={!canDispatch}
                onClick={() => handleDispatch('ambulance')}
                className="m3-press m3-filled-btn flex min-h-10 cursor-pointer items-center justify-between rounded-full bg-[#b3261e] px-4 py-2 text-[12px] font-semibold text-white shadow-sm hover:bg-[#8c1d18]"
              >
                <span>Ambulance</span>
                <span className="rounded-full bg-white/20 px-2 py-0.5 font-mono text-[10px]">P1</span>
              </button>
            </div>

            <button
              type="button"
              onClick={handleDemoDeadlock}
              className="m3-press mt-0.5 flex min-h-9 w-full cursor-pointer items-center justify-center rounded-full bg-[#ffddb3] px-4 py-2 text-[11.5px] font-semibold text-[#2e1500] hover:bg-[#ffd096]"
            >
              Demo Deadlock Cycle
            </button>
          </div>
        </CollapsibleCard>

        <CollapsibleCard
          id="config"
          title="Simulation Config"
          isOpen={isSettingsOpen}
          onToggle={() => setIsSettingsOpen((open) => !open)}
        >
          <div className="space-y-3">
            <div>
              <div className="mb-1 flex items-center justify-between">
                <label htmlFor="spawn-rate-slider" className="text-[11px] font-semibold text-[#44474f]">
                  Traffic Flow
                </label>
                <span className="rounded-full bg-[#e8eef6] px-2 py-0.5 font-mono text-[10.5px] font-bold tabular-nums text-[#0b57d0]">
                  {spawnRate.toFixed(1)}/s
                </span>
              </div>
              <input
                id="spawn-rate-slider"
                type="range"
                min="0.2"
                max="4.0"
                step="0.1"
                value={spawnRate}
                style={sliderVars(spawnRate, 0.2, 4.0)}
                onChange={(e) => setSpawnRate(parseFloat(e.target.value))}
                className="m3-slider"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label htmlFor="speed-slider" className="text-[11px] font-semibold text-[#44474f]">
                  Speed
                </label>
                <span className="rounded-full bg-[#e8eef6] px-2 py-0.5 font-mono text-[10.5px] font-bold tabular-nums text-[#0b57d0]">
                  {simSpeed.toFixed(1)}x
                </span>
              </div>
              <input
                id="speed-slider"
                type="range"
                min="0.5"
                max="3.0"
                step="0.1"
                value={simSpeed}
                style={sliderVars(simSpeed, 0.5, 3.0)}
                onChange={(e) => setSimSpeed(parseFloat(e.target.value))}
                className="m3-slider"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label htmlFor="lock-timeout-slider" className="text-[11px] font-semibold text-[#44474f]">
                  Lock Warning
                </label>
                <span className="rounded-full bg-[#e8eef6] px-2 py-0.5 font-mono text-[10.5px] font-bold tabular-nums text-[#0b57d0]">
                  {lockTimeout}s
                </span>
              </div>
              <input
                id="lock-timeout-slider"
                type="range"
                min="5"
                max="30"
                step="1"
                value={lockTimeout}
                style={sliderVars(lockTimeout, 5, 30)}
                onChange={(e) => setLockTimeout(parseInt(e.target.value, 10))}
                className="m3-slider"
              />
            </div>

            <div>
              <div className="mb-1 flex items-center justify-between">
                <label htmlFor="deadlock-timeout-slider" className="text-[11px] font-semibold text-[#44474f]">
                  Rollback Timeout
                </label>
                <span className="rounded-full bg-[#e8eef6] px-2 py-0.5 font-mono text-[10.5px] font-bold tabular-nums text-[#0b57d0]">
                  {deadlockTimeout}s
                </span>
              </div>
              <input
                id="deadlock-timeout-slider"
                type="range"
                min="10"
                max="60"
                step="1"
                value={deadlockTimeout}
                style={sliderVars(deadlockTimeout, 10, 60)}
                onChange={(e) => setDeadlockTimeout(parseInt(e.target.value, 10))}
                className="m3-slider"
              />
            </div>
          </div>
        </CollapsibleCard>
      </aside>

      {/* Right M3 Telemetry Rail */}
      <aside
        aria-label="Live telemetry"
        className="absolute top-[5rem] right-3 z-20 hidden max-h-[calc(100vh-11rem)] w-56 flex-col gap-2.5 overflow-y-auto lg:flex"
      >
        <section className="m3-surface grid grid-cols-3 gap-1.5 rounded-[22px] p-3">
          <div className="rounded-2xl bg-[#f0f4f9] px-2 py-2 text-center">
            <p className="text-[9px] font-semibold uppercase tracking-wide text-[#44474f]">
              Traffic
            </p>
            <p className="mt-0.5 font-mono text-base font-extrabold tabular-nums text-[#0b57d0]">
              {telemetry.civilianCount}
            </p>
          </div>
          <div className="rounded-2xl bg-[#f9dedc]/70 px-2 py-2 text-center">
            <p className="text-[9px] font-semibold uppercase tracking-wide text-[#410e0b]">
              Units
            </p>
            <p className="mt-0.5 font-mono text-base font-extrabold tabular-nums text-[#b3261e]">
              {telemetry.emergencyCount}
            </p>
          </div>
          <div className="rounded-2xl bg-[#ffddb3]/70 px-2 py-2 text-center">
            <p className="text-[9px] font-semibold uppercase tracking-wide text-[#2e1500]">
              Locks
            </p>
            <p className="mt-0.5 font-mono text-base font-extrabold tabular-nums text-[#8f4e00]">
              {telemetry.activeLocks}
            </p>
          </div>

          <div className="col-span-3 mt-1 flex gap-1.5 text-[10px] font-semibold tabular-nums">
            <span className="flex-1 rounded-full bg-[#ffddb3]/55 px-2.5 py-1 text-center text-[#2e1500]">
              Hold {telemetry.armedCount}
            </span>
            <span className="flex-1 rounded-full bg-[#c4eed0]/75 px-2.5 py-1 text-center text-[#072711]">
              Clear {telemetry.preemptingCount}
            </span>
          </div>

          <div className="col-span-3 flex justify-between px-1.5 pt-1 text-[10px] font-medium tabular-nums text-[#44474f]">
            <span>Done {telemetry.commitsCompleted}</span>
            <span>Deadlocks {telemetry.deadlocksResolved}</span>
          </div>
        </section>

        {telemetry.recentMissions.length > 0 && (
          <section className="m3-surface rounded-[22px] p-3.5">
            <h2 className="text-[11px] font-bold tracking-wide text-[#1b1f26]">Recent Runs</h2>
            <ul className="mt-2 space-y-1.5 text-[10.5px] tabular-nums">
              {telemetry.recentMissions.map((m) => (
                <li
                  key={m.id}
                  className="flex items-center justify-between gap-2 rounded-xl bg-[#f0f4f9] px-2.5 py-1.5"
                >
                  <div className="min-w-0">
                    <p className="truncate font-mono text-[10.5px] font-bold text-[#1b1f26]">
                      {m.id}
                    </p>
                    <p className="text-[9px] font-semibold uppercase text-[#44474f]">
                      {m.withSolution ? 'aven' : 'Baseline'}
                    </p>
                  </div>
                  <span
                    className={`shrink-0 rounded-full px-2 py-0.5 font-mono text-[10px] font-bold ${
                      m.withSolution
                        ? 'bg-[#c4eed0] text-[#072711]'
                        : 'bg-[#f9dedc] text-[#410e0b]'
                    }`}
                  >
                    {m.elapsedSec}s · {m.redLightStops}st
                  </span>
                </li>
              ))}
            </ul>
          </section>
        )}

        {telemetry.activeTransactions.length > 0 && (
          <CollapsibleCard
            id="active-tx"
            title="Active Locks"
            headerBadge={
              <span className="rounded-full bg-[#f9dedc] px-2 py-0.5 font-mono text-[10px] font-bold text-[#410e0b]">
                {telemetry.activeTransactions.length}
              </span>
            }
            isOpen={isTxOpen}
            onToggle={() => setIsTxOpen((open) => !open)}
          >
            <ul className="space-y-1.5">
              {telemetry.activeTransactions.map((tx) => (
                <li key={tx.id} className="rounded-2xl bg-[#f0f4f9] px-3 py-2 text-[10.5px]">
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-bold text-[#1b1f26]">{tx.unitId}</span>
                    <span className={`rounded-full px-2 py-0.5 text-[9px] font-bold ${UNIT_BADGE[tx.unitType].className}`}>
                      P{tx.priority}
                    </span>
                  </div>
                  <p className="mt-0.5 text-[#44474f]">
                    {tx.status.toUpperCase()} · {tx.lockedCount} lock{tx.lockedCount === 1 ? '' : 's'}
                  </p>
                  {tx.waitingFor && (
                    <p className="mt-0.5 text-[#8f4e00]">
                      Wait: {getNodeDisplayName(tx.waitingFor).split(' (')[0]}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          </CollapsibleCard>
        )}

        <CollapsibleCard
          id="legend"
          title="Legend"
          isOpen={isLegendOpen}
          onToggle={() => setIsLegendOpen((open) => !open)}
        >
          <ul className="space-y-1.5 text-[11px] text-[#44474f]">
            <li className="flex items-center gap-2.5">
              <span className="h-2.5 w-4 rounded-full bg-[#3b82f6]" aria-hidden="true" />
              Civilian traffic
            </li>
            <li className="flex items-center gap-2.5">
              <span className="h-2.5 w-4 rounded-full bg-[#d97706]" aria-hidden="true" />
              HOLD (waiting ETA window)
            </li>
            <li className="flex items-center gap-2.5">
              <span className="h-2.5 w-4 rounded-full bg-[#146c2e]" aria-hidden="true" />
              CLEAR (active preemption)
            </li>
            <li className="flex items-center gap-2.5">
              <span className="h-0.5 w-4 border-t-2 border-dashed border-[#0b57d0]" aria-hidden="true" />
              Pending unlocked route
            </li>
          </ul>
          <p className="mt-2 border-t border-[#e8eef6] pt-2 text-[10px] text-[#74777f]">
            Drag to pan · Scroll to zoom · Click pins to route.
          </p>
        </CollapsibleCard>
      </aside>

      {/* M3 Floating Pill Zoom Toolbar */}
      <div
        role="group"
        aria-label="Map zoom controls"
        className="m3-surface absolute right-3 bottom-[3.9rem] z-20 flex items-center gap-0.5 rounded-full p-1"
      >
        <button
          type="button"
          onClick={() => engineRef.current?.zoomOut()}
          aria-label="Zoom out"
          className="m3-press flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-base font-semibold text-[#1b1f26] hover:bg-[#e8eef6]"
        >
          −
        </button>
        <span className="min-w-11 text-center font-mono text-[10.5px] font-bold tabular-nums text-[#44474f]">
          {telemetry.zoomPercent}%
        </span>
        <button
          type="button"
          onClick={() => engineRef.current?.zoomIn()}
          aria-label="Zoom in"
          className="m3-press flex h-8 w-8 cursor-pointer items-center justify-center rounded-full text-base font-semibold text-[#1b1f26] hover:bg-[#e8eef6]"
        >
          +
        </button>
        <button
          type="button"
          onClick={() => engineRef.current?.fitToView()}
          aria-label="Fit map"
          className="m3-press h-8 cursor-pointer rounded-full bg-[#e8eef6] px-3 text-[10.5px] font-bold text-[#041e49] hover:bg-[#d3e3fd]"
        >
          Fit
        </button>
      </div>

      {/* M3 Bottom Dock Sheets */}
      <div className="pointer-events-none absolute right-3 bottom-3 left-3 z-20 grid grid-cols-1 gap-2.5 md:grid-cols-2">
        <section
          aria-label="SQL transaction console"
          className={`dark-console pointer-events-auto flex flex-col overflow-hidden rounded-[22px] bg-[#111318] shadow-2xl transition-[height] duration-200 ${
            isConsoleOpen ? 'h-56' : 'h-11'
          }`}
        >
          <div className="flex items-center justify-between gap-2 px-4 py-2.5">
            <h2 className="m-0">
              <button
                type="button"
                onClick={() => setIsConsoleOpen((open) => !open)}
                aria-expanded={isConsoleOpen}
                aria-controls="sql-console-panel"
                className="flex cursor-pointer items-center gap-2 font-mono text-[11px] font-bold tracking-wider text-[#e2e7f0]"
              >
                <span className="h-2 w-2 rounded-full bg-[#6dd58c]" aria-hidden="true" />
                <span>SQL Console</span>
                <span className="rounded-full bg-[#242830] px-2 py-0.5 text-[9.5px] text-[#c4c7d0] tabular-nums">
                  {filteredLogs.length}
                </span>
                <span aria-hidden="true" className="text-[10px] text-[#8c919b]">
                  {isConsoleOpen ? '▾' : '▸'}
                </span>
              </button>
            </h2>

            <div className="flex items-center gap-1.5">
              {isConsoleOpen && (
                <div role="group" aria-label="Filter logs" className="hidden items-center gap-1 sm:flex">
                  {(['all', 'lock', 'deadlock', 'trigger'] as const).map((filter) => (
                    <button
                      key={filter}
                      type="button"
                      aria-pressed={logFilter === filter}
                      onClick={() => setLogFilter(filter)}
                      className={`m3-press cursor-pointer rounded-full px-2 py-0.5 font-mono text-[9.5px] font-semibold uppercase ${
                        logFilter === filter
                          ? 'bg-[#a8c7fa] text-[#041e49]'
                          : 'bg-[#242830] text-[#c4c7d0] hover:bg-[#323742]'
                      }`}
                    >
                      {filter}
                    </button>
                  ))}
                </div>
              )}
              <button
                type="button"
                onClick={() => engineRef.current?.transactionManager.clearLogs()}
                className="m3-press cursor-pointer rounded-full bg-[#242830] px-2.5 py-0.5 font-mono text-[9.5px] font-semibold text-[#e2e7f0] hover:bg-[#323742]"
              >
                CLEAR
              </button>
            </div>
          </div>

          {isConsoleOpen && (
            <div
              id="sql-console-panel"
              tabIndex={0}
              className="flex-1 overflow-y-auto border-t border-white/10 px-4 py-2 font-mono text-[10.5px] leading-relaxed text-[#e2e7f0]"
            >
              {filteredLogs.length === 0 ? (
                <p className="flex h-full items-center justify-center italic text-[#8c919b]">
                  No log entries yet. Dispatch a unit or run Demo Deadlock Cycle.
                </p>
              ) : (
                <ul className="space-y-1">
                  {filteredLogs.map((log) => (
                    <li key={log.id} className="flex items-start gap-2 border-b border-white/5 pb-1">
                      <span className="shrink-0 tabular-nums text-[#8c919b]">[{log.timestamp}]</span>
                      <span className={`${LOG_COLOR[log.type]} break-words`}>{log.message}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </section>

        <section
          aria-label="aven architecture reference"
          className={`m3-surface pointer-events-auto flex flex-col overflow-hidden rounded-[22px] transition-[height] duration-200 ${
            isRefOpen ? 'h-56' : 'h-11'
          }`}
        >
          <div className="flex items-center justify-between px-4 py-2.5">
            <h2 className="m-0">
              <button
                type="button"
                onClick={() => setIsRefOpen((open) => !open)}
                aria-expanded={isRefOpen}
                aria-controls="ref-manual-panel"
                className="flex cursor-pointer items-center gap-2 text-[11.5px] font-bold tracking-wide text-[#1b1f26]"
              >
                <span>Reference Manual</span>
                <span aria-hidden="true" className="text-[10px] text-[#44474f]">
                  {isRefOpen ? '▾' : '▸'}
                </span>
              </button>
            </h2>
            <span className="text-[10.5px] font-medium text-[#74777f]">
              Aven · © 2026–2027 Ajinkya Ganesh Deore
            </span>
          </div>

          {isRefOpen && (
            <div id="ref-manual-panel" className="flex min-h-0 flex-1 flex-col border-t border-[#e8eef6]">
              <ReferenceTabs />
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
