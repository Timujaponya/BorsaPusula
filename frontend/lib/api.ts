"use client";
import { useCallback, useEffect, useState } from "react";
import { KOK } from "./kok";

export async function api<T>(yol: string, secenek?: { yontem?: string; govde?: unknown; form?: FormData; signal?: AbortSignal }): Promise<T> {
  let y: Response;
  try {
    y = await fetch(`${KOK}/api/${yol}`, {
      method: secenek?.yontem ?? (secenek?.govde || secenek?.form ? "POST" : "GET"),
      headers: secenek?.govde ? { "Content-Type": "application/json" } : undefined,
      body: secenek?.form ?? (secenek?.govde ? JSON.stringify(secenek.govde) : undefined), signal: secenek?.signal, cache: "no-store",
    });
  } catch (e) {
    if ((e as Error).name === "AbortError") throw e;
    throw new Error("Uygulama sunucusuna ulaşılamıyor. Arka ucun çalıştığından emin olun.");
  }
  const veri = await y.json().catch(() => null);
  if (KOK && y.status === 423) location.assign("/apps/"); // panel kilitlendi: kilit ekranına dön
  if (!y.ok) throw new Error(veri?.hata ?? "Sunucu yanıt vermedi. Arka ucun çalıştığından emin olun.");
  return veri as T;
}

/** Yol null ise istek yapılmaz. Yol değişince eski yanıt yok sayılır. */
export function useApi<T>(yol: string | null) {
  const [d, setD] = useState<{ yol: string | null; veri?: T; hata?: string }>({ yol: null });
  const [sayac, setSayac] = useState(0);
  useEffect(() => {
    if (!yol) return;
    const k = new AbortController();
    api<T>(yol, { signal: k.signal }).then(
      (veri) => setD({ yol, veri }),
      (e: Error) => { if (e.name !== "AbortError") setD({ yol, hata: e.message }); });
    return () => k.abort();
  }, [yol, sayac]);
  const yenile = useCallback(() => setSayac((s) => s + 1), []);
  const guncel = d.yol === yol;
  return { veri: guncel ? d.veri : undefined, hata: guncel ? d.hata : undefined, yukleniyor: !!yol && !guncel, yenile };
}

export async function raporUret(govde: { tur: string; semboller?: string[]; strateji?: string }) {
  const r = await api<{ id: number; dosya: string }>("raporlar", { govde });
  const a = document.createElement("a");
  a.href = `${KOK}/api/raporlar/${r.id}/dosya`;
  a.download = r.dosya;
  document.body.append(a);
  a.click();
  a.remove();
  return r;
}
