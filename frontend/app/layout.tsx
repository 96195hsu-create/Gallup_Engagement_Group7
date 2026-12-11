import type { Metadata } from "next";
import { Newsreader, Source_Sans_3 } from "next/font/google";
import { Shell } from "@/components/Shell";
import { TeamProvider } from "@/lib/team";
import "./globals.css";

const source = Source_Sans_3({ variable: "--font-source", subsets: ["latin"] });
const newsreader = Newsreader({ variable: "--font-newsreader", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "EnvolAI",
  description: "Turn insights into meaningful action. GW DNSC 6317 Group 7 prototype. Synthetic demo data only.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${source.variable} ${newsreader.variable}`}>
      {/* writing helpers (Grammarly) stay off: notes and answers can hold colleagues' names, which must not leave the
          app, and their dots and underlines cluttered the fields (user, 2026-11-22) */}
      <body data-gramm="false" data-gramm_editor="false" data-enable-grammarly="false">
        <TeamProvider>
          <Shell>{children}</Shell>
        </TeamProvider>
      </body>
    </html>
  );
}
