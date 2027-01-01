// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

'use client';

import type { ReactNode } from 'react';

interface CollapsibleCardProps {
  id: string;
  title: string;
  isOpen: boolean;
  onToggle: () => void;
  headerBadge?: ReactNode;
  children: ReactNode;
}

/**
 * Material 3 Expressive elevated surface card with a pill-friendly disclosure header.
 */
export default function CollapsibleCard({
  id,
  title,
  isOpen,
  onToggle,
  headerBadge,
  children,
}: CollapsibleCardProps) {
  const panelId = `${id}-panel`;
  return (
    <section className="m3-surface overflow-hidden rounded-[22px]">
      <h2 className="m-0">
        <button
          type="button"
          onClick={onToggle}
          aria-expanded={isOpen}
          aria-controls={panelId}
          className="m3-press flex w-full cursor-pointer items-center justify-between gap-2 px-4 py-3 text-left text-[12px] font-bold tracking-[0.01em] text-[#1b1f26] hover:bg-[#0b57d0]/[0.05] focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[#0b57d0]"
        >
          <span className="flex items-center gap-2">
            <span>{title}</span>
            {headerBadge}
          </span>
          <span
            aria-hidden="true"
            className="flex h-6 w-6 items-center justify-center rounded-full bg-[#f0f4f9] text-[10px] text-[#44474f]"
          >
            {isOpen ? '▾' : '▸'}
          </span>
        </button>
      </h2>
      {isOpen && (
        <div id={panelId} className="px-4 pb-4 pt-1 text-xs">
          {children}
        </div>
      )}
    </section>
  );
}
