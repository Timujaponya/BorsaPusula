"use client";
import { useState } from "react";
import { HaberListesi } from "@/components/haberler";
import { Baslik, Secim } from "@/components/ortak";

export default function Haberler() {
  const [p, setP] = useState("BIST");
  return (
    <div className="grid gap-4">
      <Baslik alt="Yalnızca resmi kurumlar, ana akım finans medyası ve kamuya açık araştırmalar. Sosyal medya, Telegram ve forum içerikleri alınmaz."
        sag={<Secim ad="Piyasa" deger={p} sec={setP} secenekler={[["BIST", "Borsa İstanbul"], ["ABD", "ABD"]]} />}>Güvenilir Haberler</Baslik>
      <HaberListesi key={p} yol={`haberler?piyasa=${p}&cevir=true`} />
    </div>
  );
}
