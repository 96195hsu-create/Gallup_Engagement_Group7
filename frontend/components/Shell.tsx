"use client";

import { usePathname } from "next/navigation";
import { useState } from "react";
import { AssistantDrawer } from "./AssistantDrawer";
import { CycleSelect } from "./CycleSwitcher";
import { MobileNav, Sidebar } from "./Sidebar";
import { TabTitle } from "./ComeBack";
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
      {/* below 1536 px the menu folds to its rail while the assistant is open, to give the page room */}
      <Sidebar compact={askOpen} />
      {/* wide screens: the open assistant takes its own room, so nothing (the bar's button included) hides under it */}
      <div className={`flex min-w-0 flex-1 flex-col ${askOpen ? "xl:pr-[400px] 2xl:pr-[440px]" : ""}`}>
        <MobileNav />
        {/* phones have no sidebar: the cycle switcher sits under the screens bar (SPEC 15.1) */}
        <div className="md:hidden">
          <CycleSelect />
        </div>
        <TabTitle />
        <TopBar onAsk={() => setAskOpen(true)} />
        {/* side margins grow with the screen: tight on laptops, roomy from 1536 px */}
        <main id="main" className="flex flex-1 flex-col px-4 pt-6 md:px-6 2xl:px-10 2xl:pt-8">
          {children}
        </main>
      </div>
      <AssistantDrawer open={askOpen} onClose={() => setAskOpen(false)} />
    </div>
  );
}
