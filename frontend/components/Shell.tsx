"use client";

import { usePathname } from "next/navigation";
import { useState } from "react";
import { AssistantDrawer } from "./AssistantDrawer";
import { CycleSelect } from "./CycleSwitcher";
import { MobileNav, Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

/** One reading column; the assistant opens as a drawer only when asked (ui_reference rules 4 and 5). */
export function Shell({ children }: { children: React.ReactNode }) {
  const [askOpen, setAskOpen] = useState(false);
  // the team's anonymous form (step 4) is what team members see: no sidebar, no team switcher, no assistant
  const path = usePathname();
  // pages for team members and the sign-in page: no sidebar
  if (path === "/form" || path === "/check" || path === "/login") return <main id="main">{children}</main>;
  return (
    <div className="flex min-h-screen">
      <a href="#main" className="sr-only z-50 rounded bg-surface px-3 py-2 focus:not-sr-only focus:fixed focus:left-2 focus:top-2">
        Skip to main content
      </a>
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <MobileNav />
        {/* phones have no sidebar: the cycle switcher sits under the screens bar (SPEC 15.1) */}
        <div className="md:hidden">
          <CycleSelect />
        </div>
        <TopBar onAsk={() => setAskOpen(true)} />
        <main id="main" className="flex flex-1 flex-col px-4 pt-8 md:px-10">
          {children}
        </main>
      </div>
      <AssistantDrawer open={askOpen} onClose={() => setAskOpen(false)} />
    </div>
  );
}
