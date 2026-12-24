import Link from "next/link";

export default function Bulunamadi() {
  return <div className="kart mx-auto max-w-lg text-center"><h1 className="text-xl font-bold">Sayfa bulunamadı</h1><p className="my-3 text-ikincil">Aradığınız sayfa taşınmış veya hiç var olmamış olabilir.</p><Link className="dugme dugme-ana" href="/">Panele Dön</Link></div>;
}
