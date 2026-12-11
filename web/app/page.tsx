import { Tienda } from "@/components/Tienda";
import { MARCA, SITIO_URL } from "@/lib/config";
import { cargarTienda } from "@/lib/datos";
import { filtrosDesdeURL } from "@/lib/filtros";

export default async function Inicio({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const [tienda, params] = await Promise.all([cargarTienda(), searchParams]);
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (typeof v === "string") p.set(k, v);
  const datosEstructurados = {
    "@context": "https://schema.org",
    "@type": "HardwareStore",
    name: MARCA.brand_name,
    slogan: MARCA.slogan,
    url: SITIO_URL,
    logo: `${SITIO_URL}/img/logo-512.png`,
    telephone: MARCA.whatsapp,
    address: { "@type": "PostalAddress", addressLocality: "Eldorado", addressRegion: "Misiones", addressCountry: "AR" },
  };
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(datosEstructurados) }} />
      <Tienda inicial={tienda} filtrosIniciales={filtrosDesdeURL(p)} productoInicial={p.get("p")} />
    </>
  );
}
