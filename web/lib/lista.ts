import { cambioVisible, indiceTexto, normalizar, precioFinal } from "./filtros";
import type { ProductoTienda } from "./tipos";

/** Lógica de la lista de precios completa (`/lista`): filtrar y ordenar por columna. */
export const COLUMNAS_ORDEN = ["codigo", "nombre", "rubro", "unidad", "precio", "cambio"] as const;
export type ColumnaOrden = (typeof COLUMNAS_ORDEN)[number];
export interface OrdenLista {
  columna: ColumnaOrden;
  asc: boolean;
}
export type CambioLista = "todos" | "subieron" | "bajaron";

export interface FiltroLista {
  q: string;
  rubro: string | null;
  cambio: CambioLista;
}

/** Tocar la misma columna invierte; otra columna empieza ascendente (el cambio, por la suba más grande). */
export function siguienteOrden(actual: OrdenLista, columna: ColumnaOrden): OrdenLista {
  if (actual.columna === columna) return { columna, asc: !actual.asc };
  return { columna, asc: columna !== "cambio" };
}

export function filtrarLista(productos: ProductoTienda[], f: FiltroLista, indice?: Map<string, string>): ProductoTienda[] {
  const palabras = normalizar(f.q).split(" ").filter(Boolean);
  return productos.filter((p) => {
    if (f.rubro && p.rubroId !== f.rubro) return false;
    if (f.cambio !== "todos" && cambioVisible(p)?.sube !== (f.cambio === "subieron")) return false;
    if (palabras.length === 0) return true;
    const texto = indice?.get(p.id) ?? indiceTexto(p);
    return palabras.every((w) => texto.includes(w));
  });
}

const comparar = new Intl.Collator("es", { numeric: true, sensitivity: "base" }).compare;

/** Los vacíos (sin precio, sin cambio, sin rubro) quedan al final en los dos sentidos. */
export function ordenarLista(productos: ProductoTienda[], orden: OrdenLista, rubros: Map<string, string>): ProductoTienda[] {
  const valor = (p: ProductoTienda): string | number | null => {
    switch (orden.columna) {
      case "codigo":
        return p.codigo;
      case "nombre":
        return p.nombre;
      case "rubro":
        return (p.rubroId ? rubros.get(p.rubroId) : null) ?? null;
      case "unidad":
        return p.unidad;
      case "precio":
        return p.nivel === "agotado" ? null : precioFinal(p);
      case "cambio":
        return cambioVisible(p)?.pct ?? null;
    }
  };
  const sentido = orden.asc ? 1 : -1;
  return productos
    .map((p) => ({ p, v: valor(p) }))
    .sort((a, b) => {
      if (a.v === null || b.v === null) return Number(a.v === null) - Number(b.v === null) || comparar(a.p.nombre, b.p.nombre);
      const d = typeof a.v === "number" && typeof b.v === "number" ? a.v - b.v : comparar(String(a.v), String(b.v));
      return d * sentido || comparar(a.p.nombre, b.p.nombre);
    })
    .map((x) => x.p);
}
