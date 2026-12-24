/** Türkçe finansal biçimlendirme. Eksik veri her zaman "—" görünür. */
export const YOK = "—";
export type Sayi = number | null | undefined;
export type PB = "TRY" | "USD";

const gecerli = (x: Sayi): x is number => typeof x === "number" && Number.isFinite(x);

export function sayi(x: Sayi, o = 2): string {
  if (!gecerli(x)) return YOK;
  const m = x.toLocaleString("tr-TR", { minimumFractionDigits: o, maximumFractionDigits: o });
  return /[1-9]/.test(m) ? m.replace("−", "-") : m.replace(/^[-−]/, "");
}
const birimle = (g: string, pb: string) => (pb === "USD" ? (g.startsWith("-") ? "-$" + g.slice(1) : "$" + g) : `${g} ₺`);
export const para = (x: Sayi, pb: string, o = 2) => (gecerli(x) ? birimle(sayi(x, o), pb) : YOK);

export function buyukPara(x: Sayi, pb: string): string {
  if (!gecerli(x)) return YOK;
  for (const [esik, ek, o] of [[1e12, "Tr", 2], [1e9, "Mr", 1], [1e6, "Mn", 1]] as const)
    if (Math.abs(x) >= esik) return birimle(`${sayi(x / esik, o)} ${ek}`, pb);
  return para(x, pb, 0);
}
/** 0.124 -> +%12,40 */
export function yuzde(x: Sayi, isaret = true, o = 2): string {
  if (!gecerli(x)) return YOK;
  const g = sayi(Math.abs(x) * 100, o);
  if (!/[1-9]/.test(g)) return `%${g}`;
  return (x < 0 ? "-%" : isaret ? "+%" : "%") + g;
}
export const carpan = (x: Sayi) => (gecerli(x) ? `${sayi(x, 1)}x` : YOK);
export const isaretli = (x: Sayi, yaz: (v: number) => string) => (gecerli(x) ? (x > 0 ? "+" : "") + yaz(x) : YOK);

const T: Intl.DateTimeFormatOptions = { timeZone: "Europe/Istanbul", day: "2-digit", month: "2-digit", year: "numeric" };
export function tarih(x?: string | null): string {
  if (!x) return YOK;
  if (/^\d{4}-\d\d-\d\d$/.test(x)) return x.split("-").reverse().join(".");
  const d = new Date(x);
  return Number.isNaN(+d) ? YOK : d.toLocaleDateString("tr-TR", T);
}
export function tarihSaat(x?: string | null): string {
  const d = x ? new Date(x) : null;
  if (!d || Number.isNaN(+d)) return YOK;
  return `${d.toLocaleDateString("tr-TR", T)} ${d.toLocaleTimeString("tr-TR", { timeZone: "Europe/Istanbul", hour: "2-digit", minute: "2-digit" })} TRT`;
}
export const ton = (x: Sayi) => (!gecerli(x) ? "text-ikincil" : x > 0 ? "text-poz" : x < 0 ? "text-neg" : "text-ikincil");
export const kararTon = (k?: string | null) =>
  !k || k === YOK || k === "VERİ YOK" ? "text-ikincil" : /AL|POZİTİF/.test(k) ? "text-poz" : /SAT|NEGATİF/.test(k) ? "text-neg" : "text-notr";
/** Kullanıcının yazdığı "1.234,5" veya "1234.5" değerini sayıya çevirir. */
export function sayiOku(m: string): number {
  const t = m.trim().replace(/\s/g, "");
  return Number(t.includes(",") ? t.replace(/\./g, "").replace(",", ".") : t);
}
