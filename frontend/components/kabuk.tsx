"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { api } from "@/lib/api";
import { KOK } from "@/lib/kok";
import { Arama } from "./arama";
import { PanelBagi } from "./panel-bagi";
import { OrtakSaglayici, useOrtak, YasalUyari } from "./ortak";

const MENU = [["/", "Panel"], ["/haberler", "Haberler"], ["/tarayici", "Tarayıcı"], ["/backtest", "Backtest"], ["/portfoy", "Portföy"], ["/raporlar", "Raporlar"], ["/alarmlar", "Alarmlar"]] as const;

function Tema() {
  const degistir = () => {
    const r = document.documentElement;
    const aydinlik = r.dataset.tema !== "aydinlik";
    if (aydinlik) r.dataset.tema = "aydinlik"; else delete r.dataset.tema;
    try { localStorage.setItem("tema", aydinlik ? "aydinlik" : "karanlik"); } catch { /* gizli mod */ }
    window.dispatchEvent(new Event("tema"));
  };
  return <button type="button" className="dugme !px-2.5" onClick={degistir} aria-label="Aydınlık / karanlık tema değiştir" title="Temayı değiştir"><svg aria-hidden width="18" height="18" viewBox="0 0 18 18"><circle cx="9" cy="9" r="7" fill="none" stroke="currentColor" strokeWidth="2" /><path d="M9 2a7 7 0 0 1 0 14z" fill="currentColor" /></svg></button>;
}

function DemoSeridi() {
  const { durum, baglantiHatasi } = useOrtak();
  if (baglantiHatasi) return <div role="alert" className="bg-neg/15 px-4 py-2 text-center text-[13px] font-semibold">! {baglantiHatasi}</div>;
  if (!durum?.veri.demo) return null;
  return <div className="bg-notr/15 px-4 py-2 text-center text-[13px] font-semibold">! DEMO VERİ: Ekrandaki fiyat, haber ve sinyaller gerçek değildir. Gerçek veri için .env dosyasında VERI_SAGLAYICI=yfinance yapın.</div>;
}

export function Kabuk({ children }: { children: ReactNode }) {
  const yol = usePathname();
  const [okunmamis, setOkunmamis] = useState(0);
  useEffect(() => {
    const bak = () => api<{ olaylar: { okundu: number }[] }>("alarmlar").then((a) => setOkunmamis(a.olaylar.filter((o) => !o.okundu).length)).catch(() => {});
    bak();
    const t = setInterval(bak, 60_000);
    return () => clearInterval(t);
  }, [yol]);
  return (
    <OrtakSaglayici>
      <a href="#icerik" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-kart focus:p-3">İçeriğe geç</a>
      <header className="sticky top-0 z-30 border-b border-cizgi bg-kart">
        <div className="mx-auto flex max-w-[1400px] flex-wrap items-center gap-x-5 gap-y-2 px-4 py-2.5">
          <Link href="/" className="flex items-center gap-2 text-base font-bold no-underline"><img src={`${KOK}/icon.svg`} alt="" width={26} height={26} />BorsaPusula</Link>
          <nav aria-label="Ana menü" className="order-3 -mx-1 flex w-full gap-0.5 overflow-x-auto lg:order-none lg:w-auto">
            {MENU.map(([h, ad]) => (
              <Link key={h} href={h} aria-current={yol === h ? "page" : undefined}
                className={`whitespace-nowrap rounded-lg px-3 py-1.5 text-[13px] font-semibold no-underline ${yol === h ? "bg-ust text-metin" : "text-ikincil hover:text-metin"}`}>
                {ad}{h === "/alarmlar" && okunmamis > 0 && <span className="s ml-1.5 rounded-full bg-[#B91C1C] px-1.5 text-[11px] text-white" aria-label={`${okunmamis} yeni alarm`}>{okunmamis}</span>}
              </Link>))}
          </nav>
          <div className="ml-auto flex min-w-0 flex-1 items-center gap-2 sm:max-w-xs"><Arama /><Tema /><PanelBagi /></div>
        </div>
      </header>
      <DemoSeridi />
      <main id="icerik" className="mx-auto max-w-[1400px] px-4 py-6">{children}</main>
      <footer className="mx-auto max-w-[1400px] border-t border-cizgi px-4 py-5"><YasalUyari /></footer>
    </OrtakSaglayici>
  );
}
