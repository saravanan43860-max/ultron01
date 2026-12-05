import type { Metadata } from "next";
import { Chakra_Petch, IBM_Plex_Sans } from "next/font/google";
import "./globals.css";
import { ProjectSessionProvider } from "@/lib/project-session";

const display = Chakra_Petch({ subsets: ["latin"], weight: ["500", "700"], variable: "--font-display" });
const body = IBM_Plex_Sans({ subsets: ["latin"], weight: ["400", "500"], variable: "--font-body" });

export const metadata: Metadata = { title: "ULTRON_01", description: "Tell it what you need. It builds it." };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${body.variable}`}>
      <body><ProjectSessionProvider>{children}</ProjectSessionProvider></body>
    </html>
  );
}
