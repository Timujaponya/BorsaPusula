import type { Metadata } from "next";
import { HisseEkrani } from "@/components/hisse/ekran";

type P = { params: Promise<{ kod: string }> };
export const generateMetadata = async ({ params }: P): Promise<Metadata> => ({ title: decodeURIComponent((await params).kod).toUpperCase() });
export default async function Sayfa({ params }: P) {
  const kod = decodeURIComponent((await params).kod);
  return <HisseEkrani key={kod} kod={kod} />;
}
