"use client";
import { createContext, useContext, useEffect, useId, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { api } from "@/lib/api";
import { kararTon, ton, yuzde, type Sayi } from "@/lib/bicim";
import type { Durum, Isik } from "@/lib/tipler";

/* --- Ortak bağlam: terim sözlüğü ve sunucu durumu --- */
const Baglam = createContext<{ terimler: Record<string, string>; durum: Durum | null; baglantiHatasi: string | null }>({ terimler: {}, durum: null, baglantiHatasi: null });
export const useOrtak = () => useContext(Baglam);
export function OrtakSaglayici({ children }: { children: ReactNode }) {
  const [d, setD] = useState<{ terimler: Record<string, string>; durum: Durum | null; baglantiHatasi: string | null }>({ terimler: {}, durum: null, baglantiHatasi: null });
  useEffect(() => {
    Promise.all([api<Record<string, string>>("terimler"), api<Durum>("durum")])
      .then(([terimler, durum]) => setD({ terimler, durum, baglantiHatasi: null }))
      .catch((e: Error) => setD((o) => ({ ...o, baglantiHatasi: e.message })));
  }, []);
  return <Baglam value={d}>{children}</Baglam>;
}

/* --- "Bu ne demek?" ipucu: fare, klavye ve dokunma ile açılır --- */
export function Terim({ ad, children }: { ad: string; children?: ReactNode }) {
  const metin = useOrtak().terimler[ad];
  const [yer, setYer] = useState<{ x: number; y: number; ust: boolean } | null>(null);
  const ref = useRef<HTMLButtonElement>(null);
  const id = useId();
  const ac = () => {
    const k = ref.current?.getBoundingClientRect();
    if (!k) return;
    const ust = k.bottom + 130 > window.innerHeight;
    setYer({ x: Math.min(Math.max(8, k.left - 20), window.innerWidth - 288), y: ust ? k.top - 6 : k.bottom + 6, ust });
  };
  useEffect(() => {
    if (!yer) return;
    const kapat = () => setYer(null);
    const tus = (e: KeyboardEvent) => e.key === "Escape" && kapat();
    window.addEventListener("scroll", ac, true); // kaydırmada düğmeyi izler
    window.addEventListener("keydown", tus);
    return () => { window.removeEventListener("scroll", ac, true); window.removeEventListener("keydown", tus); };
  }, [!yer]);
  return (
    <span className="whitespace-nowrap">
      {children ?? ad}
      {metin && (
        <button ref={ref} type="button" aria-label={`${ad}: Bu ne demek?`} aria-describedby={yer ? id : undefined} onMouseEnter={ac} onMouseLeave={() => setYer(null)}
          onFocus={ac} onBlur={() => setYer(null)} onClick={ac}
          className="ml-1 inline-flex size-4 items-center justify-center rounded-full border border-cizgi align-[1px] text-[10px] font-bold leading-none text-ikincil hover:border-eylem hover:text-metin">?</button>
      )}
      {yer && createPortal(
        <span id={id} role="tooltip" style={{ left: yer.x, top: yer.y, transform: yer.ust ? "translateY(-100%)" : undefined }}
          className="pointer-events-none fixed z-50 w-[280px] whitespace-normal rounded-lg border border-cizgi bg-ust p-3 text-left font-sans text-[13px] font-normal leading-snug text-metin shadow-xl">
          <b className="mb-0.5 block text-xs text-ikincil">Bu ne demek?</b>{metin}
        </span>, document.body)}
    </span>
  );
}

/* --- Küçük parçalar --- */
export const OK: Record<Isik, string> = { yesil: "▲", sari: "■", kirmizi: "▼", "veri-yok": "○" };
export const isikTon = (i: Isik) => ({ yesil: "text-poz", sari: "text-notr", kirmizi: "text-neg", "veri-yok": "text-ikincil" })[i];
export const Rozet = ({ k, genis }: { k?: string | null; genis?: boolean }) => <span className={`rozet ${kararTon(k)} ${genis ? "min-w-[78px]" : ""}`}>{k ?? "—"}</span>;
export function Degisim({ x, o = 2, ok = true }: { x: Sayi; o?: number; ok?: boolean }) {
  return <span className={`s ${ton(x)}`}>{ok && typeof x === "number" && x !== 0 ? (x > 0 ? "▲ " : "▼ ") : ""}{yuzde(x, true, o)}</span>;
}
export function HaberRozet({ r }: { r: string }) {
  const c = { "RESMİ": "text-bag bg-eylem/10", "ANA AKIM TEYİTLİ": "text-poz", "DERİN ARAŞTIRMA": "text-[var(--ai-metin)]", "TEK KAYNAK": "text-notr bg-notr/10" }[r] ?? "";
  return <span className={`rozet ${c}`} style={r === "RESMİ" ? { color: "var(--bag)" } : undefined}>{r === "RESMİ" ? "RESMİ (KAP / SEC)" : r === "TEK KAYNAK" ? "! TEK KAYNAK" : r}</span>;
}
export function Kart({ baslik, sag, children, className = "", id }: { baslik?: ReactNode; sag?: ReactNode; children: ReactNode; className?: string; id?: string }) {
  return (
    <section id={id} className={`kart ${className}`}>
      {(baslik || sag) && <div className="mb-3 flex flex-wrap items-center justify-between gap-2"><h2 className="baslik">{baslik}</h2>{sag}</div>}
      {children}
    </section>
  );
}
export const Kpi = ({ ad, terim, deger, sinif = "", alt }: { ad: string; terim?: string; deger: string; sinif?: string; alt?: ReactNode }) => (
  <div className="kart !p-4"><div className="text-xs text-ikincil">{terim ? <Terim ad={terim}>{ad}</Terim> : ad}</div>
    <div className={`s mt-1 text-xl font-bold ${sinif}`}>{deger}</div>{alt && <div className="mt-0.5 text-xs text-ikincil">{alt}</div>}</div>
);
export function Hata({ metin, tekrar }: { metin: string; tekrar?: () => void }) {
  return (
    <div role="alert" className="kart flex flex-wrap items-center justify-between gap-3 !border-neg/60">
      <span><b className="text-neg">! </b>{metin}</span>
      {tekrar && <button className="dugme" onClick={tekrar}>Tekrar Dene</button>}
    </div>
  );
}
export const Iskelet = ({ h = 120, n = 1 }: { h?: number; n?: number }) => (
  <div aria-busy="true" aria-label="Yükleniyor" className="grid gap-4">{Array.from({ length: n }, (_, i) => <div key={i} className="iskelet" style={{ height: h }} />)}</div>
);
export const Bos = ({ children }: { children: ReactNode }) => <div className="rounded-lg border border-dashed border-cizgi p-6 text-center text-ikincil">{children}</div>;
export const YasalUyari = () => {
  const d = useOrtak().durum;
  return <p className="text-xs leading-relaxed text-ikincil">{d?.yasal_uyari ?? "Bu rapor bilgilendirme amaçlıdır, yatırım danışmanlığı kapsamında değildir."}{d && ` Veri: ${d.veri.kaynak} · ${d.veri.gecikme}.`}</p>;
};
export function Baslik({ children, alt, sag }: { children: ReactNode; alt?: ReactNode; sag?: ReactNode }) {
  return <div className="mb-5 flex flex-wrap items-end justify-between gap-3"><div><h1 className="text-2xl font-bold leading-tight">{children}</h1>{alt && <p className="mt-1 max-w-3xl text-ikincil">{alt}</p>}</div>{sag}</div>;
}
export function Secim<T extends string>({ deger, sec, secenekler, ad }: { deger: T; sec: (v: T) => void; secenekler: readonly (readonly [T, string])[]; ad: string }) {
  return (
    <div role="group" aria-label={ad} className="inline-flex flex-wrap gap-0.5 rounded-lg border border-cizgi bg-zemin p-0.5">
      {secenekler.map(([k, m]) => (
        <button key={k} type="button" aria-pressed={deger === k} onClick={() => sec(k)}
          className={`rounded-md px-2.5 py-1 text-xs font-semibold ${deger === k ? "bg-ust text-metin" : "text-ikincil hover:text-metin"}`}>{m}</button>
      ))}
    </div>
  );
}
/** Tıklanabilir başlıklarla sıralanan tablo. */
export interface Kolon<T> { k: string; ad: ReactNode; hiza?: "r" | "c"; deger: (s: T) => number | string | null | undefined; yaz: (s: T) => ReactNode }
export function SiraliTablo<T>({ satirlar, kolonlar, anahtar, ilk, yukseklik }: { satirlar: T[]; kolonlar: Kolon<T>[]; anahtar: (s: T) => string; ilk?: string; yukseklik?: number }) {
  const [s, setS] = useState<{ k: string; azalan: boolean } | null>(ilk ? { k: ilk, azalan: true } : null);
  const kol = kolonlar.find((k) => k.k === s?.k);
  const liste = kol ? [...satirlar].sort((a, b) => {
    const [x, y] = [kol.deger(a), kol.deger(b)];
    if (x == null || y == null) return x == null ? (y == null ? 0 : 1) : -1; // eksikler her zaman sonda
    const f = typeof x === "string" ? x.localeCompare(String(y), "tr") : x - Number(y);
    return s!.azalan ? -f : f;
  }) : satirlar;
  return (
    <div className="tablo-kap" style={yukseklik ? { maxHeight: yukseklik, overflowY: "auto" } : undefined}>
      <table className="tablo">
        <thead><tr>{kolonlar.map((k) => (
          <th key={k.k} className={`sticky top-0 z-[1] ${k.hiza ?? ""}`} aria-sort={s?.k === k.k ? (s.azalan ? "descending" : "ascending") : undefined}>
            <button type="button" className="font-semibold hover:text-metin" onClick={() => setS({ k: k.k, azalan: s?.k === k.k ? !s.azalan : true })}>{k.ad}{s?.k === k.k ? (s.azalan ? " ↓" : " ↑") : ""}</button>
          </th>))}</tr></thead>
        <tbody>{liste.map((x) => <tr key={anahtar(x)}>{kolonlar.map((k) => <td key={k.k} className={k.hiza}>{k.yaz(x)}</td>)}</tr>)}</tbody>
      </table>
    </div>
  );
}
