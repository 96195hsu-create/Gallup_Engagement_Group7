import type { Metadata } from "next";
import { Libre_Franklin, Newsreader } from "next/font/google";
import { Shell } from "@/components/Shell";
import { TeamProvider } from "@/lib/team";
import "./globals.css";

const franklin = Libre_Franklin({ variable: "--font-franklin", subsets: ["latin"] });
const newsreader = Newsreader({ variable: "--font-newsreader", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "State of the Team",
  description: "GW DNSC 4289 Group 7 prototype. Synthetic demo data only.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${franklin.variable} ${newsreader.variable}`}>
      <body>
        <TeamProvider>
          <Shell>{children}</Shell>
        </TeamProvider>
      </body>
    </html>
  );
}
