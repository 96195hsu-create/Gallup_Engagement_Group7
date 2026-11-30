"use client";

import { useEffect, useRef } from "react";
import { createPortal } from "react-dom";

/** While the AI writes something the page depends on (the kit, a regenerated part), the whole app waits: a light
 *  layer over everything and the rest of the page inert, so no choice changes and no link is followed half-way
 *  (user request 2026-11-17). It goes as soon as the answer is back. */
export function BusyScreen({ text }: { text: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const others = [...document.body.children].filter((el) => el !== ref.current) as HTMLElement[];
    const was = others.map((el) => el.inert);
    others.forEach((el) => (el.inert = true));
    return () => others.forEach((el, i) => (el.inert = was[i]));
  }, []);
  return createPortal(
    <div ref={ref} role="status" aria-live="polite" className="fixed inset-0 z-[60] flex cursor-wait items-center justify-center bg-surface/70 backdrop-blur-[1px]">
      <p className="flex items-center gap-3 rounded-lg border border-line bg-surface px-6 py-4 text-[1.125rem] shadow-lg">
        <span className="h-5 w-5 animate-spin rounded-full border-2 border-action border-t-transparent" aria-hidden />
        {text}
      </p>
    </div>,
    document.body,
  );
}
