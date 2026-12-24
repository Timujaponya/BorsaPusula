"use client";
import { useEffect, useState } from "react";
import { api, raporUret, useApi } from "@/lib/api";
import { kararTon, para, tarih, tarihSaat } from "@/lib/bicim";
import type { Analiz, IzlemeSatir, Sekme, Yorum } from "@/lib/tipler";
import { Degisim, Hata, isikTon, Iskelet, Kart, OK, Terim } from "../ortak";
import { GrafikSekmesi } from "./grafik";
import { BacktestSekmesi, HaberSekmesi, PerformansSekmesi, SinyalSekmesi, TemelSekmesi } from "./sekmeler";

/** "-%12" ifadesinin satır sonunda bölünmesini önler. */
const bitisik = (m: string) => m.replace(/([+-])%/g, "$1\u2060%");
const SEKMELER: [Sekme, string][] = [["grafik", "Grafik ve İşlem Planı"], ["sinyaller", "Sinyal Matrisi ve Pivotlar"], ["performans", "Performans ve Risk"], ["backtest", "Backtest"], ["temel", "Temel ve Rakipler"], ["haberler", "Haberler"]];

export function HisseEkrani({ kod }: { kod: string }) {
  const [taze, setTaze] = useState(0);
  const { veri: a, hata, yukleniyor, yenile } = useApi<Analiz>(`hisse/${encodeURIComponent(kod)}${taze ? `?taze=true&n=${taze}` : ""}`);
  const [sekme, setSekme] = useState<Sekme>("grafik");
  useEffect(() => {
    const oku = () => { const h = location.hash.slice(1) as Sekme; if (SEKMELER.some(([k]) => k === h)) setSekme(h); };
    oku();
    window.addEventListener("hashchange", oku);
    return () => window.removeEventListener("hashchange", oku);
  }, []);
  const git = (s: Sekme, kaydir = true) => {
    setSekme(s);
    history.replaceState(null, "", `#${s}`);
    if (kaydir) requestAnimationFrame(() => document.getElementById("uzman")?.scrollIntoView({ behavior: "smooth", block: "start" }));
  };
  if (hata) return <Hata metin={hata} tekrar={yenile} />;
  if (yukleniyor || !a) return <><Iskelet h={70} /><div className="mt-4"><Iskelet h={260} n={3} /></div></>;
  return (
    <div className="grid gap-5">
      <Ust a={a} yenile={() => setTaze(Date.now())} />
      <KararPaneli a={a} git={git} />
      <div id="uzman" className="scroll-mt-28 lg:scroll-mt-16">
        <div role="tablist" aria-label="Uzman ekranları" className="mb-4 flex gap-1 overflow-x-auto border-b border-cizgi">
          {SEKMELER.map(([k, ad], i) => (
            <button key={k} role="tab" id={`sekme-${k}`} aria-selected={sekme === k} aria-controls="sekme-icerik" tabIndex={sekme === k ? 0 : -1} onClick={() => git(k, false)}
              onKeyDown={(e) => {
                const y = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
                if (!y) return;
                const h = SEKMELER[(i + y + SEKMELER.length) % SEKMELER.length][0];
                git(h, false);
                document.getElementById(`sekme-${h}`)?.focus();
              }}
              className={`-mb-px whitespace-nowrap border-b-2 px-3.5 py-2.5 text-[13px] font-semibold ${sekme === k ? "border-eylem text-metin" : "border-transparent text-ikincil hover:text-metin"}`}>{ad}</button>
          ))}
        </div>
        <div role="tabpanel" id="sekme-icerik" aria-labelledby={`sekme-${sekme}`}>
          {sekme === "grafik" && <GrafikSekmesi a={a} />}
          {sekme === "sinyaller" && <SinyalSekmesi a={a} />}
          {sekme === "performans" && <PerformansSekmesi a={a} />}
          {sekme === "backtest" && <BacktestSekmesi a={a} />}
          {sekme === "temel" && <TemelSekmesi a={a} />}
          {sekme === "haberler" && <HaberSekmesi a={a} />}
        </div>
      </div>

    </div>
  );
}

function Ust({ a, yenile }: { a: Analiz; yenile: () => void }) {
  const [izlenen, setIzlenen] = useState<boolean | null>(null);
  const [is, setIs] = useState<string | null>(null);
  const [ileti, setIleti] = useState<{ hata: boolean; metin: string } | null>(null);
  useEffect(() => { api<IzlemeSatir[]>("izleme").then((l) => setIzlenen(l.some((x) => x.kod === a.sembol))).catch(() => {}); }, [a.sembol]);
  const pdf = async (tur: string) => {
    setIs(tur); setIleti(null);
    try { const r = await raporUret({ tur, semboller: [a.kisa] }); setIleti({ hata: false, metin: `${r.dosya} hazır, indiriliyor.` }); }
    catch (e) { setIleti({ hata: true, metin: (e as Error).message }); }
    setIs(null);
  };
  const izle = async () => {
    try { await api(`izleme/${encodeURIComponent(a.sembol)}`, { yontem: izlenen ? "DELETE" : "PUT" }); setIzlenen(!izlenen); }
    catch (e) { setIleti({ hata: true, metin: (e as Error).message }); }
  };
  return (
    <div>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2"><h1 className="text-[28px] font-bold leading-tight">{a.kisa}</h1>
            <span className="rozet text-ikincil">{a.veri.gecikme}</span>{a.veri.bayat && <span className="rozet text-notr">! Eski kayıt</span>}</div>
          <p className="text-ikincil">{a.ad} · {a.piyasa === "BIST" ? "Borsa İstanbul" : "ABD"} · {a.sektor}</p>
        </div>
        <div className="text-right">
          <div className="s text-[30px] font-bold leading-tight" data-testid="fiyat">{para(a.fiyat, a.para_birimi)}</div>
          <div><Degisim x={a.degisim} /> <span className="s text-ikincil">· {para(a.fiyat_diger.fiyat, a.fiyat_diger.para_birimi)}</span></div>
        </div>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <button className="dugme dugme-ana" disabled={!!is} onClick={() => pdf("kapsamli")}>{is === "kapsamli" ? "Hazırlanıyor…" : "PDF Rapor İndir (7 sayfa)"}</button>
        <button className="dugme" disabled={!!is} onClick={() => pdf("ozet")}>{is === "ozet" ? "Hazırlanıyor…" : "Tek Sayfa Özet PDF"}</button>
        <button className="dugme" disabled={izlenen === null} aria-pressed={!!izlenen} onClick={izle}>{izlenen ? "★ İzleniyor" : "☆ İzlemeye Al"}</button>
        <button className="dugme" onClick={yenile}>Yenile</button>
        <span className="text-xs text-ikincil">Fiyat günü {tarih(a.gun)} · Alındı {tarihSaat(a.veri.alindi)}</span>
      </div>
      {ileti && <p role="status" className={`mt-2 text-[13px] ${ileti.hata ? "text-neg" : "text-poz"}`}>{ileti.hata ? "! " : "✓ "}{ileti.metin}</p>}
    </div>
  );
}

function KararPaneli({ a, git }: { a: Analiz; git: (s: Sekme) => void }) {
  const k = a.karar;
  const { veri: y } = useApi<Yorum>(`hisse/${encodeURIComponent(a.kisa)}/yorum`);
  const zemin = k.durum === "POZİTİF" ? "border-poz/50 bg-poz/10" : k.durum === "NEGATİF" ? "border-neg/50 bg-neg/10" : "border-notr/50 bg-notr/10";
  return (
    <section aria-label="Tek bakışta sonuç" className="grid gap-4" data-testid="karar">
      <div className={`grid gap-5 rounded-xl border p-5 lg:grid-cols-[300px_1fr] ${zemin}`}>
        <div>
          <div className={`text-[15px] font-semibold ${kararTon(k.durum)}`}>Birleşik Sonuç: {k.durum}</div>
          <div className={`text-[44px] font-bold leading-tight ${kararTon(k.durum)}`}><span aria-hidden>{k.durum === "POZİTİF" ? "▲" : k.durum === "NEGATİF" ? "▼" : "■"} </span>{k.karar}</div>
          <div className="mt-1"><span className="s text-2xl font-bold">{k.puan ?? "—"}</span><span className="text-ikincil"> / 100 </span><Terim ad="Bileşik Puan"><span className="text-ikincil">bileşik puan</span></Terim></div>
          <p className="mt-1 text-xs text-ikincil">{tarih(a.sinyal_gunu)} kapanışına göre</p>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {k.sutunlar.map((s) => (
            <button key={s.anahtar} onClick={() => git(s.sekme)} className="kart !p-3.5 text-left hover:!border-eylem">
              <span className="block text-[13px] font-semibold text-ikincil">{s.ad}</span>
              <span className={`mt-1 flex items-baseline justify-between text-lg font-bold ${isikTon(s.isik)}`}><span><span aria-hidden>{OK[s.isik]} </span>{s.metin}</span><span className="s">{s.puan ?? "—"}</span></span>
              <span className={`mt-2 block h-1.5 rounded-full bg-cizgi ${isikTon(s.isik)}`}><span className="block h-full rounded-full bg-current" style={{ width: `${s.puan ?? 0}%` }} /></span>
              <span className="mt-2 block text-xs text-ikincil">Ağırlık %{Math.round(s.agirlik * 100)} · Detay →</span>
            </button>))}
        </div>
        {k.notlar.length > 0 && <ul className="text-[13px] lg:col-span-2">{k.notlar.map((n) => <li key={n}><b className="text-notr">! </b>{n}</li>)}</ul>}
      </div>
      <div className="grid gap-4 md:grid-cols-2">
        {([["Artılar (+)", a.artilar, "+", "text-poz"], ["Eksiler (-)", a.eksiler, "-", "text-neg"]] as const).map(([ad, l, isaret, ton]) => (
          <Kart key={ad} baslik={<span className={ton}>{ad}</span>}>
            <ul className="grid gap-2.5">{l.map((m) => (
              <li key={m.metin} className="grid grid-cols-[16px_1fr_auto] gap-2"><b className={`s ${ton}`} aria-hidden>{isaret}</b><span>{bitisik(m.metin)}</span>
                <button className="bag self-start text-[13px]" onClick={() => git(m.sekme)}>Detay →</button></li>))}
              {!l.length && <li className="text-ikincil">Öne çıkan bir madde bulunmadı.</li>}</ul>
          </Kart>))}
      </div>
      <Kart className="!border-ai/40" baslik={y?.kaynak === "ai" ? "Yapay Zeka Özeti" : "Özet Yorum"} sag={y?.model && <span className="text-xs text-ikincil">{y.model}</span>}>
        {!y ? <Iskelet h={48} /> : <>
          <p className="max-w-4xl">{bitisik(y.ozet)}</p>
          {y.kaynak === "ai" && <div className="mt-3 grid gap-4 md:grid-cols-2">{([["Boğa senaryosu", y.boga, "+", "text-poz"], ["Ayı senaryosu", y.ayi, "-", "text-neg"]] as const).map(([ad, l, i, t]) => <div key={ad}><b className={t}>{ad}</b><ul>{l.map((m) => <li key={m}><span className={`s ${t}`}>{i} </span>{m}</li>)}</ul></div>)}</div>}
          {y.uyari && <p className="mt-2 text-xs text-notr">! {y.uyari}</p>}
        </>}
      </Kart>
    </section>
  );
}
