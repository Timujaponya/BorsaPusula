import type { Metadata } from "next";
import { Laboratuvar } from "@/components/laboratuvar";

export const metadata: Metadata = { title: "Backtest Laboratuvarı" };
export default async function Sayfa({ searchParams }: { searchParams: Promise<{ sembol?: string | string[] }> }) {
  const { sembol } = await searchParams;
  return <Laboratuvar ilk={typeof sembol === "string" ? sembol : "THYAO"} />;
}
