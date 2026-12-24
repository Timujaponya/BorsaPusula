"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Baslik, Bos, Degisim, Hata, Iskelet, Kart, Rozet, Secim, SiraliTablo, type Kolon } from "@/components/ortak";
import { api, useApi } from "@/lib/api";
import { carpan, para, sayi, sayiOku, tarihSaat } from "@/lib/bicim";
import type { Tarama, TaramaSatir } from "@/lib/tipler";

interface K { alan: string; op: "<" | ">"; deger: string }
const HAZIR: Record<string, { ad: string; karar?: string; kurallar: K[] }> = {
  al: { ad: "Pozitif + AL", karar: "AL", kurallar: [] },
  deger: { ad: "Ucuz ve kârlı", kurallar: [{ alan: "fk", op: "<", deger: "12" }, { alan: "roe", op: ">", deger: "15" }] },
  trend: { ad: "Güçlü yükseliş trendi", kurallar: [{ alan: "ema200_fark", op: ">", deger: "0" }, { alan: "adx", op: ">", deger: "25" }] },
  dip: { ad: "Aşırı satılmış", kurallar: [{ alan: "rsi", op: "<", deger: "35" }] },
  temettu: { ad: "Temettü verenler", kurallar: [{ alan: "temettu_verimi", op: ">", deger: "3" }] },
  hepsi: { ad: "Tümü", kurallar: [] },
};
const KOLON: Kolon<TaramaSatir>[] = [
  { k: "kisa", ad: "Hisse", deger: (s) => s.kisa, yaz: (s) => <><Link className="bag s" href={`/hisse/${s.kisa}`}>{s.kisa}</Link><div className="text-xs text-ikincil">{s.ad}</div></> },
  { k: "sektor", ad: "Sektör", deger: (s) => s.sektor, yaz: (s) => s.sektor }, { k: "fiyat", ad: "Fiyat", hiza: "r", deger: (s) => s.fiyat, yaz: (s) => para(s.fiyat, s.para_birimi) },
  { k: "degisim", ad: "Gün", hiza: "r", deger: (s) => s.degisim, yaz: (s) => <Degisim x={s.degisim} /> }, { k: "karar", ad: "Karar", hiza: "c", deger: (s) => s.karar, yaz: (s) => <Rozet k={s.karar} genis /> },
  { k: "puan", ad: "Puan", hiza: "r", deger: (s) => s.puan, yaz: (s) => sayi(s.puan, 0) }, { k: "teknik", ad: "Teknik", hiza: "r", deger: (s) => s.teknik, yaz: (s) => sayi(s.teknik, 0) },
  { k: "temel", ad: "Temel", hiza: "r", deger: (s) => s.temel, yaz: (s) => sayi(s.temel, 0) }, { k: "rsi", ad: "RSI", hiza: "r", deger: (s) => s.rsi, yaz: (s) => sayi(s.rsi, 1) },
  { k: "fk", ad: "F/K", hiza: "r", deger: (s) => s.fk, yaz: (s) => carpan(s.fk) }, { k: "getiri_1y", ad: "1 yıl", hiza: "r", deger: (s) => s.getiri_1y, yaz: (s) => <Degisim x={s.getiri_1y == null ? null : s.getiri_1y / 100} o={1} ok={false} /> },
];

export default function Tarayici() {
  const { veri, hata, yenile } = useApi<Tarama>("tarayici");
  const [son, setSon] = useState<Tarama>();
  const [hazir, setHazir] = useState("al");
  const [kurallar, setKurallar] = useState<K[]>([]);
  const [piyasa, setPiyasa] = useState("");
  const [karar, setKarar] = useState("AL");
  const [liste, setListe] = useState<TaramaSatir[]>();
  const [sorun, setSorun] = useState<string>();
  useEffect(() => { if (veri) setSon(veri); }, [veri]);
  const calisiyor = !!son?.durum.calisiyor;
  useEffect(() => {
    if (!calisiyor) return;
    const t = setInterval(yenile, 2000);
    return () => clearInterval(t);
  }, [calisiyor, yenile]);
  const satirSayisi = son?.satirlar.length, enYeni = son?.satirlar.reduce((m, s) => (s.tarandi > m ? s.tarandi : m), "");
  useEffect(() => {
    if (satirSayisi === undefined) return;
    const tam = kurallar.map((k) => ({ ...k, deger: k.deger.trim() ? sayiOku(k.deger) : NaN }));
    if (tam.some((k) => !Number.isFinite(k.deger))) { setSorun("Her ölçüte geçerli bir sayı girin."); return; }
    const c = new AbortController();
    api<TaramaSatir[]>("tarayici/filtrele", { govde: { kurallar: tam, piyasa: piyasa || null, karar: karar || null }, signal: c.signal })
      .then((l) => { setListe(l); setSorun(undefined); }, (e: Error) => { if (e.name !== "AbortError") setSorun(e.message); });
    return () => c.abort();
  }, [kurallar, piyasa, karar, satirSayisi, enYeni]);
  const sec = (k: string) => { setHazir(k); setKurallar(HAZIR[k].kurallar); setKarar(HAZIR[k].karar ?? ""); };
  const degis = (i: number, y: Partial<K>) => { setHazir(""); setKurallar(kurallar.map((k, n) => (n === i ? { ...k, ...y } : k))); };
  const baslat = async () => { try { await api(`tarayici/baslat${piyasa ? `?piyasa=${piyasa}` : ""}`, { yontem: "POST" }); yenile(); } catch (e) { setSorun((e as Error).message); } };
  if (hata && !son) return <Hata metin={hata} tekrar={yenile} />;
  return (
    <div className="grid gap-4">
      <Baslik alt="Hazır bir listeyle başlayın veya teknik ve temel ölçütleri birleştirin." sag={<button className="dugme dugme-ana" disabled={calisiyor || !son} onClick={baslat}>{calisiyor ? `Taranıyor: ${son!.durum.biten} / ${son!.durum.toplam}` : "Hisseleri Tara"}</button>}>Hisse Tarayıcı</Baslik>
      {calisiyor && <div className="h-1.5 overflow-hidden rounded-full bg-cizgi" role="progressbar" aria-label="Tarama ilerlemesi" aria-valuenow={son!.durum.biten} aria-valuemax={son!.durum.toplam}><div className="h-full bg-eylem" style={{ width: `${(son!.durum.biten / (son!.durum.toplam || 1)) * 100}%` }} /></div>}
      <Kart>
        <div className="flex flex-wrap items-center gap-3">
          <Secim ad="Hazır tarama" deger={hazir} sec={sec} secenekler={Object.entries(HAZIR).map(([k, h]) => [k, h.ad] as const)} />
          <Secim ad="Piyasa" deger={piyasa} sec={setPiyasa} secenekler={[["", "BIST + ABD"], ["BIST", "BIST"], ["ABD", "ABD"]]} />
          <Secim ad="Karar" deger={karar} sec={(k) => { setKarar(k); setHazir(""); }} secenekler={[["", "Tüm kararlar"], ["AL", "AL"], ["BEKLE", "BEKLE"], ["SAT", "SAT"]]} />
        </div>
        <details className="mt-3 border-t border-cizgi pt-3" open={kurallar.length > 0 || undefined}><summary className="text-[13px] font-semibold">Gelişmiş ölçütler ({kurallar.length})</summary>
          <div className="mt-2 grid gap-2">{kurallar.map((k, i) => (
            <div key={i} className="flex flex-wrap items-center gap-2">
              <select aria-label="Ölçüt" className="girdi !w-56" value={k.alan} onChange={(e) => degis(i, { alan: e.target.value })}>{Object.entries(son?.alanlar ?? {}).map(([a, ad]) => <option key={a} value={a}>{ad}</option>)}</select>
              <select aria-label="Karşılaştırma" className="girdi !w-36" value={k.op} onChange={(e) => degis(i, { op: e.target.value as "<" })}><option value=">">büyüktür</option><option value="<">küçüktür</option></select>
              <input aria-label="Değer" inputMode="decimal" className="girdi s !w-24" value={k.deger} onChange={(e) => degis(i, { deger: e.target.value })} />
              <button className="dugme" onClick={() => { setHazir(""); setKurallar(kurallar.filter((_, n) => n !== i)); }}>Kaldır</button></div>))}
            <button className="dugme justify-self-start" disabled={kurallar.length >= 12} onClick={() => { setHazir(""); setKurallar([...kurallar, { alan: "rsi", op: "<", deger: "50" }]); }}>+ Ölçüt Ekle</button></div></details>
      </Kart>
      {sorun && <Hata metin={sorun} />}
      {!son ? <Iskelet h={300} /> : !son.satirlar.length ? <Bos>{calisiyor ? "İlk sonuçlar hazırlanıyor…" : "Henüz tarama yapılmadı. “Hisseleri Tara” düğmesi listedeki hisseleri analiz eder; ilk tarama birkaç dakika sürebilir."}</Bos> :
        <Kart baslik={`${liste?.length ?? 0} hisse bulundu`} sag={<span className="text-xs text-ikincil">{son.satirlar.length} hisse tarandı{son.durum.hatali ? `, ${son.durum.hatali} hissede veri alınamadı` : ""} · Son tarama {tarihSaat(enYeni)}</span>}>
          {liste?.length ? <SiraliTablo satirlar={liste} kolonlar={KOLON} anahtar={(s) => s.sembol} ilk="puan" yukseklik={640} /> : <Bos>Bu ölçütlerin tümüne uyan hisse yok.</Bos>}</Kart>}

    </div>
  );
}
