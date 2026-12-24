"use client";
import { Hata } from "@/components/ortak";

export default function Sorun({ reset }: { error: Error; reset: () => void }) {
  return <Hata metin="Bu ekran gösterilirken beklenmeyen bir sorun oluştu." tekrar={reset} />;
}
