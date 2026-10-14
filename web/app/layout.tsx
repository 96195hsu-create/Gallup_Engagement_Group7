import type { Metadata } from "next";
import { Newsreader } from "next/font/google";
import { ChatPanel } from "@/components/ChatPanel";
import { Sidebar } from "@/components/Sidebar";
import { TopBar } from "@/components/TopBar";
import { TeamProvider } from "@/lib/team";
import "./globals.css";

const newsreader = Newsreader({ variable: "--font-newsreader", subsets: ["latin"], style: ["normal", "italic"] });

export const metadata: Metadata = {
  title: "State of the Team",
  description: "GW DNSC 4289 Group 7 prototype. Synthetic demo data only.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${newsreader.variable} h-full`}>
      <body className="flex h-full min-w-[1200px] overflow-hidden">
        <TeamProvider>
          <Sidebar />
          {/* Content scrolls underneath the translucent top bar */}
          <div className="min-w-0 flex-1 overflow-y-auto">
            <TopBar />
            <main className="px-10 pb-16 pt-8">{children}</main>
          </div>
          <ChatPanel />
        </TeamProvider>
      </body>
    </html>
  );
}
