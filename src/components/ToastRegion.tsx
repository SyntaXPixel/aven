// Copyright (c) 2026-2027 Ajinkya Ganesh Deore. All rights reserved.
// Licensed under the terms in the repository LICENSE file.

'use client';

import { useEffect } from 'react';

export interface ToastMessage {
  id: number;
  title: string;
  body: string;
  tone: 'info' | 'warning' | 'success';
}

interface ToastRegionProps {
  toasts: ToastMessage[];
  onDismiss: (id: number) => void;
}

const TONE_CLASSES: Readonly<Record<ToastMessage['tone'], string>> = {
  info: 'bg-[#1b1f26] text-[#f0f4f9]',
  warning: 'bg-[#3d2000] text-[#ffddb3]',
  success: 'bg-[#072711] text-[#c4eed0]',
};

const TONE_DOT: Readonly<Record<ToastMessage['tone'], string>> = {
  info: 'bg-[#a8c7fa]',
  warning: 'bg-[#ffb951]',
  success: 'bg-[#6dd58c]',
};

/**
 * Material 3 snackbar-style non-blocking notification region (replaces browser alert()).
 */
export default function ToastRegion({ toasts, onDismiss }: ToastRegionProps) {
  useEffect(() => {
    if (toasts.length === 0) return;
    const timers = toasts.map((toast) =>
      window.setTimeout(() => {
        const activeEl = document.activeElement;
        if (activeEl?.closest(`[data-toast-id="${toast.id}"]`)) return;
        onDismiss(toast.id);
      }, 6000),
    );
    return () => {
      for (const timer of timers) {
        window.clearTimeout(timer);
      }
    };
  }, [toasts, onDismiss]);

  return (
    <div
      role="region"
      aria-label="Notifications"
      aria-live="polite"
      aria-atomic="false"
      className="pointer-events-none fixed top-[4.8rem] left-1/2 z-50 flex w-[min(25rem,calc(100vw-2rem))] -translate-x-1/2 flex-col gap-2"
    >
      {toasts.map((toast) => (
        <div
          key={toast.id}
          data-toast-id={toast.id}
          role="status"
          className={`pointer-events-auto flex items-start gap-3 rounded-2xl px-4 py-3 shadow-xl ${TONE_CLASSES[toast.tone]}`}
        >
          <span
            aria-hidden="true"
            className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${TONE_DOT[toast.tone]}`}
          />
          <div className="min-w-0 flex-1 text-xs leading-relaxed">
            <p className="font-semibold">{toast.title}</p>
            <p className="text-[11px] opacity-85">{toast.body}</p>
          </div>
          <button
            type="button"
            onClick={() => onDismiss(toast.id)}
            aria-label={`Dismiss notification: ${toast.title}`}
            className="flex h-7 w-7 shrink-0 cursor-pointer items-center justify-center rounded-full opacity-80 hover:bg-white/15 hover:opacity-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white"
          >
            <span aria-hidden="true">×</span>
          </button>
        </div>
      ))}
    </div>
  );
}
