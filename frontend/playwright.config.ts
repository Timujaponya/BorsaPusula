import { defineConfig } from "@playwright/test";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

// Testler demo veriyle ve geçici bir veri klasörüyle çalışır; kişisel portföye dokunmaz.
const API = 8123, WEB = 3123;
const python = process.env.PYTHON ?? (process.platform === "win32" ? "..\\backend\\.venv\\Scripts\\python.exe" : "../backend/.venv/bin/python");
const cokluCalistirma = process.env.E2E_VERI ?? mkdtempSync(join(tmpdir(), "borsapusula-e2e-"));
process.env.E2E_VERI = cokluCalistirma;

export default defineConfig({
  testDir: "./e2e", timeout: 60_000, expect: { timeout: 20_000 }, workers: 1, reporter: "list",
  use: { baseURL: `http://127.0.0.1:${WEB}`, locale: "tr-TR", timezoneId: "Europe/Istanbul", viewport: { width: 1360, height: 900 }, acceptDownloads: true,
    launchOptions: process.env.CHROMIUM_YOLU ? { executablePath: process.env.CHROMIUM_YOLU } : {} },
  webServer: [
    { command: `${python} -m uvicorn borsapusula.api.ana:app --app-dir ../backend --port ${API}`, url: `http://127.0.0.1:${API}/api/durum`, timeout: 60_000,
      env: { VERI_SAGLAYICI: "demo", VERI_DIZINI: cokluCalistirma, ZAMANLAYICI_ACIK: "false", AI_SAGLAYICI: "yok" } },
    { command: `npm run build && npx next start -H 127.0.0.1 -p ${WEB}`, url: `http://127.0.0.1:${WEB}`, timeout: 180_000, env: { BACKEND_URL: `http://127.0.0.1:${API}` } },
  ],
});
