"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { api, useApi } from "@/lib/api";
import { para, sayi, sayiOku, tarih, ton, yuzde } from "@/lib/bicim";
import type { BtSecenek, BtSonuc } from "@/lib/tipler";
import { Arama } from "./arama";
import { CizgiGrafik } from "./grafikler";
import { Baslik, Degisim, Hata, Iskelet, Kart, Kpi, Terim } from "./ortak";

interface K { sol: string; op: string; sag: string }
const bicimle = (k: K) => ({ ...k, sag: /^[-\d]/.test(k.sag.trim()) ? sayiOku(k.sag) : k.sag });

function Kurallar({ ad, liste, set, baglac, setBaglac, s }: { ad: string; liste: K[]; set: (k: K[]) => void; baglac: string; setBaglac: (b: string) => void; s: BtSecenek }) {
  const degis = (i: number, y: Partial<K>) => set(liste.map((k, n) => (n === i ? { ...k, ...y } : k)));
  return (
    <fieldset className="grid gap-2 rounded-lg border border-cizgi p-3"><legend className="px-1 text-[13px] font-semibold">{ad}</legend>
      {liste.map((k, i) => {
        const sayisal = !s.islenenler.some((x) => x.kod === k.sag);
        return (
          <div key={i} className="grid gap-1.5 border-b border-cizgi pb-2">
            <select aria-label={`${ad} göstergesi`} className="girdi" value={k.sol} onChange={(e) => degis(i, { sol: e.target.value })}>{s.islenenler.map((x) => <option key={x.kod} value={x.kod}>{x.ad}</option>)}</select>
            <div className="grid grid-cols-2 gap-1.5"><select aria-label="Koşul" className="girdi" value={k.op} onChange={(e) => degis(i, { op: e.target.value })}>{s.operatorler.map((x) => <option key={x.kod} value={x.kod}>{x.ad}</option>)}</select>
              <select aria-label="Karşılaştırılan" className="girdi" value={sayisal ? "sayi" : k.sag} onChange={(e) => degis(i, { sag: e.target.value === "sayi" ? "50" : e.target.value })}><option value="sayi">Sabit sayı</option>{s.islenenler.map((x) => <option key={x.kod} value={x.kod}>{x.ad}</option>)}</select></div>
            <div className="flex gap-1.5">{sayisal && <input aria-label="Sabit sayı" inputMode="decimal" className="girdi s" value={k.sag} onChange={(e) => degis(i, { sag: e.target.value })} />}{liste.length > 1 && <button type="button" className="dugme" onClick={() => set(liste.filter((_, n) => n !== i))}>Kaldır</button>}</div>
          </div>);
      })}
      <div className="flex gap-2"><button type="button" className="dugme" disabled={liste.length >= 6} onClick={() => set([...liste, { sol: "rsi", op: ">", sag: "50" }])}>+ Kural</button>
        <select aria-label={`${ad} bağlacı`} className="girdi" value={baglac} onChange={(e) => setBaglac(e.target.value)}><option value="VE">Hepsi sağlanınca</option><option value="VEYA">Biri sağlanınca</option></select></div>
    </fieldset>);
}

export function Laboratuvar({ ilk }: { ilk: string }) {
  const { veri: s, hata: sHata, yenile } = useApi<BtSecenek>("backtest/secenekler");
  const [f, setF] = useState({ sembol: ilk, strateji: "ema", dilim: "1D", baslangic: "", bitis: "", sermaye: "", sabit: "", oran: "", kayma: "" });
  const [giris, setGiris] = useState<K[]>([{ sol: "rsi", op: "yukari_keser", sag: "30" }]);
  const [cikis, setCikis] = useState<K[]>([{ sol: "rsi", op: ">", sag: "70" }]);
  const [bg, setBg] = useState("VE"), [bc, setBc] = useState("VEYA");
  const [r, setR] = useState<BtSonuc>(), [hata, setHata] = useState<string>(), [is, setIs] = useState(false);
  const yaz = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const calistir = async (form = f) => {
    const sy = (m: string, b = 1) => { if (!m.trim()) return null; const v = sayiOku(m); if (!Number.isFinite(v) || v < 0) throw new Error("Maliyet ve sermaye alanlarına geçerli sayılar girin."); return v / b; };
    setIs(true); setHata(undefined);
    try {
      const g = giris.map(bicimle), c = cikis.map(bicimle);
      if (form.strateji === "ozel" && [...g, ...c].some((k) => typeof k.sag === "number" ? !Number.isFinite(k.sag) : !k.sag.trim())) throw new Error("Kurallardaki sabit sayıları kontrol edin.");
      setR(await api<BtSonuc>("backtest", { govde: { sembol: form.sembol, strateji: form.strateji, dilim: form.dilim, baslangic: form.baslangic || null, bitis: form.bitis || null, sermaye: sy(form.sermaye), sabit_komisyon: sy(form.sabit),
        komisyon_orani: sy(form.oran, 100), kayma: sy(form.kayma, 100), giris: form.strateji === "ozel" ? g : [], cikis: form.strateji === "ozel" ? c : [], baglac_giris: bg, baglac_cikis: bc } }));
    } catch (e) { setHata((e as Error).message); setR(undefined); }
    setIs(false);
  };
  const ilkCalisma = useRef(false);
  useEffect(() => { if (!ilkCalisma.current) { ilkCalisma.current = true; void calistir(); } });
  const seriler = useMemo(() => (r ? [{ ad: r.ad, veri: r.egri, renk: "#3B82F6" }, { ad: "Al-Tut", veri: r.al_tut, renk: "#F59E0B", kesik: true }] : []), [r]);
  const x = useMemo(() => r?.tarihler.map((t) => tarih(t.slice(0, 10))) ?? [], [r]);
  const o = r?.ozet, pb = r?.para_birimi ?? "TRY";
  if (sHata) return <Hata metin={sHata} tekrar={yenile} />;
  const alan = (k: keyof typeof f, ad: string, yer: string) => <label><span className="etiket">{ad}</span><input className="girdi s" inputMode="decimal" placeholder={yer} value={f[k]} onChange={yaz(k)} /></label>;
  return (
    <div className="grid gap-4">
      <Baslik alt="Sinyal mum kapanışında oluşur, işlem bir sonraki açılışta yapılır. Midas maliyeti düşülür ve sonuç her zaman Al-Tut ile kıyaslanır.">Backtest Laboratuvarı</Baslik>
      <div className="grid items-start gap-4 lg:grid-cols-[320px_1fr]">
        <form className="kart grid gap-3" onSubmit={(e) => { e.preventDefault(); void calistir(); }}>
          <div><span className="etiket">Hisse</span><Arama ilk={f.sembol} temizle={false} secildi={(k) => setF((e) => ({ ...e, sembol: k }))} /><p className="mt-1 text-xs text-ikincil">Seçili: <b className="s">{f.sembol}</b></p></div>
          <label><span className="etiket">Strateji</span><select className="girdi" value={f.strateji} onChange={yaz("strateji")}>{s?.stratejiler.map((x) => <option key={x.kod} value={x.kod}>{x.ad}</option>)}<option value="ozel">Özel strateji (kendi kurallarım)</option></select></label>
          {f.strateji === "ozel" && s && <><Kurallar ad="Giriş kuralları" liste={giris} set={setGiris} baglac={bg} setBaglac={setBg} s={s} /><Kurallar ad="Çıkış kuralları" liste={cikis} set={setCikis} baglac={bc} setBaglac={setBc} s={s} /></>}
          <label><span className="etiket">Zaman dilimi</span><select className="girdi" value={f.dilim} onChange={yaz("dilim")}><option value="1D">Günlük</option><option value="1W">Haftalık</option><option value="4h">4 saatlik</option><option value="1h">1 saatlik</option></select></label>
          <div className="grid grid-cols-2 gap-2"><label><span className="etiket">Başlangıç</span><input type="date" className="girdi" value={f.baslangic} onChange={yaz("baslangic")} /></label><label><span className="etiket">Bitiş</span><input type="date" className="girdi" value={f.bitis} onChange={yaz("bitis")} /></label></div>
          <details><summary className="text-[13px] font-semibold">Sermaye ve maliyet</summary><div className="mt-2 grid grid-cols-2 gap-2">{alan("sermaye", "Sermaye", "Varsayılan")}{alan("sabit", "Sabit komisyon", "ABD 1,50")}{alan("oran", "Komisyon (%)", "Varsayılan")}{alan("kayma", "Kayma (%)", "Varsayılan")}</div></details>
          <button className="dugme dugme-ana" disabled={is}>{is ? "Hesaplanıyor…" : "Backtest'i Çalıştır"}</button>
        </form>
        <div className="grid min-w-0 gap-4" aria-live="polite">
          {hata && <Hata metin={hata} />}
          {!r && !hata && <Iskelet h={360} />}
          {r && o && <>
            <div className="grid grid-cols-2 gap-3 xl:grid-cols-4" data-testid="bt-sonuc">
              <Kpi ad="Net getiri" deger={yuzde(o.getiri)} sinif={ton(o.getiri)} alt={`Yıllık ${yuzde(o.yillik_getiri)}`} /><Kpi ad="Al-Tut getirisi" terim="Al-Tut" deger={yuzde(o.al_tut_getiri)} sinif={ton(o.al_tut_getiri)} alt={`Yıllık ${yuzde(o.al_tut_yillik)}`} />
              <Kpi ad="Al-Tut'a göre fark" deger={yuzde(o.al_tut_farki)} sinif={ton(o.al_tut_farki)} alt={o.al_tut_farki >= 0 ? "Yüzde puan, strateji önde" : "Yüzde puan, Al-Tut önde"} /><Kpi ad="En büyük düşüş" terim="Max Drawdown" deger={yuzde(o.max_dusus, true, 1)} alt={`Al-Tut ${yuzde(o.al_tut_max_dusus, true, 1)}`} />
              <Kpi ad="Kazanma oranı" terim="Kazanma Oranı" deger={yuzde(o.kazanma_orani, false, 0)} alt={`${o.islem_sayisi} kapanan işlem`} /><Kpi ad="Kâr faktörü" terim="Kâr Faktörü" deger={sayi(o.kar_faktoru)} />
              <Kpi ad="Toplam maliyet" deger={para(o.toplam_maliyet, pb)} alt="Komisyon ve kayma" /><Kpi ad="Piyasada kalma" deger={yuzde(o.piyasada_kalma, false, 0)} />
            </div>
            <Kart baslik={`${r.kisa} · ${r.ad}`} sag={<span className="s text-xs text-ikincil">{tarih(o.baslangic)} – {tarih(o.bitis)}</span>}><CizgiGrafik seriler={seriler} x={x} yaz={(v) => para(v, pb, 0)} yuk={320} />
              <p className="mt-3 text-xs text-ikincil">{r.aciklama} Başlangıç sermayesi {para(o.sermaye, pb)}. İşlem başına {para(o.maliyet_modeli.sabit, pb)} sabit, {yuzde(o.maliyet_modeli.oran, false)} oransal komisyon ve {yuzde(o.maliyet_modeli.kayma, false)} kayma uygulandı. Geçmiş performans geleceği garanti etmez.</p></Kart>
            <Kart baslik="İşlem Listesi"><div className="tablo-kap max-h-96 overflow-y-auto"><table className="tablo"><thead><tr><th>Giriş</th><th className="r">Fiyat</th><th>Çıkış</th><th className="r">Fiyat</th><th className="r">Adet</th><th className="r">Kâr/zarar</th><th className="r">Getiri</th></tr></thead><tbody>
              {r.acik && <tr><td className="s">{tarih(r.acik.giris_tarihi)}</td><td className="r">{para(r.acik.giris_fiyati, pb)}</td><td>Açık pozisyon</td><td className="r">—</td><td className="r">—</td><td className="r">—</td><td className="r"><Degisim x={r.acik.getiri} /></td></tr>}
              {[...r.islemler].reverse().map((i) => <tr key={i.giris_tarihi}><td className="s">{tarih(i.giris_tarihi)}</td><td className="r">{para(i.giris_fiyati, pb)}</td><td className="s">{tarih(i.cikis_tarihi)}</td><td className="r">{para(i.cikis_fiyati, pb)}</td><td className="r">{sayi(i.adet, pb === "TRY" ? 0 : 4)}</td><td className={`r ${ton(i.kar)}`}>{i.kar > 0 ? "+" : ""}{para(i.kar, pb)}</td><td className="r"><Degisim x={i.getiri} /></td></tr>)}
              {!r.islemler.length && !r.acik && <tr><td colSpan={7}>Bu dönemde strateji hiç işlem açmadı.</td></tr>}</tbody></table></div>{o.islem_sayisi < 20 && <p className="mt-2 text-xs text-ikincil"><b className="text-notr">! </b>İşlem sayısı az; <Terim ad="Kazanma Oranı">kazanma oranı</Terim> tesadüfi olabilir.</p>}</Kart></>}
        </div>
      </div>

    </div>
  );
}
