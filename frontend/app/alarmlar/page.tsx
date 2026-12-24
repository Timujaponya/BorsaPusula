"use client";
import Link from "next/link";
import { useState } from "react";
import { Arama } from "@/components/arama";
import { Baslik, Bos, Hata, Iskelet, Kart } from "@/components/ortak";
import { api, useApi } from "@/lib/api";
import { para, sayi, sayiOku, tarihSaat } from "@/lib/bicim";
import type { AlarmPaketi } from "@/lib/tipler";

export default function Alarmlar() {
  const { veri, hata, yenile } = useApi<AlarmPaketi>("alarmlar");
  const [son, setSon] = useState<AlarmPaketi>();
  if (veri && veri !== son) setSon(veri); // yenilenirken eski liste ekranda kalır
  const [f, setF] = useState({ sembol: "", tur: "fiyat_ust", esik: "" }), [n, setN] = useState(0);
  const [m, setM] = useState<{ hata: boolean; metin: string } | null>(null);
  const yap = async (is: () => Promise<string | null>) => { try { const metin = await is(); setM(metin ? { hata: false, metin } : null); yenile(); } catch (e) { setM({ hata: true, metin: (e as Error).message }); } };
  if (hata && !son) return <Hata metin={hata} tekrar={yenile} />;
  if (!son) return <Iskelet h={200} n={2} />;
  const esikli = son.turler.find((t) => t.kod === f.tur)?.esikli;
  const kaydet = () => yap(async () => {
    if (!f.sembol) throw new Error("Listeden bir hisse seçin.");
    const esik = esikli ? sayiOku(f.esik || "x") : null;
    if (esik !== null && !Number.isFinite(esik)) throw new Error("Eşik için geçerli bir sayı girin.");
    await api("alarmlar", { govde: { sembol: f.sembol, tur: f.tur, esik } });
    setF({ ...f, sembol: "", esik: "" }); setN(n + 1);
    return `${f.sembol} alarmı kuruldu.`;
  });
  return (
    <div className="grid gap-4">
      <Baslik alt="Fiyat, gösterge, karar değişimi ve kritik resmi bildirimler için uyarı kurun. Alarmlar uygulama açıkken denetlenir."
        sag={<button className="dugme" onClick={() => yap(async () => { const r = await api<{ calan: number }>("alarmlar/denetle", { yontem: "POST" }); return r.calan ? `${r.calan} alarm çaldı.` : "Denetlendi, çalan alarm yok."; })}>Şimdi Denetle</button>}>Alarmlar</Baslik>
      {m && <p role="status" className={m.hata ? "text-neg" : "text-poz"}>{m.hata ? "! " : "✓ "}{m.metin}</p>}
      <Kart baslik="Yeni Alarm"><form className="grid items-end gap-3 md:grid-cols-[1.2fr_1.4fr_140px_auto]" onSubmit={(e) => { e.preventDefault(); void kaydet(); }}>
        <div><span className="etiket">Hisse {f.sembol && <>· Seçili: <b className="s text-metin">{f.sembol}</b></>}</span><Arama key={n} temizle={false} secildi={(k) => setF((e) => ({ ...e, sembol: k }))} /></div>
        <label><span className="etiket">Koşul</span><select className="girdi" value={f.tur} onChange={(e) => setF({ ...f, tur: e.target.value })}>{son.turler.map((t) => <option key={t.kod} value={t.kod}>{t.ad}</option>)}</select></label>
        <label><span className="etiket">Eşik</span><input className="girdi s" inputMode="decimal" disabled={!esikli} placeholder={esikli ? "" : "Gerekmez"} value={esikli ? f.esik : ""} onChange={(e) => setF({ ...f, esik: e.target.value })} /></label>
        <button className="dugme dugme-ana">Alarm Kur</button></form></Kart>
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <Kart baslik="Kurulu Alarmlar">{!son.alarmlar.length ? <Bos>Kurulu alarm yok.</Bos> : <ul className="divide-y divide-cizgi" data-testid="alarmlar">{son.alarmlar.map((a) => (
          <li key={a.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5"><span><Link className="bag s" href={`/hisse/${a.kisa}`}>{a.kisa}</Link> {a.tur_ad}{a.esik != null && <b className="s">: {a.tur.startsWith("fiyat") ? para(a.esik, a.para_birimi) : sayi(a.esik, 1)}</b>}{!a.aktif && <span className="rozet ml-2 text-ikincil">DURAKLATILDI</span>}</span>
            <span className="flex gap-1.5"><button className="dugme !px-2.5 !py-1" onClick={() => yap(async () => { await api(`alarmlar/${a.id}?aktif=${!a.aktif}`, { yontem: "PATCH" }); return null; })}>{a.aktif ? "Duraklat" : "Sürdür"}</button><button className="dugme !px-2.5 !py-1" aria-label={`${a.kisa} alarmını sil`} onClick={() => yap(async () => { await api(`alarmlar/${a.id}`, { yontem: "DELETE" }); return "Alarm silindi."; })}>Sil</button></span></li>))}</ul>}</Kart>
        <Kart baslik="Son Uyarılar" sag={son.olaylar.some((o) => !o.okundu) && <button className="dugme !py-1" onClick={() => yap(async () => { await api("alarmlar/okundu", { yontem: "POST" }); return null; })}>Tümünü okundu say</button>}>
          {!son.olaylar.length ? <p className="text-ikincil">Henüz çalan alarm yok.</p> : <ul className="divide-y divide-cizgi">{son.olaylar.map((o) => <li key={o.id} className="py-2.5">{!o.okundu && <b className="text-notr">Yeni · </b>}{o.ileti}<span className="s block text-xs text-ikincil">{tarihSaat(o.zaman)}</span></li>)}</ul>}</Kart>
      </div>

    </div>
  );
}
