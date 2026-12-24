"use client";
import { useMemo, useState } from "react";
import { useApi } from "@/lib/api";
import { para, sayi, yuzde } from "@/lib/bicim";
import type { Analiz, GrafikVeri } from "@/lib/tipler";
import { ALT_PANELLER, CIZGILER, MumGrafik } from "../grafikler";
import { Degisim, Hata, Iskelet, Kart, Secim, Terim } from "../ortak";

const DILIM = [["15m", "15 dk"], ["1h", "1 saat"], ["4h", "4 saat"], ["1D", "Günlük"], ["1W", "Haftalık"], ["1M", "Aylık"]] as const;

export function GrafikSekmesi({ a }: { a: Analiz }) {
  const [dilim, setDilim] = useState<string>("1D");
  const [pb, setPb] = useState<string>(a.para_birimi);
  const [cizgiler, setCizgiler] = useState(["ema20", "ema50", "ema200"]);
  const [paneller, setPaneller] = useState(["rsi"]);
  const [ek, setEk] = useState({ seviye: true, plan: false, haber: true });
  const { veri, hata, yukleniyor, yenile } = useApi<GrafikVeri>(`hisse/${encodeURIComponent(a.sembol)}/grafik?dilim=${dilim}&para=${pb}`);
  const haberler = useMemo(() => (ek.haber ? a.haber.haberler.filter((h) => !h.rutin) : null), [ek.haber, a]);
  const cevir = (l: string[], set: (x: string[]) => void, k: string) => set(l.includes(k) ? l.filter((x) => x !== k) : [...l, k]);
  const kutu = (k: string, ad: string, terim: string | null, acik: boolean, tikla: () => void, renk?: string) => (
    <label key={k} className="flex cursor-pointer items-center gap-1.5 whitespace-nowrap text-[13px]"><input type="checkbox" checked={acik} onChange={tikla} className="accent-[var(--accent-brand)]" />
      {renk && <span className="h-0.5 w-3" style={{ background: renk }} />}{terim ? <Terim ad={terim}>{ad}</Terim> : ad}</label>);
  return (
    <div className="grid gap-4">
      <Kart>
        <div className="mb-3 flex flex-wrap items-center gap-3">
          <Secim ad="Zaman dilimi" deger={dilim} sec={setDilim} secenekler={DILIM} />
          <Secim ad="Para birimi" deger={pb} sec={setPb} secenekler={[["TRY", "TL (₺)"], ["USD", "Dolar ($)"]]} />
          {pb !== a.para_birimi && <span className="text-xs text-ikincil">O günkü USD/TRY kuruyla çevrildi; seviye çizgileri kendi para biriminde gösterilir.</span>}
        </div>
        {hata ? <Hata metin={hata} tekrar={yenile} /> : yukleniyor || !veri ? <Iskelet h={560} /> :
          <MumGrafik v={veri} cizgiler={cizgiler} paneller={paneller} analiz={a} dilim={dilim} seviyeler={ek.seviye} plan={ek.plan} haberler={haberler} />}
        <details className="mt-3 border-t border-cizgi pt-3" open>
          <summary className="text-[13px] font-semibold">Göstergeler</summary>
          <div className="mt-2 grid gap-2.5">
            <div className="flex flex-wrap gap-x-4 gap-y-1.5">{kutu("sv", "Destek / Direnç", "Destek / Direnç", ek.seviye, () => setEk({ ...ek, seviye: !ek.seviye }))}{kutu("pl", "Stop ve hedefler", "Stop-Loss", ek.plan, () => setEk({ ...ek, plan: !ek.plan }))}{kutu("hb", "Haber günleri (H)", null, ek.haber, () => setEk({ ...ek, haber: !ek.haber }))}</div>
            <div className="flex flex-wrap gap-x-4 gap-y-1.5">{Object.entries(CIZGILER).map(([k, c]) => kutu(k, c.ad, c.terim, cizgiler.includes(k), () => cevir(cizgiler, setCizgiler, k), c.anahtarlar[0][1]))}</div>
            <div className="flex flex-wrap gap-x-4 gap-y-1.5">{Object.entries(ALT_PANELLER).map(([k, c]) => kutu(k, c.ad, c.terim, paneller.includes(k), () => cevir(paneller, setPaneller, k)))}</div>
          </div>
        </details>
      </Kart>
      <div className="grid gap-4 lg:grid-cols-2"><PlanKarti a={a} /><SeviyeKarti a={a} /></div>
    </div>
  );
}

function PlanKarti({ a }: { a: Analiz }) {
  const p = a.plan;
  const f = (x: number) => para(x, a.para_birimi);
  return (
    <Kart baslik="ATR Tabanlı İşlem Planı">
      {!p ? <p className="text-ikincil">Plan için yeterli fiyat geçmişi yok.</p> : <>
        <div className="tablo-kap"><table className="tablo"><thead><tr><th>Seviye</th><th className="r">Fiyat</th><th className="r">Girişe göre</th><th>Dayanak</th></tr></thead><tbody>
          <tr><td>Giriş bölgesi</td><td className="r">{f(p.giris_alt)} – {f(p.giris_ust)}</td><td className="r">—</td><td>Son kapanış ve destek</td></tr>
          <tr><td><Terim ad="Stop-Loss" /></td><td className="r">{f(p.stop)}</td><td className="r"><Degisim x={p.stop_oran} /></td><td className="first-letter:uppercase">{p.stop_dayanak}</td></tr>
          <tr><td>Hedef 1</td><td className="r">{f(p.hedef1)}</td><td className="r"><Degisim x={p.hedef1_oran} /></td><td className="first-letter:uppercase">{p.hedef1_dayanak}</td></tr>
          <tr><td>Hedef 2</td><td className="r">{f(p.hedef2)}</td><td className="r"><Degisim x={p.hedef2_oran} /></td><td>Sonraki seviye</td></tr></tbody></table></div>
        <p className="mt-3 flex flex-wrap gap-x-5 text-[13px]"><span><Terim ad="Risk/Ödül" />: <b className="s">{sayi(p.ro1, 1)}</b> / <b className="s">{sayi(p.ro2, 1)}</b></span><span><Terim ad="ATR">ATR (14)</Terim>: <b className="s">{f(p.atr)}</b> ({yuzde(p.atr_oran, false)})</span></p>
        {a.karar.sade_karar !== "AL" && <p className="mt-2 text-[13px]"><b className="text-notr">! </b>Birleşik sonuç AL değildir; seviyeler yalnızca izleme amaçlıdır.</p>}</>}
    </Kart>
  );
}

function SeviyeKarti({ a }: { a: Analiz }) {
  const l = [...a.destek_direnc.direnc.map((s, i) => ({ ...s, ad: `▼ Direnç ${i + 1}`, t: "text-neg" })).reverse(), ...a.destek_direnc.destek.map((s, i) => ({ ...s, ad: `▲ Destek ${i + 1}`, t: "text-poz" }))];
  return (
    <Kart baslik={<Terim ad="Destek / Direnç">Otomatik Destek ve Dirençler</Terim>}>
      {!l.length ? <p className="text-ikincil">Belirgin bir bölge bulunamadı.</p> :
        <table className="tablo"><thead><tr><th>Bölge</th><th className="r">Fiyat</th><th className="r">Uzaklık</th><th className="r">Dokunma</th></tr></thead>
          <tbody>{l.map((s) => <tr key={s.ad}><td className={`font-semibold ${s.t}`}>{s.ad}</td><td className="r">{para(s.fiyat, a.para_birimi)}</td><td className="r">{yuzde(s.fiyat / a.fiyat - 1)}</td><td className="r">{s.dokunma}</td></tr>)}</tbody></table>}
    </Kart>
  );
}
