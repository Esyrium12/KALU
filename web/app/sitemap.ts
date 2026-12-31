import type { MetadataRoute } from "next";
import { cargarTienda } from "@/lib/datos";

const CANONICAL_URL = "https://ferreteriakalu.com.ar";

/** Se arma en cada pedido: `/lista` entra o sale según lo que configure el comercio en SELLARA. */
export const dynamic = "force-dynamic";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const lista = (await cargarTienda())?.listaPrecios === true ? ["/lista"] : [];
  return [
    ...["", ...lista].map((ruta) => ({
      url: `${CANONICAL_URL}${ruta}`,
      lastModified: new Date(),
      changeFrequency: "daily" as const,
      priority: ruta ? 0.8 : 1,
    })),
    ...["/terminos", "/privacidad", "/cookies"].map((ruta) => ({
      url: `${CANONICAL_URL}${ruta}`,
      lastModified: new Date("2026-12-15"),
      changeFrequency: "yearly" as const,
      priority: 0.2,
    })),
  ];
}
