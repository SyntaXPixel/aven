// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

'use client';

import { useRef, useState } from 'react';
import type { KeyboardEvent } from 'react';

type ReferenceTabId = 'overview' | 'routing' | 'triggers' | 'locking' | 'ml';

const TABS: readonly { id: ReferenceTabId; label: string }[] = [
  { id: 'overview', label: 'Overview' },
  { id: 'routing', label: 'Routing' },
  { id: 'triggers', label: 'Triggers' },
  { id: 'locking', label: 'Locking' },
  { id: 'ml', label: 'ML Model' },
];

/**
 * Material 3 primary-tabs reference manual for the aven core engine & ML architecture.
 */
export default function ReferenceTabs() {
  const [activeTab, setActiveTab] = useState<ReferenceTabId>('overview');
  const tabRefs = useRef<Record<ReferenceTabId, HTMLButtonElement | null>>({
    overview: null,
    routing: null,
    triggers: null,
    locking: null,
    ml: null,
  });

  const handleKeyDown = (event: KeyboardEvent<HTMLButtonElement>, index: number) => {
    let nextIndex: number | null = null;
    if (event.key === 'ArrowRight') nextIndex = (index + 1) % TABS.length;
    else if (event.key === 'ArrowLeft') nextIndex = (index - 1 + TABS.length) % TABS.length;
    else if (event.key === 'Home') nextIndex = 0;
    else if (event.key === 'End') nextIndex = TABS.length - 1;

    if (nextIndex === null) return;
    event.preventDefault();
    const nextTab = TABS[nextIndex].id;
    setActiveTab(nextTab);
    tabRefs.current[nextTab]?.focus();
  };

  return (
    <div className="flex flex-1 flex-col overflow-hidden bg-white">
      <div
        role="tablist"
        aria-label="aven architecture reference"
        className="flex overflow-x-auto border-b border-[#e8eef6] bg-[#f7f9fc]"
      >
        {TABS.map((tab, index) => {
          const isSelected = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              ref={(el) => {
                tabRefs.current[tab.id] = el;
              }}
              type="button"
              role="tab"
              id={`ref-tab-${tab.id}`}
              aria-selected={isSelected}
              tabIndex={isSelected ? 0 : -1}
              onClick={() => setActiveTab(tab.id)}
              onKeyDown={(e) => handleKeyDown(e, index)}
              className="m3-tab flex-1 cursor-pointer whitespace-nowrap px-3 py-2.5 text-[11px] font-semibold text-[#44474f] hover:bg-[#0b57d0]/[0.05] hover:text-[#1b1f26] focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[#0b57d0]"
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      <div className="flex-1 overflow-y-auto text-[11.5px] leading-relaxed text-[#44474f]">
        <div
          role="tabpanel"
          aria-labelledby="ref-tab-overview"
          hidden={activeTab !== 'overview'}
          tabIndex={activeTab === 'overview' ? 0 : undefined}
        >
          <div className="space-y-2 p-4">
            <h3 className="text-xs font-bold text-[#1b1f26]">
              aven: Core Corridor &amp; Locking Engine
            </h3>
            <p>
              Models emergency corridor dispatch using classic DBMS concurrency controls and calm
              2-phase Midtown Manhattan traffic signals:
            </p>
            <ul className="list-disc space-y-1 pl-4">
              <li>
                <strong className="text-[#1b1f26]">Transactions:</strong> Dispatched units run as
                isolated write transactions (Police P3, Fire P2, Ambulance P1).
              </li>
              <li>
                <strong className="text-[#1b1f26]">Row Locks:</strong> Intersections lock
                exclusively via <code>SELECT ... FOR UPDATE</code>.
              </li>
              <li>
                <strong className="text-[#1b1f26]">Deadlocks:</strong> Wait-for graph DFS detects
                cycles and rolls back the lowest effective-priority unit with rollback aging.
              </li>
            </ul>
          </div>
        </div>

        <div
          role="tabpanel"
          aria-labelledby="ref-tab-routing"
          hidden={activeTab !== 'routing'}
          tabIndex={activeTab === 'routing' ? 0 : undefined}
        >
          <div className="space-y-2 p-4">
            <h3 className="text-xs font-bold text-[#1b1f26]">Binary Min-Heap Dijkstra</h3>
            <p>
              Routes over Midtown avenues, crosstown streets, and diagonal Broadway in{' '}
              <code>O((V + E) log V)</code> time, supporting excluded deadlocked nodes and
              per-edge congestion penalties.
            </p>
            <pre className="overflow-x-auto rounded-2xl bg-[#f0f4f9] p-3 font-mono text-[10px] text-[#1b1f26] whitespace-pre-wrap">
{`CREATE FUNCTION find_shortest_path(
  start_node TEXT,
  target_node TEXT,
  excluded_nodes TEXT[] DEFAULT '{}'
) RETURNS TEXT[];`}
            </pre>
          </div>
        </div>

        <div
          role="tabpanel"
          aria-labelledby="ref-tab-triggers"
          hidden={activeTab !== 'triggers'}
          tabIndex={activeTab === 'triggers' ? 0 : undefined}
        >
          <div className="space-y-2 p-4">
            <h3 className="text-xs font-bold text-[#1b1f26]">ETA-Gated Override Triggers</h3>
            <p>
              Normal cycles run calm 2-phase intervals (<code>GREEN</code> 10–24 s,{' '}
              <code>AMBER</code> 3.0 s, <code>ALL_RED</code> 1.2 s). Locked intersections hold until{' '}
              <code>etaSec &lt;= leadTimeSec</code> before firing <code>OVERRIDE_GREEN</code>.
            </p>
            <pre className="overflow-x-auto rounded-2xl bg-[#f0f4f9] p-3 font-mono text-[10px] text-[#1b1f26] whitespace-pre-wrap">
{`CREATE TRIGGER emergency_override_trigger
BEFORE UPDATE OF signal_state ON intersections
FOR EACH ROW WHEN (NEW.eta_sec <= NEW.lead_time_sec)
EXECUTE FUNCTION set_override_green();`}
            </pre>
          </div>
        </div>

        <div
          role="tabpanel"
          aria-labelledby="ref-tab-locking"
          hidden={activeTab !== 'locking'}
          tabIndex={activeTab === 'locking' ? 0 : undefined}
        >
          <div className="space-y-2 p-4">
            <h3 className="text-xs font-bold text-[#1b1f26]">Isolation Levels &amp; Starvation</h3>
            <ul className="list-disc space-y-1 pl-4">
              <li>
                <strong className="text-[#1b1f26]">SERIALIZABLE:</strong> 2-hop sliding corridor
                locks with cycle detection.
              </li>
              <li>
                <strong className="text-[#1b1f26]">REPEATABLE READ:</strong> 1-hop row lock held
                while crossing.
              </li>
              <li>
                <strong className="text-[#1b1f26]">READ COMMITTED:</strong> Logs dirty-corridor
                conflict anomalies without blocking.
              </li>
            </ul>
            <pre className="overflow-x-auto rounded-2xl bg-[#f0f4f9] p-3 font-mono text-[10px] text-[#1b1f26] whitespace-pre-wrap">
{`BEGIN TRANSACTION ISOLATION LEVEL SERIALIZABLE;
SELECT * FROM intersections WHERE id = 'int_42nd_6th' FOR UPDATE;`}
            </pre>
          </div>
        </div>

        <div
          role="tabpanel"
          aria-labelledby="ref-tab-ml"
          hidden={activeTab !== 'ml'}
          tabIndex={activeTab === 'ml' ? 0 : undefined}
        >
          <div className="space-y-2 p-4">
            <h3 className="text-xs font-bold text-[#1b1f26]">
              aven SignalMLP (97 Parameters)
            </h3>
            <p>
              Compact <code>6 -&gt; 12 (tanh) -&gt; 1</code> MLP trained offline in NumPy on 3,600
              counterfactual horizon rollouts (70/15/15 split).
            </p>
            <table className="w-full border-collapse text-[10.5px] tabular-nums">
              <thead>
                <tr className="border-b border-[#dfe7f2] text-left text-[#44474f]">
                  <th scope="col" className="py-1.5 pr-2">Controller</th>
                  <th scope="col" className="py-1.5 pr-2">MAE (s)</th>
                  <th scope="col" className="py-1.5 pr-2">R²</th>
                  <th scope="col" className="py-1.5">Delay (veh-s)</th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-b border-[#f0f4f9]">
                  <th scope="row" className="py-1.5 pr-2 font-medium">Fixed 15s</th>
                  <td className="py-1.5 pr-2">8.563</td>
                  <td className="py-1.5 pr-2">-0.495</td>
                  <td className="py-1.5">1345.23</td>
                </tr>
                <tr className="border-b border-[#f0f4f9]">
                  <th scope="row" className="py-1.5 pr-2 font-medium">Rule Baseline</th>
                  <td className="py-1.5 pr-2">6.211</td>
                  <td className="py-1.5 pr-2">-0.120</td>
                  <td className="py-1.5">1294.46</td>
                </tr>
                <tr className="bg-[#d3e3fd]/60 font-bold text-[#041e49]">
                  <th scope="row" className="py-1.5 pr-2">SignalMLP-v1</th>
                  <td className="py-1.5 pr-2">1.223</td>
                  <td className="py-1.5 pr-2">0.950</td>
                  <td className="py-1.5">1264.39</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
