"use client";
import Link from "next/link";
import { useState } from "react";
import { useApi } from "@/lib/api";
import { sayi, tarihSaat } from "@/lib/bicim";
import type { HaberPaketi } from "@/lib/tipler";
import { Bos, HaberRozet, Hata, Iskelet, Kart, Secim, Terim } from "./ortak";

export function HaberListesi({ yol }: { yol: string }) {
  const { veri, hata, yukleniyor, yenile } = useApi<HaberPaketi>(yol);
  const [katman, setKatman] = useState("tum");
  const [duygu, setDuygu] = useState("tum");
  const [teyit, setTeyit] = useState(false);
  if (hata) return <Hata metin={hata} tekrar={yenile} />;
  if (yukleniyor || !veri) return <Iskelet h={92} n={5} />;
  const l = veri.haberler.filter((h) => (katman === "tum" || h.katman === katman) && (duygu === "tum" || h.duygu_etiket === duygu) && (!teyit || h.teyitli));
  const bozuk = veri.kaynaklar.filter((k) => !k.calisiyor);
  const say = (e: string) => veri.haberler.filter((h) => h.duygu_etiket === e).length;
  const n = veri.haberler.length || 1;
  return (
    <Kart>
      <div className="mb-4 flex flex-wrap items-center gap-3">
        <Secim ad="Kaynak katmanı" deger={katman} sec={setKatman} secenekler={[["tum", "Tümü"], ["resmi", "Resmi"], ["ana_akim", "Ana Akım"], ["derin", "Derin Araştırma"]]} />
        <Secim ad="Duygu" deger={duygu} sec={setDuygu} secenekler={[["tum", "Tüm duygular"], ["Pozitif", "▲ Pozitif"], ["Nötr", "■ Nötr"], ["Negatif", "▼ Negatif"]]} />
        <label className="flex items-center gap-1.5 text-[13px]"><input type="checkbox" checked={teyit} onChange={(e) => setTeyit(e.target.checked)} className="accent-[var(--accent-brand)]" /><Terim ad="Teyit">Yalnız teyitli</Terim></label>
      </div>
      {veri.haberler.length > 0 && <div className="mb-4"><div className="flex h-2 gap-0.5 overflow-hidden rounded-full" aria-hidden>{([["Pozitif", "bg-poz"], ["Nötr", "bg-notr"], ["Negatif", "bg-neg"]] as const).map(([e, c]) => <span key={e} className={c} style={{ width: `${(say(e) / n) * 100}%` }} />)}</div>
        <p className="mt-1 text-xs text-ikincil">Haber duygusu: ▲ {say("Pozitif")} pozitif · ■ {say("Nötr")} nötr · ▼ {say("Negatif")} negatif · {veri.elenen} içerik güven filtresinde elendi</p></div>}
      {bozuk.length > 0 && <p className="mb-3 text-[13px]"><b className="text-notr">! </b>Şu anda ulaşılamayan kaynaklar: {bozuk.map((k) => k.ad).join(", ")}. Liste eksik olabilir.{bozuk.some((k) => k.ad === "SEC EDGAR") && " SEC, isteklerde iletişim bilgisi ister: .env dosyasındaki SEC_USER_AGENT alanına adınızı ve e-posta adresinizi yazın."}</p>}
      {!l.length ? <Bos>Bu ölçütlere uyan güvenilir haber bulunamadı.</Bos> :
        <ul className="divide-y divide-cizgi">{l.map((h) => (
          <li key={h.url + h.baslik} className="py-3.5 first:pt-0 last:pb-0" data-testid="haber">
            <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-1"><a href={h.url} target="_blank" rel="noopener noreferrer" className="max-w-4xl font-semibold no-underline hover:underline">{h.baslik_tr ?? h.baslik} <span aria-label="yeni sekmede açılır" className="text-ikincil">↗</span></a><HaberRozet r={h.rozet} /></div>
            {h.baslik_tr && <p className="text-xs text-ikincil">Özgün başlık: {h.baslik} (yapay zeka çevirisi)</p>}
            <p className="mt-0.5 max-w-4xl text-[13px] text-ikincil">{h.ozet_tr}</p>
            <p className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ikincil"><b className={h.duygu >= 20 ? "text-poz" : h.duygu <= -20 ? "text-neg" : "text-notr"}>{h.duygu >= 20 ? "▲" : h.duygu <= -20 ? "▼" : "■"} {h.duygu_etiket} ({h.duygu > 0 ? "+" : ""}{sayi(h.duygu, 0)})</b><span>{h.kaynak} · {h.katman_ad}</span><span>{h.konu}</span><span>{h.ufuk}</span><span className="s">{tarihSaat(h.zaman)}</span>
              {h.semboller?.map((s) => <Link key={s} className="bag s" href={`/hisse/${s}`}>{s}</Link>)}</p>
          </li>))}</ul>}
    </Kart>
  );
}
