import type { NextConfig } from "next";

const backend = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

const config: NextConfig = {
  basePath: process.env.NEXT_PUBLIC_KOK ?? "",
  output: process.env.BAGIMSIZ_DERLEME ? "standalone" : undefined, // yalnız Docker imajı için
  // Tarayıcı yalnızca bu uygulamayla konuşur; veri istekleri Python arka ucuna aktarılır.
  rewrites: async () => [{ source: "/api/:yol*", destination: `${backend}/api/:yol*` }],
  experimental: { proxyTimeout: 300_000 },
  poweredByHeader: false,
};
export default config;
