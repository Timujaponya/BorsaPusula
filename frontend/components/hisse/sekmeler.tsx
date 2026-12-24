"use client";
import Link from "next/link";
import { useState } from "react";
import { useApi } from "@/lib/api";
import { buyukPara, carpan, isaretli, para, sayi, tarih, ton, yuzde, type Sayi } from "@/lib/bicim";
import type { Analiz, Rakip } from "@/lib/tipler";
import { HaberListesi } from "../haberler";
import { Degisim, Hata, Iskelet, Kart, Kpi, Rozet, Secim, SiraliTablo, Terim, type Kolon } from "../ortak";

const D = ["1h", "4h", "1D", "1W"];
const OKLAR: Record<string, string> = { "1": "▲ AL", "0": "■ NÖTR", "-1": "▼ SAT" };

export function SinyalSekmesi({ a }: { a: Analiz }) {
  const m = a.sinyaller.matris;
  const [pv, setPv] = useState("Günlük");
  return (
    <div className="grid gap-4">
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">{D.map((d) => {
        const [o, t] = [m[d].osilator_ozet, m[d].ortalama_ozet];
        return <div key={d} className="kart !p-4"><div className="text-xs text-ikincil">{m[d].ad}</div><div className="my-1.5"><Rozet k={m[d].etiket} genis /></div>
          <div className="s text-xs text-ikincil">AL {o.al + t.al} · NÖTR {o.notr + t.notr} · SAT {o.sat + t.sat}</div><div className="s mt-1 text-xs">Puan {isaretli(m[d].puan, (v) => sayi(v, 0))}</div></div>;
      })}</div>
      {([["Osilatörler", "osilatorler", "osilator_ozet"], ["Trend ve Hareketli Ortalamalar", "ortalamalar", "ortalama_ozet"]] as const).map(([ad, k, oz]) => (
        <Kart key={k} baslik={ad}><div className="tablo-kap"><table className="tablo min-w-[760px]"><thead><tr><th>Gösterge</th>{D.map((d) => <th key={d} className="r" colSpan={2}>{m[d].ad}</th>)}</tr></thead><tbody>
          {m["1D"][k].map((g) => <tr key={g.ad}><td><Terim ad={g.terim}>{g.ad}</Terim></td>{D.map((d) => {
            const x = m[d][k].find((y) => y.ad === g.ad);
            return [<td key={d} className="r">{x?.metin ?? "—"}</td>, <td key={d + "k"} className={`c w-24 text-xs font-bold ${x?.karar === 1 ? "text-poz" : x?.karar === -1 ? "text-neg" : x?.karar === 0 ? "text-notr" : "text-ikincil"}`}>{x?.karar == null ? "—" : OKLAR[x.karar]}</td>];
          })}</tr>)}
          <tr><td><b>Özet</b></td>{D.map((d) => [<td key={d} />, <td key={d + "o"} className="c"><Rozet k={m[d][oz].etiket} /></td>])}</tr></tbody></table></div></Kart>))}
      <Kart baslik={<Terim ad="Pivot">Pivot Seviyeleri</Terim>} sag={<Secim ad="Pivot dönemi" deger={pv} sec={setPv} secenekler={Object.keys(a.pivotlar).map((k) => [k, k] as const)} />}>
        <div className="tablo-kap"><table className="tablo"><thead><tr><th>Seviye</th>{["Klasik", "Fibonacci", "Camarilla"].map((t) => <th key={t} className="r">{t}</th>)}</tr></thead><tbody>
          {["R3", "R2", "R1", "P", "S1", "S2", "S3"].map((s) => <tr key={s}><td className={`font-bold ${s[0] === "R" ? "text-neg" : s[0] === "S" ? "text-poz" : ""}`}>{s} <span className="text-xs font-normal text-ikincil">{s[0] === "R" ? "direnç" : s[0] === "S" ? "destek" : "pivot"}</span></td>
            {["Klasik", "Fibonacci", "Camarilla"].map((t) => <td key={t} className="r">{para(a.pivotlar[pv]?.[t]?.[s], a.para_birimi)}</td>)}</tr>)}</tbody></table></div>
        <p className="mt-3 text-xs text-ikincil">Sinyaller yalnızca kapanmış mumlardan hesaplanır.</p>
      </Kart>
    </div>
  );
}

const AYLAR = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"];
const DONEM: [string, string][] = [["1H", "1 hafta"], ["1A", "1 ay"], ["3A", "3 ay"], ["6A", "6 ay"], ["YB", "Yıl başı"], ["1Y", "1 yıl"], ["3Y", "3 yıl"], ["5Y", "5 yıl"]];

export function PerformansSekmesi({ a }: { a: Analiz }) {
  const p = a.performans, m = p.metrikler, d = m.max_dusus;
  const renk = (v: Sayi) => (v == null ? undefined : `color-mix(in srgb, ${v >= 0 ? "#10B981" : "#EF4444"} ${Math.min(62, 10 + Math.abs(v) * 260)}%, var(--bg-surface))`);
  return (
    <div className="grid gap-4">
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        <Kpi ad="Volatilite (yıllık)" terim="Volatilite" deger={yuzde(m.volatilite, false, 1)} /><Kpi ad="Beta" terim="Beta" deger={sayi(m.beta)} alt={`${p.endeks_ad} karşısında`} />
        <Kpi ad="Sharpe" terim="Sharpe" deger={sayi(m.sharpe)} alt={`Risksiz ${yuzde(m.risksiz, false, 0)} varsayıldı`} /><Kpi ad="Sortino" terim="Sortino" deger={sayi(m.sortino)} />
        <Kpi ad="Max Drawdown (5 yıl)" terim="Max Drawdown" deger={yuzde(d?.oran, true, 1)} sinif="text-neg" />
      </div>
      <Kart baslik="Dönem Getirileri ve Kur Etkisi"><div className="tablo-kap"><table className="tablo min-w-[760px]"><thead><tr><th>Seri</th>{DONEM.map(([k, ad]) => <th key={k} className="r">{ad}</th>)}</tr></thead><tbody>
        {([[`${a.kisa} (${a.para_birimi})`, p.getiriler], [`${a.kisa} (${p.diger_para_birimi})`, p.diger_getiriler], [p.endeks_ad, p.endeks_getiriler]] as const).map(([ad, g]) => <tr key={ad}><td>{ad}</td>{DONEM.map(([k]) => <td key={k} className="r"><Degisim x={g[k]} o={1} ok={false} /></td>)}</tr>)}</tbody></table></div>
        <p className="mt-2 text-xs text-ikincil">İlk iki satırın farkı USD/TRY kurunun etkisidir. Fiyatlar temettü ve bölünmeye göre düzeltilmiştir.</p></Kart>
      <Kart baslik="5 Yıllık Aylık Getiri Isı Haritası (%)"><div className="tablo-kap"><table className="s w-full min-w-[760px] border-separate border-spacing-0.5 text-center text-xs" data-testid="isi">
        <thead><tr><th />{AYLAR.map((x) => <th key={x} className="py-1 font-semibold text-ikincil">{x}</th>)}<th className="font-semibold text-ikincil">Yıl</th></tr></thead>
        <tbody>{p.isi_haritasi.map((y) => <tr key={y.yil}><th className="pr-2 font-bold">{y.yil}</th>{[...y.aylar, y.toplam].map((v, i) => <td key={i} style={{ background: renk(v) }} className={`rounded py-2 ${i === 12 ? "font-bold" : ""} ${v == null ? "text-ikincil" : ""}`}>{isaretli(v == null ? null : v * 100, (n) => sayi(n, 1))}</td>)}</tr>)}</tbody></table></div></Kart>
      {d?.zirve && <Kart baslik={<Terim ad="Max Drawdown">En Büyük Düşüş</Terim>}><p>{tarih(d.zirve)} zirvesinden {tarih(d.dip)} dibine {d.dusus_gun} günde <b className="s text-neg">{yuzde(d.oran)}</b> düştü. {d.toparlanma ? <>Eski zirvesine {d.toparlanma_gun} gün sonra, {tarih(d.toparlanma)} tarihinde döndü.</> : "Eski zirvesini henüz geri alamadı."}</p></Kart>}
    </div>
  );
}

export function BacktestSekmesi({ a }: { a: Analiz }) {
  const m = a.backtestler[0]?.maliyet_modeli;
  return (
    <Kart baslik="Beş Hazır Stratejinin Midas Maliyetli Sonucu" sag={<Link className="dugme" href={`/backtest?sembol=${encodeURIComponent(a.kisa)}`}>Laboratuvarda Aç →</Link>}>
      {!a.backtestler.length ? <p className="text-ikincil">Backtest için yeterli fiyat geçmişi yok.</p> : <>
        <div className="tablo-kap"><table className="tablo min-w-[760px]"><thead><tr><th>Strateji</th><th className="r">Net getiri</th><th className="r"><Terim ad="Al-Tut" /></th><th className="r">Fark (puan)</th><th className="r">İşlem</th><th className="r"><Terim ad="Kazanma Oranı">Kazanma</Terim></th><th className="r"><Terim ad="Kâr Faktörü" /></th><th className="r">Max düşüş</th></tr></thead>
          <tbody>{a.backtestler.map((t) => <tr key={t.kod}><td><b>{t.ad}</b><div className="text-xs text-ikincil">{t.aciklama}</div></td><td className="r"><Degisim x={t.getiri} ok={false} /></td><td className="r"><Degisim x={t.al_tut_getiri} ok={false} /></td><td className="r"><Degisim x={t.al_tut_farki} /></td><td className="r">{t.islem_sayisi}</td><td className="r">{yuzde(t.kazanma_orani, false, 0)}</td><td className="r">{sayi(t.kar_faktoru)}</td><td className="r">{yuzde(t.max_dusus, true, 1)}</td></tr>)}</tbody></table></div>
        <p className="mt-3 text-xs text-ikincil">Dönem {tarih(a.backtestler[0].baslangic)} – {tarih(a.backtestler[0].bitis)}. Sinyal kapanışta oluşur, işlem sonraki açılışta yapılır. İşlem başına {m.sabit ? `${para(m.sabit, a.para_birimi)} sabit komisyon` : `${yuzde(m.oran, false)} komisyon`} ve {yuzde(m.kayma, false)} kayma düşülmüştür. Karar puanında tek bir “en iyi” strateji seçilmez, beşi birlikte değerlendirilir. Geçmiş performans geleceği garanti etmez.</p></>}
    </Kart>
  );
}

const RAKIP: Kolon<Rakip>[] = [
  { k: "ad", ad: "Hisse", deger: (r) => r.kisa, yaz: (r) => (r.secili ? <b>{r.kisa} (bu hisse)</b> : <Link className="bag" href={`/hisse/${r.kisa}`}>{r.kisa}</Link>) },
  { k: "pd", ad: "Piyasa değeri", hiza: "r", deger: (r) => r.piyasa_degeri, yaz: (r) => buyukPara(r.piyasa_degeri, r.para_birimi) },
  { k: "fk", ad: "F/K", hiza: "r", deger: (r) => r.fk, yaz: (r) => carpan(r.fk) }, { k: "pddd", ad: "PD/DD", hiza: "r", deger: (r) => r.pddd, yaz: (r) => carpan(r.pddd) },
  { k: "fd", ad: "FD/FAVÖK", hiza: "r", deger: (r) => r.fd_favok, yaz: (r) => carpan(r.fd_favok) }, { k: "roe", ad: "ROE", hiza: "r", deger: (r) => r.roe, yaz: (r) => yuzde(r.roe, false, 1) },
  { k: "nm", ad: "Net marj", hiza: "r", deger: (r) => r.net_marj, yaz: (r) => yuzde(r.net_marj, false, 1) }, { k: "nb", ad: "Net Borç/FAVÖK", hiza: "r", deger: (r) => r.net_borc_favok, yaz: (r) => carpan(r.net_borc_favok) },
  { k: "g", ad: "1Y getiri", hiza: "r", deger: (r) => r.getiri_1y, yaz: (r) => <Degisim x={r.getiri_1y} o={1} ok={false} /> }, { k: "k", ad: "Karne", hiza: "r", deger: (r) => r.karne, yaz: (r) => sayi(r.karne, 0) },
];

export function TemelSekmesi({ a }: { a: Analiz }) {
  const t = a.temel, k = t.karne;
  const { veri: rakip, hata, yenile } = useApi<Rakip[]>(a.tur === "hisse" ? `hisse/${encodeURIComponent(a.sembol)}/rakipler` : null);
  if (a.tur !== "hisse") return <Kart><p className="text-ikincil">Bu varlık bir fondur (ETF); şirket finansalları bulunmaz ve temel sütun karara katılmaz.</p></Kart>;
  const renk = (p: Sayi) => (p == null ? "text-ikincil" : p >= 60 ? "text-poz" : p < 40 ? "text-neg" : "text-notr");
  return (
    <div className="grid gap-4">
      <div className="grid gap-4 lg:grid-cols-[260px_1fr]">
        <Kart baslik="Finansal Sağlık Karnesi"><div className={`s text-4xl font-bold ${renk(k.puan)}`}>{sayi(k.puan, 0)}<span className="text-base text-ikincil"> / 100</span></div>
          <ul className="mt-3 grid gap-2.5">{Object.entries(k.gruplar).map(([g, p]) => <li key={g} className={renk(p)}><div className="flex justify-between text-[13px] font-semibold"><span>{p == null ? "○" : p >= 60 ? "▲" : p < 40 ? "▼" : "■"} {g}</span><span className="s">{sayi(p, 0)}</span></div><div className="mt-1 h-1.5 rounded-full bg-cizgi"><div className="h-full rounded-full bg-current" style={{ width: `${p ?? 0}%` }} /></div></li>)}</ul>
          <p className="mt-3 text-xs text-ikincil">Veri kapsamı {yuzde(k.kapsam, false, 0)}. Eksik oranlar puana katılmaz.</p></Kart>
        <Kart baslik="Oranlar" sag={<span className="s text-[13px] text-ikincil">Piyasa değeri {buyukPara(t.oranlar.piyasa_degeri, a.para_birimi)}</span>}><div className="grid gap-x-8 md:grid-cols-2">{["Değerleme", "Kârlılık", "Borçluluk", "Büyüme"].map((g) => <table key={g} className="tablo mb-3 self-start"><thead><tr><th colSpan={3}>{g}</th></tr></thead><tbody>
          {k.kalemler.filter((x) => x.grup === g).map((x) => <tr key={x.anahtar}><td><Terim ad={x.terim}>{x.ad}</Terim></td><td className="r">{x.metin}</td><td className={`w-28 text-xs font-semibold ${renk(x.puan)}`}>{x.uygulanmaz ? "Bankada kullanılmaz" : x.durum ? { olumlu: "▲ Olumlu", notr: "■ Orta", olumsuz: "▼ Zayıf" }[x.durum] : "—"}</td></tr>)}</tbody></table>)}</div>
          {t.oranlar.kur_cevrildi && <p className="text-xs text-ikincil">Şirket tablolarını {t.oranlar.finansal_pb} cinsinden açıklar; çarpanlar güncel kurla çevrilerek hesaplandı.</p>}</Kart>
      </div>
      <Kart baslik={`Sektör Kıyaslaması: ${a.sektor}`}>{hata ? <Hata metin={hata} tekrar={yenile} /> : !rakip ? <Iskelet h={180} /> : rakip.length < 2 ? <p className="text-ikincil">Bu hisse için tanımlı rakip yok.</p> : <SiraliTablo satirlar={rakip} kolonlar={RAKIP} anahtar={(r) => r.kod} />}</Kart>
      <div className="grid gap-4 lg:grid-cols-3">
        <Kart baslik={`Yıllık Ciro ve Net Kâr (${t.oranlar.finansal_pb})`}><table className="tablo"><thead><tr><th>Dönem</th><th className="r">Ciro</th><th className="r">Net kâr</th></tr></thead><tbody>{t.yillik.map((y) => <tr key={y.donem}><td className="s">{y.donem.slice(0, 4)}</td><td className="r">{buyukPara(y.ciro, t.oranlar.finansal_pb)}</td><td className={`r ${ton(y.net_kar)}`}>{buyukPara(y.net_kar, t.oranlar.finansal_pb)}</td></tr>)}{!t.yillik.length && <tr><td colSpan={3}>—</td></tr>}</tbody></table></Kart>
        <Kart baslik="Temettü Geçmişi"><table className="tablo"><thead><tr><th>Tarih</th><th className="r">Hisse başına</th></tr></thead><tbody>{[...t.temettuler].reverse().map((x) => <tr key={x.tarih}><td className="s">{tarih(x.tarih)}</td><td className="r">{para(x.tutar, a.para_birimi)}</td></tr>)}{!t.temettuler.length && <tr><td colSpan={2}>Kayıtlı temettü yok.</td></tr>}</tbody></table></Kart>
        <Kart baslik="Takvim ve Verim"><table className="tablo"><tbody><tr><td><Terim ad="Temettü Verimi">Temettü verimi (12 ay)</Terim></td><td className="r">{yuzde(t.oranlar.temettu_verimi, false)}</td></tr><tr><td>Beklenen bilanço</td><td className="r">{tarih(t.bilanco_tarihleri[0])}</td></tr><tr><td>Son/yaklaşan temettü</td><td className="r">{tarih(t.temettu_tarihi)}</td></tr></tbody></table></Kart>
      </div>
    </div>
  );
}

export function HaberSekmesi({ a }: { a: Analiz }) {
  const h = a.haber;
  return (
    <div className="grid gap-4">
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Kpi ad="Duygu skoru" terim="Duygu Skoru" deger={isaretli(h.skor, (v) => sayi(v, 0))} sinif={ton(h.skor)} alt={h.etiket ?? "Yeterli haber yok"} /><Kpi ad="Güvenilir haber" deger={String(h.haberler.length)} />
        <Kpi ad="Elenen içerik" deger={String(h.elenen)} alt="Beyaz liste dışı veya tıklama tuzağı" /><Kpi ad="Habersiz sert hareket" deger={h.kapsam_basi ? String(h.habersiz_hareketler?.length ?? 0) : "—"} alt={h.kapsam_basi ? `${tarih(h.kapsam_basi)} sonrası` : "Resmi kaynak taranamadı"} />
      </div>
      {!!h.habersiz_hareketler?.length && <Kart baslik="Haberle Açıklanamayan Fiyat Hareketleri" className="!border-notr/50"><ul>{h.habersiz_hareketler.map((x) => <li key={x.tarih}><b className="text-notr">! </b>{tarih(x.tarih)}: <Degisim x={x.getiri} />, hacim normalin <b className="s">{sayi(x.rvol, 1)}</b> katı. Çevresinde güvenilir haber bulunamadı.</li>)}</ul></Kart>}
      <HaberListesi yol={`haberler?sembol=${encodeURIComponent(a.sembol)}&cevir=true`} />
    </div>
  );
}
