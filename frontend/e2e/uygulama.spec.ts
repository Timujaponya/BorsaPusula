import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";

const UYARI = /yatırım danışmanlığı kapsamında değildir/;
let hatalar: string[] = [];
test.beforeEach(({ page }) => {
  hatalar = [];
  page.on("pageerror", (e) => hatalar.push(e.message));
  page.on("console", (m) => { if (m.type() === "error") hatalar.push(m.text()); });
});
test.afterEach(() => expect(hatalar, "tarayıcı konsolunda hata olmamalı").toEqual([]));
const temizMetin = async (page: Page) => expect(await page.locator("main").innerText()).not.toMatch(/NaN|undefined|null|Infinity/);
const hisseSec = async (page: Page, kod: string) => {
  const kutu = page.locator("main").getByRole("combobox", { name: "Hisse ara" });
  await kutu.fill(kod);
  await page.getByRole("option", { name: new RegExp(`^${kod}`) }).click();
};

for (const kod of ["THYAO", "AAPL"]) {
  test(`${kod}: karar paneli ve altı uzman sekmesi`, async ({ page }) => {
    await page.goto(`/hisse/${kod}`);
    const karar = page.getByTestId("karar");
    await expect(karar).toContainText(/Birleşik Sonuç: (POZİTİF|NÖTR|NEGATİF)/);
    await expect(karar).toContainText(/AL|BEKLE|SAT/);
    for (const s of ["Teknik Sinyal", "Temel Sağlık", "Geçmiş Risk", "Güvenilir Haber", "Artılar (+)", "Eksiler (-)"]) await expect(karar).toContainText(s);
    await expect(page.getByTestId("fiyat")).toHaveText(kod === "THYAO" ? /^[\d.]+,\d\d ₺$/ : /^\$[\d.]+,\d\d$/);
    await expect(page.locator("#sekme-icerik canvas").first()).toBeVisible();
    for (const [ad, metin] of [["Sinyal Matrisi ve Pivotlar", "Camarilla"], ["Performans ve Risk", "Sortino"], ["Backtest", "Supertrend Takibi"], ["Temel ve Rakipler", "Sektör Kıyaslaması"], ["Haberler", "Duygu skoru"]]) {
      await page.getByRole("tab", { name: ad }).click();
      await expect(page.locator("#sekme-icerik")).toContainText(metin);
      await expect(page.locator("#sekme-icerik [aria-busy]")).toHaveCount(0);
      await temizMetin(page);
    }
    await expect(page.locator("footer").getByText(UYARI)).toBeVisible();
  });
}

test("detay bağlantısı ilgili sekmeyi açar, terim ipucu görünür", async ({ page }) => {
  await page.goto("/hisse/THYAO");
  await page.getByRole("button", { name: /Temel Sağlık/ }).click();
  await expect(page.getByRole("tab", { name: "Temel ve Rakipler" })).toHaveAttribute("aria-selected", "true");
  await page.getByRole("button", { name: "ROE: Bu ne demek?" }).first().focus();
  await expect(page.getByRole("tooltip")).toContainText("Bu ne demek?");
});

test("grafik: bütün zaman dilimleri, para birimi ve göstergeler", async ({ page }) => {
  await page.goto("/hisse/AAPL");
  for (const d of ["15 dk", "1 saat", "4 saat", "Haftalık", "Aylık", "Günlük"]) {
    await page.getByRole("group", { name: "Zaman dilimi" }).getByRole("button", { name: d, exact: true }).click();
    await expect(page.locator("#sekme-icerik canvas").first()).toBeVisible();
  }
  await page.getByRole("button", { name: "TL (₺)" }).click();
  await expect(page.locator("#sekme-icerik canvas").first()).toBeVisible();
  for (const g of ["Ichimoku", "Bollinger", "MACD", "Stop ve hedefler"]) await page.locator("label", { hasText: g }).getByRole("checkbox").check();
  await expect(page.locator("#sekme-icerik canvas").first()).toBeVisible();
});

test("arama, izleme listesi ve panel", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("main").getByText("Dolar/TL").first()).toBeVisible();
  const ara = page.locator("header").getByRole("combobox");
  await ara.fill("garan");
  await expect(page.getByRole("option", { name: /GARAN/ })).toBeVisible();
  await ara.press("Enter");
  await expect(page).toHaveURL(/hisse\/GARAN/);
  const izle = page.getByRole("button", { name: /İzlemeye Al|İzleniyor/ });
  await expect(izle).toBeEnabled();
  if ((await izle.innerText()).includes("Al")) await izle.click();
  await expect(izle).toContainText("İzleniyor");
  await page.goto("/");
  await expect(page.getByTestId("izleme")).toContainText("GARAN");
  await temizMetin(page);
});

test("haberler: rozetler ve süzgeç", async ({ page }) => {
  await page.goto("/haberler");
  await expect(page.getByTestId("haber").first()).toBeVisible();
  await page.getByRole("button", { name: "Resmi", exact: true }).click();
  for (const h of await page.getByTestId("haber").all()) await expect(h).toContainText("RESMİ");
});

test("tarayıcı: tarama, hazır liste ve ileri ölçüt", async ({ page }) => {
  test.setTimeout(150_000);
  await page.goto("/tarayici");
  await page.getByRole("button", { name: "BIST", exact: true }).click();
  await page.getByRole("button", { name: "Hisseleri Tara" }).click();
  await expect(page.getByRole("button", { name: /Taranıyor/ })).toBeVisible();
  await expect(page.getByRole("button", { name: "Hisseleri Tara" })).toBeVisible({ timeout: 120_000 });
  await page.getByRole("button", { name: "Tümü", exact: true }).click();
  const say = async () => Number((await page.getByRole("heading", { name: /hisse bulundu/ }).innerText()).split(" ")[0]);
  await expect.poll(say).toBeGreaterThan(20);
  const once = await say();
  await page.getByRole("button", { name: "Aşırı satılmış" }).click();
  await expect.poll(say).toBeLessThan(once);
});

test("backtest: hazır ve özel strateji Al-Tut ile kıyaslanır", async ({ page }) => {
  await page.goto("/backtest?sembol=AAPL");
  await expect(page.getByTestId("bt-sonuc")).toContainText("Al-Tut getirisi");
  await expect(page.getByText(/\$1,50 sabit/)).toBeVisible();
  await page.getByRole("combobox", { name: "Strateji", exact: true }).selectOption("ozel");
  await page.getByRole("button", { name: "Backtest'i Çalıştır" }).click();
  await expect(page.getByRole("heading", { name: "AAPL · Özel Strateji" })).toBeVisible();
  await temizMetin(page);
});

test("portföy: elle giriş, dosya ön izleme, kayıt, yineleme koruması", async ({ page }) => {
  await page.goto("/portfoy");
  await hisseSec(page, "THYAO");
  await page.getByLabel("Tarih").fill("2026-02-10");
  await page.getByLabel("Adet").fill("100");
  await page.getByLabel(/^Fiyat/).fill("284,50");
  await page.getByRole("button", { name: "İşlemi Kaydet", exact: true }).click();
  await expect(page.getByText("THYAO işlemi kaydedildi.")).toBeVisible();
  await expect(page.getByTestId("portfoy-ozet")).toContainText("₺");
  const dosya = { name: "midas.csv", mimeType: "text/csv", buffer: Buffer.from("Tarih;Sembol;İşlem;Adet;Fiyat;Para Birimi;Komisyon\n20.02.2026;AAPL;Alış;2,5;189,45;USD;1,50\n") };
  await page.getByLabel("İşlem dosyası").setInputFiles(dosya);
  await expect(page.getByTestId("onizleme")).toContainText("1 işlem okundu");
  await page.getByRole("button", { name: "1 İşlemi Kaydet" }).click();
  await expect(page.getByText("1 işlem eklendi.")).toBeVisible();
  await page.getByLabel("İşlem dosyası").setInputFiles(dosya);
  await page.getByRole("button", { name: "1 İşlemi Kaydet" }).click();
  await expect(page.getByText(/0 işlem eklendi, 1 işlem zaten kayıtlıydı/)).toBeVisible();
  await temizMetin(page);
});

test("raporlar: dört şablon indirilir ve arşive girer", async ({ page, request }) => {
  expect((await request.post("/api/portfoy/islemler", { data: { tarih: "2026-03-02", sembol: "GARAN", yon: "AL", adet: 10, fiyat: 120 } })).ok()).toBe(true);
  test.setTimeout(150_000);
  await page.goto("/raporlar");
  const uret = async (ad: RegExp) => {
    const [d] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "PDF Üret" }).click()]);
    expect(d.suggestedFilename()).toMatch(ad);
    expect(readFileSync(await d.path()).subarray(0, 5).toString()).toBe("%PDF-");
    await expect(page.getByTestId("arsiv")).toContainText(d.suggestedFilename());
  };
  await hisseSec(page, "THYAO");
  await uret(/^DEMO_THYAO_Kapsamli_Rapor_\d{4}-\d\d-\d\d.*\.pdf$/);
  await page.getByRole("button", { name: "Özet Kart" }).click();
  await uret(/^DEMO_THYAO_.*\.pdf$/);
  await page.getByRole("button", { name: "Karşılaştırma" }).click();
  await hisseSec(page, "PGSUS");
  await uret(/\.pdf$/);
  await page.getByRole("button", { name: "Portföy", exact: true }).click();
  await uret(/Portfoy.*\.pdf$/i);
});

test("alarm kurulur, çalar ve okunur", async ({ page }) => {
  await page.goto("/alarmlar");
  await hisseSec(page, "THYAO");
  await page.getByLabel("Eşik").fill("1");
  await page.getByRole("button", { name: "Alarm Kur" }).click();
  await expect(page.getByTestId("alarmlar")).toContainText("THYAO");
  await page.getByRole("button", { name: "Şimdi Denetle" }).click();
  await expect(page.getByText(/eşiğinin üstüne çıktı/).first()).toBeVisible();
  await page.getByRole("button", { name: "Tümünü okundu say" }).click();
  await expect(page.getByText("Yeni ·")).toHaveCount(0);
});

test("mobil ekranda yatay taşma yok, aydınlık tema kalıcı", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const y of ["/", "/hisse/THYAO", "/haberler", "/tarayici", "/backtest", "/portfoy", "/raporlar", "/alarmlar"]) {
    await page.goto(y);
    await expect(page.locator("main h1")).toBeVisible();
    await expect(page.locator("main [aria-busy]")).toHaveCount(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), y).toBeLessThanOrEqual(0);
  }
  await page.getByRole("button", { name: /tema değiştir/ }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-tema", "aydinlik");
});
