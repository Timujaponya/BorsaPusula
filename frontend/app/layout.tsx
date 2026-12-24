import "@fontsource-variable/inter";
import "@fontsource-variable/jetbrains-mono";
import "./globals.css";
import type { Metadata, Viewport } from "next";
import { headers } from "next/headers";
import { Kabuk } from "@/components/kabuk";
import { KOK } from "@/lib/kok";

export const metadata: Metadata = {
  title: { default: "BorsaPusula", template: "%s · BorsaPusula" },
  icons: { icon: `${KOK}/icon.svg` },
  description: "BIST ve ABD hisseleri için sade karar özeti, uzman analizi, backtest ve PDF rapor.",
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#0B0F17" };

const TEMA = `try{if(localStorage.getItem("tema")==="aydinlik")document.documentElement.dataset.tema="aydinlik"}catch{}`;

export default async function Kok({ children }: { children: React.ReactNode }) {
  // Yayında önündeki ağ geçidi sıkı bir CSP uygular; satır içi betikler ancak bu tek kullanımlık anahtarla çalışır.
  const nonce = (await headers()).get("x-nonce") ?? undefined;
  return (
    <html lang="tr" suppressHydrationWarning>
      <head><script nonce={nonce} suppressHydrationWarning dangerouslySetInnerHTML={{ __html: TEMA }} /></head>
      <body><Kabuk>{children}</Kabuk></body>
    </html>
  );
}
