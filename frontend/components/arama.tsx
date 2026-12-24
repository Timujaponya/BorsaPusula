"use client";
import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { AramaSonuc } from "@/lib/tipler";

/** Hisse arama kutusu. `secildi` verilmezse hisse sayfasına gider. */
export function Arama({ secildi, yer = "Hisse ara: THYAO, Apple…", temizle = true, ilk = "" }: { secildi?: (kisa: string) => void; yer?: string; temizle?: boolean; ilk?: string }) {
  const [q, setQ] = useState(ilk);
  const [liste, setListe] = useState<AramaSonuc[]>([]);
  const [acik, setAcik] = useState(false);
  const [i, setI] = useState(0);
  const router = useRouter();
  const id = useId();
  const kap = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!acik || !q.trim()) return;
    const k = new AbortController();
    const t = setTimeout(() => api<AramaSonuc[]>(`ara?q=${encodeURIComponent(q)}`, { signal: k.signal }).then((l) => { setListe(l); setI(0); }).catch(() => {}), 120);
    return () => { clearTimeout(t); k.abort(); };
  }, [q, acik]);
  const git = (kisa: string) => {
    setAcik(false);
    setQ(temizle ? "" : kisa);
    if (secildi) secildi(kisa); else router.push(`/hisse/${encodeURIComponent(kisa)}`);
  };
  const kod = q.trim().toLocaleUpperCase("tr").replace(/İ/g, "I");
  const goster = acik && q.trim().length > 0;
  return (
    <div ref={kap} className="relative w-full" onBlur={(e) => !kap.current?.contains(e.relatedTarget) && setAcik(false)}>
      <input className="girdi" role="combobox" aria-expanded={goster} aria-controls={id} aria-label="Hisse ara" aria-activedescendant={goster && liste[i] ? `${id}-${i}` : undefined} placeholder={yer} value={q} autoComplete="off"
        onChange={(e) => { setQ(e.target.value); setAcik(true); }} onFocus={() => setAcik(true)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") { e.preventDefault(); setI((x) => Math.min(x + 1, liste.length - 1)); }
          else if (e.key === "ArrowUp") { e.preventDefault(); setI((x) => Math.max(x - 1, 0)); }
          else if (e.key === "Escape") setAcik(false);
          else if (e.key === "Enter" && kod) {
            e.preventDefault();
            // Yazılan tam kod, henüz gelmemiş öneri listesine göre önceliklidir.
            const tam = liste.find((l) => l.kisa === kod);
            git(tam?.kisa ?? (/^[A-Z0-9.^-]{1,12}$/.test(kod) && !liste.length ? kod : liste[i]?.kisa ?? kod));
          }
        }} />
      {goster && (
        <ul id={id} role="listbox" className="absolute inset-x-0 top-full z-40 mt-1 max-h-80 overflow-auto rounded-lg border border-cizgi bg-ust p-1 shadow-xl">
          {liste.map((l, n) => (
            <li key={l.kod} id={`${id}-${n}`} role="option" aria-selected={n === i} tabIndex={-1} onMouseDown={(e) => { e.preventDefault(); git(l.kisa); }} onMouseEnter={() => setI(n)}
              className={`flex cursor-pointer items-center justify-between gap-2 rounded-md px-3 py-2 text-[13px] ${n === i ? "bg-kart" : ""}`}>
              <span className="min-w-0 truncate"><b className="s">{l.kisa}</b> <span className="text-ikincil">{l.ad}</span></span><span className="text-xs text-ikincil">{l.piyasa}</span>
            </li>))}
          {!liste.length && <li className="px-3 py-2 text-[13px] text-ikincil">Listede yok. Enter ile <b className="s">{kod}</b> kodunu yine de deneyebilirsiniz.</li>}
        </ul>)}
    </div>
  );
}
