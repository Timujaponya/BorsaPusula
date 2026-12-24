"use client";
import Link from "next/link";
import { useRef, useState } from "react";
import { Arama } from "@/components/arama";
import { Dagilim } from "@/components/grafikler";
import { Baslik, Bos, Degisim, Hata, Iskelet, Kart, Kpi, SiraliTablo, type Kolon } from "@/components/ortak";
import { api, raporUret, useApi } from "@/lib/api";
import { KOK } from "@/lib/kok";
import { isaretli, para, sayi, sayiOku, tarih, ton, yuzde } from "@/lib/bicim";
import type { Aktarim, Portfoy, PortfoyIslem, PozSatir } from "@/lib/tipler";

const adetYaz = (x: number) => x.toLocaleString("tr-TR", { maximumFractionDigits: 6 });
const KOLON: Kolon<PozSatir>[] = [
  { k: "kisa", ad: "Hisse", deger: (x) => x.kisa, yaz: (x) => <><Link className="bag s" href={`/hisse/${x.kisa}`}>{x.kisa}</Link><div className="text-xs text-ikincil">{x.sektor}</div></> },
  { k: "adet", ad: "Adet", hiza: "r", deger: (x) => x.adet, yaz: (x) => adetYaz(x.adet) }, { k: "mal", ad: "Ort. maliyet", hiza: "r", deger: (x) => x.ort_maliyet, yaz: (x) => para(x.ort_maliyet, x.para_birimi) },
  { k: "fiyat", ad: "Fiyat", hiza: "r", deger: (x) => x.fiyat, yaz: (x) => <>{para(x.fiyat, x.para_birimi)}<div className="text-xs"><Degisim x={x.gunluk} /></div></> },
  { k: "try", ad: "Değer (TL)", hiza: "r", deger: (x) => x.deger_try, yaz: (x) => para(x.deger_try, "TRY") }, { k: "usd", ad: "Değer (USD)", hiza: "r", deger: (x) => x.deger_usd, yaz: (x) => para(x.deger_usd, "USD") },
  { k: "kz", ad: "Kâr/zarar", hiza: "r", deger: (x) => x.kar_zarar_oran, yaz: (x) => <><span className={ton(x.kar_zarar)}>{isaretli(x.kar_zarar, (v) => para(v, x.para_birimi))}</span><div className="text-xs"><Degisim x={x.kar_zarar_oran} /></div></> },
  { k: "kur", ad: "Kur katkısı (TL)", hiza: "r", deger: (x) => x.kur_katkisi_try, yaz: (x) => (x.para_birimi === "TRY" ? "—" : <span className={ton(x.kur_katkisi_try)}>{isaretli(x.kur_katkisi_try, (v) => para(v, "TRY"))}</span>) },
  { k: "ag", ad: "Ağırlık", hiza: "r", deger: (x) => x.agirlik, yaz: (x) => <span className={(x.agirlik ?? 0) > 0.25 ? "font-bold text-notr" : ""}>{(x.agirlik ?? 0) > 0.25 ? "! " : ""}{yuzde(x.agirlik, false, 1)}</span> },
];

export default function PortfoySayfasi() {
  const { veri: p, hata, yenile } = useApi<Portfoy>("portfoy");
  const islem = useApi<PortfoyIslem[]>("portfoy/islemler");
  const [ileti, setIleti] = useState<{ hata: boolean; metin: string } | null>(null);
  const [is, setIs] = useState(false);
  const tazele = () => { yenile(); islem.yenile(); };
  const dene = async (f: () => Promise<string>) => { setIs(true); setIleti(null); try { setIleti({ hata: false, metin: await f() }); } catch (e) { setIleti({ hata: true, metin: (e as Error).message }); } setIs(false); };
  return (
    <div className="grid gap-4">
      <Baslik alt="Midas işlemleriniz yalnızca bu bilgisayarda saklanır. TL ve dolar tutarlar kurla çevrilerek toplanır."
        sag={<button className="dugme dugme-ana" disabled={is || !p?.satirlar.length} onClick={() => dene(async () => `${(await raporUret({ tur: "portfoy" })).dosya} hazır, indiriliyor.`)}>{is ? "Hazırlanıyor…" : "Portföy PDF'i"}</button>}>Midas Portföyüm</Baslik>
      {ileti && <p role="status" className={ileti.hata ? "text-neg" : "text-poz"}>{ileti.hata ? "! " : "✓ "}{ileti.metin}</p>}
      {hata ? <Hata metin={hata} tekrar={yenile} /> : !p ? <Iskelet h={200} n={2} /> : <>
        {p.islem_sayisi > 0 && <div className="grid grid-cols-2 gap-3 lg:grid-cols-4" data-testid="portfoy-ozet">
          <Kpi ad="Toplam değer" deger={para(p.toplam_try, "TRY")} alt={<span className="s">{para(p.toplam_usd, "USD")} · kur {sayi(p.kur, 4)}</span>} /><Kpi ad="Açık kâr/zarar (TL)" deger={isaretli(p.kar_zarar_try, (v) => para(v, "TRY"))} sinif={ton(p.kar_zarar_try)} alt={<>Bunun kur katkısı {isaretli(p.kur_katkisi_try, (v) => para(v, "TRY"))}</>} />
          <Kpi ad="Gerçekleşen kâr/zarar" deger={isaretli(p.gerceklesen.TRY, (v) => para(v, "TRY"))} alt={<>ABD işlemleri: {isaretli(p.gerceklesen.USD, (v) => para(v, "USD"))}</>} /><Kpi ad="Beta (BIST 100)" terim="Beta" deger={sayi(p.risk.beta)} alt={`Yıllık volatilite ${yuzde(p.risk.volatilite, false, 1)}`} />
        </div>}
        {p.uyarilar.length > 0 && <Kart className="!border-notr/50"><ul>{p.uyarilar.map((u) => <li key={u}><b className="text-notr">! </b>{u}</li>)}</ul></Kart>}
        {p.satirlar.length ? <><Kart baslik="Pozisyonlar"><SiraliTablo satirlar={p.satirlar} kolonlar={KOLON} anahtar={(x) => x.sembol} ilk="try" /></Kart>
          <div className="grid gap-4 md:grid-cols-2"><Kart baslik="Sektör Dağılımı"><Dagilim parcalar={p.sektorler} /></Kart><Kart baslik="Para Birimi Dağılımı"><Dagilim parcalar={p.para_birimleri.map((x) => ({ ...x, ad: x.ad === "TRY" ? "Türk lirası" : "ABD doları" }))} /></Kart></div></> :
          <Bos>Açık pozisyonunuz yok. Aşağıdan işlem ekleyebilir veya Midas dosyanızı aktarabilirsiniz.</Bos>}</>}
      <div className="grid items-start gap-4 lg:grid-cols-2"><IslemFormu tamam={tazele} /><DosyaAktar tamam={tazele} /></div>
      <Kart baslik="İşlem Geçmişi">{islem.hata ? <Hata metin={islem.hata} tekrar={islem.yenile} /> : !islem.veri ? <Iskelet h={80} /> : !islem.veri.length ? <p className="text-ikincil">Kayıtlı işlem yok.</p> :
        <div className="tablo-kap max-h-96 overflow-y-auto"><table className="tablo"><thead><tr><th>Tarih</th><th>Hisse</th><th>İşlem</th><th className="r">Adet</th><th className="r">Fiyat</th><th className="r">Komisyon</th><th /></tr></thead><tbody>{islem.veri.map((i) => (
          <tr key={i.id}><td className="s">{tarih(i.tarih)}</td><td className="s font-semibold">{i.kisa}</td><td className={i.yon === "AL" ? "text-poz" : "text-neg"}>{i.yon === "AL" ? "+ Alış" : "- Satış"}</td><td className="r">{adetYaz(i.adet)}</td><td className="r">{para(i.fiyat, i.para_birimi)}</td><td className="r">{para(i.komisyon, i.para_birimi)}</td>
            <td className="r"><Sil ad={`${i.kisa} işlemini sil`} sil={() => dene(async () => { await api(`portfoy/islemler/${i.id}`, { yontem: "DELETE" }); tazele(); return "İşlem silindi."; })} /></td></tr>))}</tbody></table></div>}</Kart>

    </div>
  );
}

function Sil({ ad, sil }: { ad: string; sil: () => void }) {
  const [emin, setEmin] = useState(false);
  return <button className={`dugme !px-2.5 !py-1 ${emin ? "!border-neg text-neg" : ""}`} aria-label={emin ? `${ad}: onayla` : ad} onBlur={() => setEmin(false)} onClick={() => (emin ? sil() : setEmin(true))}>{emin ? "Emin misiniz?" : "Sil"}</button>;
}

function IslemFormu({ tamam }: { tamam: () => void }) {
  const [f, setF] = useState({ sembol: "", yon: "AL", tarih: "", adet: "", fiyat: "", komisyon: "" });
  const [n, setN] = useState(0);
  const [m, setM] = useState<{ hata: boolean; metin: string } | null>(null);
  const yaz = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const kaydet = async () => {
    try {
      const [adet, fiyat, komisyon] = [sayiOku(f.adet || "x"), sayiOku(f.fiyat || "x"), sayiOku(f.komisyon || "0")];
      if (!f.sembol) throw new Error("Listeden bir hisse seçin.");
      if (![adet, fiyat, komisyon].every(Number.isFinite)) throw new Error("Adet, fiyat ve komisyon için geçerli sayılar girin.");
      await api("portfoy/islemler", { govde: { ...f, adet, fiyat, komisyon } });
      setM({ hata: false, metin: `${f.sembol} işlemi kaydedildi.` }); setF({ ...f, sembol: "", adet: "", fiyat: "", komisyon: "" }); setN(n + 1); tamam();
    } catch (e) { setM({ hata: true, metin: (e as Error).message }); }
  };
  return (
    <Kart baslik="Elle İşlem Ekle"><form className="grid grid-cols-2 gap-3" onSubmit={(e) => { e.preventDefault(); void kaydet(); }}>
      <div className="col-span-2"><span className="etiket">Hisse {f.sembol && <>· Seçili: <b className="s text-metin">{f.sembol}</b></>}</span><Arama key={n} temizle={false} secildi={(k) => setF((e) => ({ ...e, sembol: k }))} /></div>
      <label><span className="etiket">İşlem</span><select className="girdi" value={f.yon} onChange={yaz("yon")}><option value="AL">Alış</option><option value="SAT">Satış</option></select></label>
      <label><span className="etiket">Tarih</span><input type="date" required className="girdi" value={f.tarih} onChange={yaz("tarih")} /></label>
      <label><span className="etiket">Adet</span><input className="girdi s" inputMode="decimal" placeholder="100" value={f.adet} onChange={yaz("adet")} /></label><label><span className="etiket">Fiyat (hissenin para birimi)</span><input className="girdi s" inputMode="decimal" placeholder="284,50" value={f.fiyat} onChange={yaz("fiyat")} /></label>
      <label><span className="etiket">Komisyon</span><input className="girdi s" inputMode="decimal" placeholder="ABD işlemi için 1,50" value={f.komisyon} onChange={yaz("komisyon")} /></label><button className="dugme dugme-ana self-end">İşlemi Kaydet</button>
      {m && <p role="status" className={`col-span-2 ${m.hata ? "text-neg" : "text-poz"}`}>{m.hata ? "! " : "✓ "}{m.metin}</p>}</form></Kart>
  );
}

function DosyaAktar({ tamam }: { tamam: () => void }) {
  const [dosya, setDosya] = useState<File>(), [on, setOn] = useState<Aktarim>(), [m, setM] = useState<{ hata: boolean; metin: string } | null>(null), [is, setIs] = useState(false);
  const giris = useRef<HTMLInputElement>(null);
  const yolla = async (d: File, kaydet: boolean) => {
    const form = new FormData(); form.append("dosya", d); setIs(true); setM(null);
    try {
      const r = await api<Aktarim>(`portfoy/ice-aktar?kaydet=${kaydet}`, { form });
      if (kaydet) { setM({ hata: false, metin: `${r.eklenen} işlem eklendi${r.yinelenen ? `, ${r.yinelenen} işlem zaten kayıtlıydı` : ""}.` }); setOn(undefined); setDosya(undefined); if (giris.current) giris.current.value = ""; tamam(); }
      else setOn(r);
    } catch (e) { setM({ hata: true, metin: (e as Error).message }); setOn(undefined); }
    setIs(false);
  };
  return (
    <Kart baslik="Midas CSV / Excel Aktar" sag={<a className="bag text-[13px]" href={`${KOK}/api/portfoy/sablon.csv`} download>Örnek şablonu indir</a>}>
      <p className="mb-3 text-[13px] text-ikincil">Dosyada tarih, sembol, al/sat, adet ve fiyat sütunları olmalı. Önce ön izleme gösterilir, onaylamadan hiçbir işlem kaydedilmez.</p>
      <input ref={giris} type="file" accept=".csv,.txt,.xlsx" aria-label="İşlem dosyası" className="girdi" onChange={(e) => { const d = e.target.files?.[0]; setDosya(d); setOn(undefined); if (d) void yolla(d, false); }} />
      {on && dosya && <div className="mt-3" data-testid="onizleme"><p><b>{on.satirlar.length}</b> işlem okundu{on.atlanan ? `, ${on.atlanan} satır (iptal, temettü vb.) atlandı` : ""}{on.hatalar.length ? `, ${on.hatalar.length} satır okunamadı` : ""}.</p>
        <div className="tablo-kap my-2 max-h-56 overflow-y-auto"><table className="tablo"><tbody>{on.satirlar.slice(0, 50).map((s, i) => <tr key={i}><td className="s">{tarih(s.tarih)}</td><td className="s">{s.sembol.replace(".IS", "")}</td><td>{s.yon === "AL" ? "Alış" : "Satış"}</td><td className="r">{adetYaz(s.adet)}</td><td className="r">{para(s.fiyat, s.para_birimi)}</td></tr>)}</tbody></table></div>
        {on.hatalar.length > 0 && <ul className="mb-2 max-h-28 overflow-y-auto text-[13px]">{on.hatalar.map((h) => <li key={h.satir}><b className="text-neg">! </b>Satır {h.satir}: {h.neden}</li>)}</ul>}
        <button className="dugme dugme-ana" disabled={is || !on.satirlar.length} onClick={() => yolla(dosya, true)}>{on.satirlar.length} İşlemi Kaydet</button></div>}
      {m && <p role="status" className={`mt-2 ${m.hata ? "text-neg" : "text-poz"}`}>{m.hata ? "! " : "✓ "}{m.metin}</p>}
    </Kart>
  );
}
