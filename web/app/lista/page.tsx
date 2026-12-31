import type { Metadata } from "next";
import { ListaPrecios } from "@/components/ListaPrecios";
import { MARCA } from "@/lib/config";
import { cargarTienda } from "@/lib/datos";

/** Precios siempre del momento, nunca los del último armado. */
export const dynamic = "force-dynamic";

export async function generateMetadata(): Promise<Metadata> {
  const activa = (await cargarTienda())?.listaPrecios === true;
  return {
    title: "Lista de precios completa",
    description: `Todos los productos de ${MARCA.brand_name} con foto, código, precio y últimos cambios.`,
    alternates: { canonical: "/lista" },
    robots: activa ? undefined : { index: false, follow: true },
  };
}

export default async function PaginaLista() {
  return <ListaPrecios inicial={await cargarTienda()} />;
}
