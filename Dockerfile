# Sunucuda yayın: web arayüzü, Python arka ucu ve PDF için Chromium tek imajda. Kurulum: docs/YAYIN.md
FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
# Uygulamanın yayınlanacağı alt yol, ör. /apps/a/borsapusula (boş = alan adının kökü)
ARG NEXT_PUBLIC_KOK=""
ENV NEXT_PUBLIC_KOK=$NEXT_PUBLIC_KOK BAGIMSIZ_DERLEME=1 NEXT_TELEMETRY_DISABLED=1
RUN npm run build

# Chromium ve sistem paketleri bu imajda hazır gelir; sürüm aşağıdaki playwright sürümüyle aynı olmalıdır.
FROM mcr.microsoft.com/playwright/python:v1.66.1-noble
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 NEXT_TELEMETRY_DISABLED=1 \
    MALLOC_ARENA_MAX=2 OPENBLAS_NUM_THREADS=1 VERI_DIZINI=/veri
WORKDIR /uygulama
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir --break-system-packages -r backend/requirements.txt playwright==1.66.1
COPY --from=web /usr/local/bin/node /usr/local/bin/node
COPY backend/ backend/
COPY --from=web /web/.next/standalone web/
COPY --from=web /web/.next/static web/.next/static
COPY --from=web /web/public web/public
COPY sunucu.sh ./
CMD ["bash", "sunucu.sh"]
