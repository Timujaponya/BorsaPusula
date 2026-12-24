"use client";
import { CandlestickSeries, ColorType, createChart, createSeriesMarkers, HistogramSeries, LineSeries, LineStyle, type IChartApi, type SeriesMarker, type Time, type UTCTimestamp } from "lightweight-charts";
import { useEffect, useRef, useState } from "react";
import { sayi } from "@/lib/bicim";
import type { Analiz, GrafikVeri, Haber } from "@/lib/tipler";

const renk = (ad: string) => getComputedStyle(document.documentElement).getPropertyValue(ad).trim();
export function useTema() {
  const [n, setN] = useState(0);
  useEffect(() => { const f = () => setN((x) => x + 1); window.addEventListener("tema", f); return () => window.removeEventListener("tema", f); }, []);
  return n;
}

export const CIZGILER: Record<string, { ad: string; terim: string; anahtarlar: [string, string, number, boolean?][] }> = {
  ema20: { ad: "EMA 20", terim: "EMA", anahtarlar: [["ema20", "#38BDF8", 2]] }, ema50: { ad: "EMA 50", terim: "EMA", anahtarlar: [["ema50", "#F59E0B", 2]] },
  ema200: { ad: "EMA 200", terim: "EMA", anahtarlar: [["ema200", "#A855F7", 2]] }, ema10: { ad: "EMA 10", terim: "EMA", anahtarlar: [["ema10", "#2DD4BF", 1]] },
  ema100: { ad: "EMA 100", terim: "EMA", anahtarlar: [["ema100", "#FB7185", 1]] },
  sma10: { ad: "SMA 10", terim: "SMA", anahtarlar: [["sma10", "#2DD4BF", 1, true]] }, sma20: { ad: "SMA 20", terim: "SMA", anahtarlar: [["sma20", "#38BDF8", 1, true]] },
  sma50: { ad: "SMA 50", terim: "SMA", anahtarlar: [["sma50", "#F59E0B", 1, true]] }, sma100: { ad: "SMA 100", terim: "SMA", anahtarlar: [["sma100", "#FB7185", 1, true]] },
  sma200: { ad: "SMA 200", terim: "SMA", anahtarlar: [["sma200", "#A855F7", 1, true]] },
  bollinger: { ad: "Bollinger", terim: "Bollinger", anahtarlar: [["bb_ust", "#7C8BA3", 1, true], ["bb_orta", "#7C8BA3", 1], ["bb_alt", "#7C8BA3", 1, true]] },
  supertrend: { ad: "Supertrend", terim: "Supertrend", anahtarlar: [["supertrend", "#EAB308", 2]] }, vwap: { ad: "VWAP", terim: "VWAP", anahtarlar: [["vwap", "#EC4899", 1]] },
  hull: { ad: "Hull MA", terim: "Hull MA", anahtarlar: [["hull", "#22C55E", 1]] },
  ichimoku: { ad: "Ichimoku", terim: "Ichimoku", anahtarlar: [["tenkan", "#38BDF8", 1], ["kijun", "#F97316", 1], ["span_a", "#10B981", 1, true], ["span_b", "#EF4444", 1, true]] },
};
export const ALT_PANELLER: Record<string, { ad: string; terim: string; cizgi: [string, string][]; hist?: string; seviye?: number[] }> = {
  rsi: { ad: "RSI (14)", terim: "RSI", cizgi: [["rsi", "#38BDF8"]], seviye: [30, 70] }, macd: { ad: "MACD", terim: "MACD", cizgi: [["macd", "#38BDF8"], ["macd_sinyal", "#F59E0B"]], hist: "macd_hist" },
  stoch: { ad: "Stoch RSI", terim: "Stochastic RSI", cizgi: [["stoch_k", "#38BDF8"], ["stoch_d", "#F59E0B"]], seviye: [20, 80] }, adx: { ad: "ADX (14)", terim: "ADX", cizgi: [["adx", "#A855F7"]], seviye: [25] },
  cci: { ad: "CCI (20)", terim: "CCI", cizgi: [["cci", "#2DD4BF"]], seviye: [-100, 100] }, williams: { ad: "Williams %R", terim: "Williams %R", cizgi: [["williams", "#FB7185"]], seviye: [-80, -20] },
  atr: { ad: "ATR (14)", terim: "ATR", cizgi: [["atr", "#EAB308"]] }, obv: { ad: "OBV", terim: "OBV", cizgi: [["obv", "#22C55E"]] },
};

/** TradingView Lightweight Charts ile mum grafiği; alt göstergeler ayrı bölmelerde çizilir. */
export function MumGrafik({ v, cizgiler, paneller, analiz, dilim, seviyeler, plan, haberler }: {
  v: GrafikVeri; cizgiler: string[]; paneller: string[]; analiz: Analiz; dilim: string; seviyeler: boolean; plan: boolean; haberler: Haber[] | null;
}) {
  const kap = useRef<HTMLDivElement>(null);
  const tema = useTema();
  const [ust, setUst] = useState<number | null>(null);
  const yuk = 440 + paneller.length * 120;
  useEffect(() => {
    if (!kap.current) return;
    const birim = (x: number) => sayi(x, Math.abs(x) >= 1e6 ? 0 : 2);
    const g: IChartApi = createChart(kap.current, {
      autoSize: true, localization: { locale: "tr-TR", priceFormatter: birim },
      layout: { background: { type: ColorType.Solid, color: "transparent" }, textColor: renk("--text-secondary"), fontFamily: "JetBrains Mono Variable, monospace", fontSize: 11, panes: { separatorColor: renk("--border-subtle") } },
      grid: { vertLines: { color: renk("--border-subtle") + "55" }, horzLines: { color: renk("--border-subtle") + "88" } },
      rightPriceScale: { borderColor: renk("--border-subtle") }, timeScale: { borderColor: renk("--border-subtle"), timeVisible: ["15m", "1h", "4h"].includes(dilim), secondsVisible: false }, crosshair: { mode: 0 },
    });
    const z = v.zaman as UTCTimestamp[];
    const mum = g.addSeries(CandlestickSeries, { upColor: "#10B981", downColor: "#EF4444", borderVisible: false, wickUpColor: "#10B981", wickDownColor: "#EF4444" });
    mum.setData(z.map((time, i) => ({ time, open: v.open[i], high: v.high[i], low: v.low[i], close: v.close[i] })));
    mum.priceScale().applyOptions({ scaleMargins: { top: 0.06, bottom: 0.2 } });
    const hacim = g.addSeries(HistogramSeries, { priceScaleId: "hacim", priceLineVisible: false, lastValueVisible: false, priceFormat: { type: "volume" } });
    hacim.setData(z.map((time, i) => ({ time, value: v.volume[i], color: v.close[i] >= v.open[i] ? "#10B98155" : "#EF444455" })));
    g.priceScale("hacim").applyOptions({ scaleMargins: { top: 0.84, bottom: 0 } });
    const seri = (k: string) => z.map((time, i) => { const d = v.cizgiler[k]?.[i]; return d == null ? { time } : { time, value: d }; });
    for (const c of cizgiler) for (const [k, r, w, kesik] of CIZGILER[c].anahtarlar)
      g.addSeries(LineSeries, { color: r, lineWidth: w as 1 | 2, lineStyle: kesik ? LineStyle.Dashed : LineStyle.Solid, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false }).setData(seri(k));
    const kendi = v.para_birimi === analiz.para_birimi;
    const cizgi = (price: number, title: string, color: string) => mum.createPriceLine({ price, title, color, lineWidth: 1, lineStyle: LineStyle.Dashed, axisLabelVisible: true });
    if (seviyeler && kendi) {
      analiz.destek_direnc.destek.forEach((s, i) => cizgi(s.fiyat, `Destek ${i + 1}`, renk("--poz")));
      analiz.destek_direnc.direnc.forEach((s, i) => cizgi(s.fiyat, `Direnç ${i + 1}`, renk("--neg")));
    }
    if (plan && kendi && analiz.plan) {
      cizgi(analiz.plan.stop, "Stop", renk("--neg")); cizgi(analiz.plan.hedef1, "Hedef 1", renk("--accent-brand")); cizgi(analiz.plan.hedef2, "Hedef 2", renk("--accent-brand"));
    }
    const isaret: SeriesMarker<Time>[] = [];
    const yon = v.cizgiler.supertrend_yon;
    if (cizgiler.includes("supertrend")) z.forEach((time, i) => {
      if (i && yon[i] != null && yon[i - 1] != null && yon[i] !== yon[i - 1])
        isaret.push(yon[i] === 1 ? { time, position: "belowBar", shape: "arrowUp", color: renk("--poz"), text: "AL" } : { time, position: "aboveBar", shape: "arrowDown", color: renk("--neg"), text: "SAT" });
    });
    if (haberler?.length) {
      // Haber, yayımlandığı andan önce açılmış son muma işaretlenir.
      const say = new Map<number, number>();
      for (const h of haberler) {
        const t = Date.parse(h.zaman) / 1000 + (["15m", "1h", "4h"].includes(dilim) ? (analiz.piyasa === "BIST" ? 3 : -5) * 3600 : 0);
        let i = z.length - 1;
        while (i >= 0 && z[i] > t) i--;
        if (i >= 0) say.set(i, (say.get(i) ?? 0) + 1);
      }
      for (const [i, n] of say) isaret.push({ time: z[i], position: "aboveBar", shape: "circle", color: renk("--accent-brand"), text: n > 1 ? `H×${n}` : "H" });
    }
    createSeriesMarkers(mum, isaret.sort((a, b) => (a.time as number) - (b.time as number)));
    paneller.forEach((p, n) => {
      const t = ALT_PANELLER[p];
      if (t.hist) g.addSeries(HistogramSeries, { priceLineVisible: false, lastValueVisible: false }, n + 1).setData(z.map((time, i) => { const d = v.cizgiler[t.hist!][i]; return d == null ? { time } : { time, value: d, color: d >= 0 ? "#10B98188" : "#EF444488" }; }));
      t.cizgi.forEach(([k, r], j) => {
        const s = g.addSeries(LineSeries, { color: r, lineWidth: 1, priceLineVisible: false, title: j ? "" : t.ad }, n + 1);
        s.setData(seri(k));
        if (!j) t.seviye?.forEach((price) => s.createPriceLine({ price, color: renk("--text-muted"), lineWidth: 1, lineStyle: LineStyle.Dotted, axisLabelVisible: false, title: "" }));
      });
    });
    g.panes().forEach((p, i) => p.setStretchFactor(i ? 1 : 3.7));
    g.timeScale().setVisibleLogicalRange({ from: Math.max(0, z.length - 160), to: z.length + 4 });
    g.subscribeCrosshairMove((o) => setUst(o.logical != null && o.logical >= 0 && o.logical < z.length ? o.logical : null));
    return () => g.remove();
  }, [v, cizgiler, paneller, analiz, dilim, seviyeler, plan, haberler, tema]);
  const i = ust ?? v.zaman.length - 1;
  return (
    <div>
      <div className="s mb-1 flex flex-wrap gap-x-4 text-xs text-ikincil">
        {v.zaman[i] && <span>{new Date(v.zaman[i] * 1000).toLocaleString("tr-TR", { timeZone: "UTC", dateStyle: "short", ...(["15m", "1h", "4h"].includes(dilim) ? { timeStyle: "short" } : {}) })}</span>}
        {([["A", v.open], ["Y", v.high], ["D", v.low], ["K", v.close]] as const).map(([a, d]) => <span key={a} title={{ A: "Açılış", Y: "Yüksek", D: "Düşük", K: "Kapanış" }[a]}>{a} <b className="text-metin">{sayi(d[i])}</b></span>)}
        <span>Hacim <b className="text-metin">{sayi(v.volume[i], 0)}</b></span>
      </div>
      <div ref={kap} style={{ height: yuk }} role="img" aria-label={`${analiz.kisa} mum grafiği`} data-testid="mum-grafik" />
    </div>
  );
}

/** Zaman serisi çizgileri (ECharts). */
export function CizgiGrafik({ seriler, x, yaz, yuk = 260, alan }: { seriler: { ad: string; veri: (number | null)[]; renk: string; kesik?: boolean }[]; x: string[]; yaz: (v: number) => string; yuk?: number; alan?: boolean }) {
  const kap = useRef<HTMLDivElement>(null);
  const tema = useTema();
  const yazRef = useRef(yaz);
  yazRef.current = yaz;
  useEffect(() => {
    let g: import("echarts/core").ECharts | undefined, iptal = false;
    let go: ResizeObserver | undefined;
    (async () => {
      const [core, { LineChart }, comp, { CanvasRenderer }] = await Promise.all([import("echarts/core"), import("echarts/charts"), import("echarts/components"), import("echarts/renderers")]);
      if (iptal || !kap.current) return;
      core.use([LineChart, comp.GridComponent, comp.TooltipComponent, comp.LegendComponent, CanvasRenderer]);
      g = core.init(kap.current);
      const y = (v: unknown) => (typeof v === "number" ? yazRef.current(v) : "—");
      g.setOption({
        animation: false, textStyle: { fontFamily: "Inter Variable, sans-serif" }, grid: { left: 8, right: 8, top: seriler.length > 1 ? 34 : 12, bottom: 4, containLabel: true },
        legend: seriler.length > 1 ? { top: 0, left: 0, textStyle: { color: renk("--text-secondary") }, itemWidth: 22, itemHeight: 2, icon: "rect" } : undefined,
        tooltip: { trigger: "axis", backgroundColor: renk("--bg-elevated"), borderColor: renk("--border-subtle"), textStyle: { color: renk("--text-primary"), fontSize: 12 }, valueFormatter: y },
        xAxis: { type: "category", data: x, boundaryGap: false, axisLine: { lineStyle: { color: renk("--border-subtle") } }, axisLabel: { color: renk("--text-secondary"), fontSize: 11, hideOverlap: true } },
        yAxis: { type: "value", scale: !alan, position: "right", axisLabel: { color: renk("--text-secondary"), fontSize: 11, formatter: (v: number) => yazRef.current(v) }, splitLine: { lineStyle: { color: renk("--border-subtle"), opacity: 0.6 } } },
        series: seriler.map((s) => ({ name: s.ad, type: "line", data: s.veri, showSymbol: false, sampling: "lttb", connectNulls: true, lineStyle: { color: s.renk, width: 2, type: s.kesik ? "dashed" : "solid" }, itemStyle: { color: s.renk }, areaStyle: alan ? { color: s.renk, opacity: 0.15 } : undefined })),
      });
      go = new ResizeObserver(() => g?.resize());
      go.observe(kap.current);
    })();
    return () => { iptal = true; go?.disconnect(); g?.dispose(); };
  }, [seriler, x, alan, tema]);
  return <div ref={kap} style={{ height: yuk }} role="img" aria-label={`${seriler.map((s) => s.ad).join(" ve ")} grafiği`} />;
}

export function Mini({ d, yukari }: { d: number[]; yukari: boolean }) {
  if (d.length < 2) return null;
  const [a, b] = [Math.min(...d), Math.max(...d)];
  const yol = d.map((v, i) => `${i ? "L" : "M"}${((i / (d.length - 1)) * 96 + 2).toFixed(1)} ${(26 - ((v - a) / (b - a || 1)) * 22).toFixed(1)}`).join("");
  return <svg viewBox="0 0 100 30" className="h-7 w-20" aria-hidden><path d={yol} fill="none" stroke={yukari ? "var(--poz)" : "var(--neg)"} strokeWidth="2" /></svg>;
}

const DAGILIM = ["#3B82F6", "#14B8A6", "#F59E0B", "#A855F7", "#EC4899", "#84CC16", "#F97316", "#64748B"];
export function Dagilim({ parcalar }: { parcalar: { ad: string; oran: number }[] }) {
  const p = parcalar.length > 8 ? [...parcalar.slice(0, 7), { ad: "Diğer", oran: parcalar.slice(7).reduce((t, x) => t + x.oran, 0) }] : parcalar;
  return (
    <div>
      <div className="flex h-5 gap-0.5 overflow-hidden rounded-md" aria-hidden>{p.map((x, i) => <span key={x.ad} style={{ width: `${x.oran * 100}%`, background: DAGILIM[i] }} />)}</div>
      <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[13px]">{p.map((x, i) => <li key={x.ad} className="flex items-center gap-1.5"><span className="size-2.5 rounded-sm" style={{ background: DAGILIM[i] }} />{x.ad} <b className="s">%{sayi(x.oran * 100, 1)}</b></li>)}</ul>
    </div>
  );
}
