"use client";
import { useEffect, useState } from "react";
import { Arama } from "@/components/arama";
import { Baslik, Bos, Hata, Iskelet, Kart, Secim } from "@/components/ortak";
import { api, raporUret, useApi } from "@/lib/api";
import { KOK } from "@/lib/kok";
import { sayi, tarihSaat } from "@/lib/bicim";
import type { BtSecenek, Rapor, ZamanlamaAyar, ZamanlamaDurum } from "@/lib/tipler";

const TUR: Record<string, [string, string]> = { kapsamli: ["Kapsamlı", "7 sayfalık tam araştırma raporu"], ozet: ["Özet Kart", "Tek sayfada sonuç ve işlem planı"], karsilastirma: ["Karşılaştırma", "2 ile 5 hisse yan yana"], portfoy: ["Portföy", "Midas portföyünüzün durumu"] };

export default function Raporlar() {
  const { veri, hata, yenile } = useApi<Rapor[]>("raporlar");
  const { veri: s } = useApi<BtSecenek>("backtest/secenekler");
  const [tur, setTur] = useState("kapsamli"), [sec, setSec] = useState<string[]>([]), [strateji, setStrateji] = useState("ema");
  const [is, setIs] = useState(false), [m, setM] = useState<{ hata: boolean; metin: string } | null>(null), [emin, setEmin] = useState<number>();
  const coklu = tur === "karsilastirma", gereken = tur === "portfoy" ? 0 : coklu ? 2 : 1;
  const uret = async () => {
    setIs(true); setM(null);
    try { const r = await raporUret({ tur, semboller: coklu ? sec : sec.slice(0, 1), strateji }); setM({ hata: false, metin: `${r.dosya} hazır, indiriliyor.` }); yenile(); } catch (e) { setM({ hata: true, metin: (e as Error).message }); }
    setIs(false);
  };
  const sil = async (id: number) => { try { await api(`raporlar/${id}`, { yontem: "DELETE" }); yenile(); } catch (e) { setM({ hata: true, metin: (e as Error).message }); } };
  return (
    <div className="grid gap-4">
      <Baslik alt="A4 baskıya uygun raporlar üretin; hazırlananların tümü burada saklanır.">Rapor Merkezi</Baslik>
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <Kart baslik="Yeni Rapor"><div className="grid gap-3">
          <Secim ad="Rapor türü" deger={tur} sec={(t) => { setTur(t); if (t !== "karsilastirma") setSec(sec.slice(0, 1)); }} secenekler={Object.entries(TUR).map(([k, [ad]]) => [k, ad] as const)} />
          <p className="text-[13px] text-ikincil">{TUR[tur][1]}.</p>
          {gereken > 0 && <div><Arama yer={coklu ? "Karşılaştırmaya hisse ekleyin" : "Hisse seçin"} secildi={(k) => setSec((l) => (coklu ? [...new Set([...l, k])].slice(0, 5) : [k]))} />
            <div className="mt-2 flex flex-wrap gap-1.5">{sec.map((k) => <button key={k} className="dugme s !py-1" aria-label={`${k} seçimini kaldır`} onClick={() => setSec(sec.filter((x) => x !== k))}>{k} ×</button>)}</div></div>}
          {tur === "kapsamli" && <label><span className="etiket">5. sayfadaki backtest stratejisi</span><select className="girdi" value={strateji} onChange={(e) => setStrateji(e.target.value)}>{s?.stratejiler.map((x) => <option key={x.kod} value={x.kod}>{x.ad}</option>)}</select></label>}
          <button className="dugme dugme-ana justify-self-start" disabled={is || sec.length < gereken} onClick={uret}>{is ? "Hazırlanıyor…" : "PDF Üret"}</button>
          {m && <p role="status" className={m.hata ? "text-neg" : "text-poz"}>{m.hata ? "! " : "✓ "}{m.metin}</p>}</div></Kart>
        <Zamanlama uretildi={yenile} />
      </div>
      <Kart baslik="Arşiv">{hata ? <Hata metin={hata} tekrar={yenile} /> : !veri ? <Iskelet h={120} /> : !veri.length ? <Bos>Henüz rapor üretmediniz.</Bos> :
        <div className="tablo-kap"><table className="tablo" data-testid="arsiv"><thead><tr><th>Dosya</th><th>Tür</th><th className="r">Sayfa</th><th className="r">Boyut</th><th>Oluşturuldu</th><th /></tr></thead><tbody>{veri.map((r) => (
          <tr key={r.id}><td><a className="bag" href={`${KOK}/api/raporlar/${r.id}/dosya?indir=false`} target="_blank" rel="noopener">{r.dosya}</a>{r.demo && <span className="rozet ml-2 text-notr">DEMO</span>}</td><td>{TUR[r.tur]?.[0] ?? r.tur}</td><td className="r">{r.sayfa}</td><td className="r">{sayi(r.boyut / 1024, 0)} KB</td><td className="s">{tarihSaat(r.olusturuldu)}</td>
            <td className="r"><a className="dugme !px-2.5 !py-1" href={`${KOK}/api/raporlar/${r.id}/dosya`} download>İndir</a> <button className={`dugme !px-2.5 !py-1 ${emin === r.id ? "!border-neg text-neg" : ""}`} aria-label={`${r.dosya} raporunu ${emin === r.id ? "silmeyi onayla" : "sil"}`} onBlur={() => setEmin(undefined)} onClick={() => (emin === r.id ? sil(r.id) : setEmin(r.id))}>{emin === r.id ? "Emin misiniz?" : "Sil"}</button></td></tr>))}</tbody></table></div>}</Kart>

    </div>
  );
}

function Zamanlama({ uretildi }: { uretildi: () => void }) {
  const { veri, hata, yenile } = useApi<ZamanlamaDurum>("zamanlama");
  const [z, setZ] = useState<ZamanlamaAyar>(), [m, setM] = useState<string>(), [is, setIs] = useState(false);
  useEffect(() => { if (veri) setZ({ acik: veri.acik, gun: veri.gun, saat: veri.saat, tur: veri.tur, portfoy: veri.portfoy }); }, [veri]);
  const yap = async (f: () => Promise<string>) => { setIs(true); setM(undefined); try { setM(await f()); } catch (e) { setM(`! ${(e as Error).message}`); } setIs(false); };
  if (hata) return <Hata metin={hata} tekrar={yenile} />;
  if (!veri || !z) return <Iskelet h={240} />;
  return (
    <Kart baslik="Haftalık Otomatik Rapor"><div className="grid gap-3">
      <label className="flex items-center gap-2 font-semibold"><input type="checkbox" checked={z.acik} onChange={(e) => setZ({ ...z, acik: e.target.checked })} className="accent-[var(--accent-brand)]" />İzleme listem için her hafta PDF hazırla</label>
      <div className="grid grid-cols-3 gap-2"><label><span className="etiket">Gün</span><select className="girdi" value={z.gun} onChange={(e) => setZ({ ...z, gun: e.target.value })}>{Object.entries(veri.gunler).map(([k, ad]) => <option key={k} value={k}>{ad}</option>)}</select></label>
        <label><span className="etiket">Saat (TRT)</span><select className="girdi s" value={z.saat} onChange={(e) => setZ({ ...z, saat: +e.target.value })}>{Array.from({ length: 24 }, (_, i) => <option key={i} value={i}>{String(i).padStart(2, "0")}:00</option>)}</select></label>
        <label><span className="etiket">Şablon</span><select className="girdi" value={z.tur} onChange={(e) => setZ({ ...z, tur: e.target.value })}><option value="ozet">Özet Kart</option><option value="kapsamli">Kapsamlı</option></select></label></div>
      <label className="flex items-center gap-2 text-[13px]"><input type="checkbox" checked={z.portfoy} onChange={(e) => setZ({ ...z, portfoy: e.target.checked })} className="accent-[var(--accent-brand)]" />Portföy raporunu da ekle</label>
      <div className="flex flex-wrap gap-2"><button className="dugme dugme-ana" disabled={is} onClick={() => yap(async () => { await api("zamanlama", { yontem: "PUT", govde: z }); yenile(); return "✓ Zamanlama kaydedildi."; })}>Kaydet</button>
        <button className="dugme" disabled={is} onClick={() => yap(async () => { const r = await api<{ uretilen: string[] }>("zamanlama/calistir", { yontem: "POST" }); yenile(); uretildi(); return `✓ ${r.uretilen.length} rapor hazırlandı.`; })}>{is ? "Çalışıyor…" : "Şimdi Üret"}</button></div>
      {m && <p role="status">{m}</p>}
      <p className="text-xs text-ikincil">{veri.sonraki ? `Sonraki üretim: ${tarihSaat(veri.sonraki)}. ` : "Otomatik üretim kapalı. "}{veri.son && `Son üretim: ${tarihSaat(veri.son.zaman)}, ${veri.son.uretilen} rapor. `}Uygulama o saatte açık olmalıdır. Gönderim kanalı: {veri.kanallar.join(", ") || "yalnızca uygulama içi arşiv"}.</p></div></Kart>
  );
}
