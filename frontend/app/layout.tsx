import "@fontsource-variable/inter";
import "@fontsource-variable/jetbrains-mono";
import "./globals.css";
import type { Metadata, Viewport } from "next";
import { Kabuk } from "@/components/kabuk";

export const metadata: Metadata = {
  title: { default: "BorsaPusula", template: "%s · BorsaPusula" },
  icons: { icon: "/icon.svg" },
  description: "BIST ve ABD hisseleri için sade karar özeti, uzman analizi, backtest ve PDF rapor.",
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#0B0F17" };

const TEMA = `try{if(localStorage.getItem("tema")==="aydinlik")document.documentElement.dataset.tema="aydinlik"}catch{}`;

export default function Kok({ children }: { children: React.ReactNode }) {
  return (
    <html lang="tr" suppressHydrationWarning>
      <head><script dangerouslySetInnerHTML={{ __html: TEMA }} /></head>
      <body><Kabuk>{children}</Kabuk></body>
    </html>
  );
}
