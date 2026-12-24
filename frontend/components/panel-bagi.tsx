"use client";
import { useEffect } from "react";
import { KOK } from "@/lib/kok";

export const PANEL = "/apps/";

/** Yalnız apps paneli altında yayındayken görünür: panele dönüş bağı. Kullanım sürdükçe panel kilidinin süresini yeniler. */
export function PanelBagi() {
  useEffect(() => {
    if (!KOK) return;
    let son = Date.now();
    const sor = () => {
      son = Date.now();
      fetch("/apps/api/me", { cache: "no-store" }).then((y) => (y.ok ? y.json() : null))
        .then((b) => { if (b && !b.unlocked) location.assign(PANEL); }).catch(() => {});
    };
    const hareket = () => { if (Date.now() - son > 60_000) sor(); };
    const gorunur = () => { if (!document.hidden) sor(); };
    const olaylar = ["pointerdown", "keydown", "scroll", "touchstart"];
    olaylar.forEach((o) => addEventListener(o, hareket, { passive: true, capture: true }));
    document.addEventListener("visibilitychange", gorunur);
    return () => {
      olaylar.forEach((o) => removeEventListener(o, hareket, { capture: true }));
      document.removeEventListener("visibilitychange", gorunur);
    };
  }, []);
  if (!KOK) return null;
  return <a href={PANEL} className="dugme !px-2.5" aria-label="Uygulamalar paneline dön" title="Uygulamalar paneline dön">←<span className="hidden sm:inline"> Uygulamalar</span></a>;
}
