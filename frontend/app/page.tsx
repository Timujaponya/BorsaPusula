"use client";
import Link from "next/link";
import { Dagilim, Mini } from "@/components/grafikler";
import { Baslik, Bos, Degisim, HaberRozet, Hata, Iskelet, Kart, Rozet } from "@/components/ortak";
import { useApi } from "@/lib/api";
import { KOK } from "@/lib/kok";
import { isaretli, para, sayi, tarih, tarihSaat, ton } from "@/lib/bicim";
import type { Haber, HaberPaketi, IzlemeSatir, Portfoy, Rapor, SeritOge } from "@/lib/tipler";

/** Teyitli ve bilinen bir hisseyle ilgili haberler önce gelir; eşitlikte sıra (en yeni) korunur. */
const onem = (h: Haber) => (h.teyitli ? 2 : 0) + (h.semboller?.length ? 1 : 0);

export default function Panel() {
  const serit = useApi<SeritOge[]>("piyasa");
  const izleme = useApi<IzlemeSatir[]>("izleme");
  const portfoy = useApi<Portfoy>("portfoy");
  const haber = useApi<HaberPaketi>("haberler?piyasa=BIST");
  const rapor = useApi<Rapor[]>("raporlar");
  const p = portfoy.veri;
  return (
    <div className="grid gap-5">
      <Baslik alt="Piyasanın, portföyünüzün ve izlediğiniz hisselerin bugünkü durumu.">Panel</Baslik>
      {serit.hata ? <Hata metin={serit.hata} tekrar={serit.yenile} /> : !serit.veri ? <Iskelet h={88} /> :
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 lg:grid-cols-5">{serit.veri.map((o) => (
          <div key={o.kod} className="kart !p-3.5"><div className="flex items-center justify-between gap-2"><b className="text-[13px]">{o.ad}</b><Mini d={o.mini} yukari={(o.degisim ?? 0) >= 0} /></div>
            <div className="s text-lg font-bold">{o.tur === "etf" ? para(o.deger, "USD") : sayi(o.deger, o.tur === "kur" ? 4 : 2)}</div>
            <div className="flex justify-between text-xs"><Degisim x={o.degisim} /><span className="s text-ikincil">{o.bayat && o.gun ? "! " : ""}{tarih(o.gun)}</span></div></div>))}</div>}
      <div className="grid items-start gap-5 lg:grid-cols-[1.6fr_1fr]">
        <Kart baslik="İzleme Listesi" sag={<Link className="bag text-[13px]" href="/tarayici">Yeni hisse bul →</Link>}>
          {izleme.hata ? <Hata metin={izleme.hata} tekrar={izleme.yenile} /> : !izleme.veri ? <Iskelet h={36} n={5} /> : !izleme.veri.length ? <Bos>Listeniz boş. Üstteki aramadan bir hisse açıp “İzlemeye Al” düğmesine basın.</Bos> :
            <div className="tablo-kap"><table className="tablo" data-testid="izleme"><thead><tr><th>Hisse</th><th className="r">Fiyat</th><th className="r">Gün</th><th className="r">Puan</th><th className="c">Sonuç</th><th className="c">Karar</th></tr></thead><tbody>
              {izleme.veri.map((x) => <tr key={x.kod}><td><Link className="bag s" href={`/hisse/${encodeURIComponent(x.kisa)}`}>{x.kisa}</Link><div className="text-xs text-ikincil">{x.hata ? `! ${x.hata}` : x.ad}</div></td><td className="r">{para(x.fiyat, x.para_birimi)}</td><td className="r"><Degisim x={x.degisim} /></td><td className="r">{sayi(x.puan, 0)}</td><td className="c"><Rozet k={x.durum} /></td><td className="c"><Rozet k={x.karar} genis /></td></tr>)}</tbody></table></div>}
        </Kart>
        <div className="grid gap-5">
          <Kart baslik="Midas Portföyüm" sag={<Link className="bag text-[13px]" href="/portfoy">Portföy →</Link>}>
            {portfoy.hata ? <Hata metin={portfoy.hata} tekrar={portfoy.yenile} /> : !p ? <Iskelet h={90} /> : !p.satirlar.length ? <Bos>Henüz işlem yok. <Link className="bag" href="/portfoy">İşlem ekleyin veya Midas dosyanızı aktarın.</Link></Bos> : <>
              <div className="s text-2xl font-bold">{para(p.toplam_try, "TRY")}</div><div className="s text-ikincil">{para(p.toplam_usd, "USD")}</div>
              <p className={`my-2 text-[13px] ${ton(p.kar_zarar_try)}`}>Açık kâr/zarar: <b className="s">{isaretli(p.kar_zarar_try, (v) => para(v, "TRY"))}</b></p><Dagilim parcalar={p.satirlar.filter((x) => x.agirlik != null).map((x) => ({ ad: x.kisa, oran: x.agirlik! }))} /></>}
          </Kart>
          <Kart baslik="Son Raporlar" sag={<Link className="bag text-[13px]" href="/raporlar">Tümü →</Link>}>
            {rapor.hata ? <Hata metin={rapor.hata} tekrar={rapor.yenile} /> : !rapor.veri ? <Iskelet h={60} /> : !rapor.veri.length ? <p className="text-ikincil">Henüz rapor üretilmedi.</p> :
              <ul className="grid gap-2 text-[13px]">{rapor.veri.slice(0, 4).map((r) => <li key={r.id} className="min-w-0"><a className="bag block truncate" href={`${KOK}/api/raporlar/${r.id}/dosya?indir=false`} target="_blank" rel="noopener">{r.dosya}</a><span className="s text-xs text-ikincil">{tarihSaat(r.olusturuldu)}</span></li>)}</ul>}
          </Kart>
        </div>
      </div>
      <Kart baslik="Öne Çıkan Güvenilir Haberler" sag={<Link className="bag text-[13px]" href="/haberler">Tüm haberler →</Link>}>
        {haber.hata ? <Hata metin={haber.hata} tekrar={haber.yenile} /> : !haber.veri ? <Iskelet h={44} n={3} /> : !haber.veri.haberler.length ? <p className="text-ikincil">Şu anda güvenilir kaynaklardan haber alınamadı.</p> :
          <ul className="divide-y divide-cizgi">{[...haber.veri.haberler].sort((a, b) => onem(b) - onem(a)).slice(0, 6).map((h) => <li key={h.url + h.baslik} className="flex flex-wrap items-center justify-between gap-2 py-2.5"><a href={h.url} target="_blank" rel="noopener noreferrer" className="min-w-0 no-underline hover:underline">{h.baslik}<span className="block text-xs text-ikincil">{h.kaynak} · {tarihSaat(h.zaman)}</span></a><HaberRozet r={h.rozet} /></li>)}</ul>}
      </Kart>

    </div>
  );
}
