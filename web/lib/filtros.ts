import type { CambioPrecio, InsigniaTienda, ProductoTienda } from "./tipos";

/** Filtros de la tienda. Viven en la URL (`?q=&rubro=&...`) para poder compartir una búsqueda. */
export interface Filtros {
  q: string;
  rubro: string | null;
  clasificacion: string | null;
  min: number | null;
  max: number | null;
  /** Atajos: novedades, reingresos, ofertas (oferta + descuento + promo), destacados, más buscados. */
  ver: Vista | null;
  conStock: boolean;
  orden: Orden;
}

export const VISTAS = ["mas_buscados", "novedades", "reingresos", "ofertas", "destacados", "subieron", "bajaron"] as const;
export type Vista = (typeof VISTAS)[number];

export const ORDENES = ["destacados", "precio_asc", "precio_desc", "nombre", "nuevos", "cambio"] as const;
export type Orden = (typeof ORDENES)[number];

export const TEXTO_VISTA: Record<Vista, string> = {
  novedades: "Novedades",
  reingresos: "Reingresos",
  ofertas: "Ofertas y descuentos",
  destacados: "Destacados",
  mas_buscados: "Más buscados",
  subieron: "Subieron de precio",
  bajaron: "Bajaron de precio",
};

export const TEXTO_ORDEN: Record<Orden, string> = {
  destacados: "Más buscados primero",
  precio_asc: "Menor precio",
  precio_desc: "Mayor precio",
  nombre: "Nombre (A-Z)",
  nuevos: "Más nuevos",
  cambio: "Últimos cambios de precio",
};

export const FILTROS_VACIOS: Filtros = {
  q: "",
  rubro: null,
  clasificacion: null,
  min: null,
  max: null,
  ver: null,
  conStock: false,
  orden: "destacados",
};

const numero = (v: string | null) => {
  if (v === null || v.trim() === "") return null;
  const n = Number(v);
  return Number.isFinite(n) && n >= 0 ? n : null;
};

export function filtrosDesdeURL(p: URLSearchParams): Filtros {
  const ver = p.get("ver");
  const orden = p.get("orden");
  return {
    q: (p.get("q") ?? "").slice(0, 80),
    rubro: p.get("rubro") || null,
    clasificacion: p.get("cat") || null,
    min: numero(p.get("min")),
    max: numero(p.get("max")),
    ver: (VISTAS as readonly string[]).includes(ver ?? "") ? (ver as Vista) : null,
    conStock: p.get("stock") === "1",
    orden: (ORDENES as readonly string[]).includes(orden ?? "") ? (orden as Orden) : "destacados",
  };
}

export function filtrosAURL(f: Filtros): string {
  const p = new URLSearchParams();
  if (f.q.trim()) p.set("q", f.q.trim());
  if (f.rubro) p.set("rubro", f.rubro);
  if (f.clasificacion) p.set("cat", f.clasificacion);
  if (f.min !== null) p.set("min", String(f.min));
  if (f.max !== null) p.set("max", String(f.max));
  if (f.ver) p.set("ver", f.ver);
  if (f.conStock) p.set("stock", "1");
  if (f.orden !== "destacados") p.set("orden", f.orden);
  const s = p.toString();
  return s ? `?${s}` : "";
}

/** Minúsculas sin acentos ni signos. */
export function normalizar(t: string): string {
  return t
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[^a-z0-9ñ]+/g, " ")
    .trim();
}

/** Precio que paga el cliente por unidad (con la oferta si es directa). null si está agotado. */
export function precioFinal(p: ProductoTienda): number | null {
  if (p.precio === null) return null;
  if (p.oferta?.precioOferta != null && p.oferta.llevando === 1) return p.oferta.precioOferta;
  return p.precio;
}

/** Cambio de precio que se muestra: nunca en agotados ni en productos sin precio. */
export function cambioVisible(p: ProductoTienda): CambioPrecio | null {
  return p.nivel === "agotado" || p.precio === null ? null : (p.cambioPrecio ?? null);
}

/** «8,5 %», sin signo: el sentido lo dan la flecha y el texto. */
export const porcentaje = (pct: number) => `${Math.abs(pct).toLocaleString("es-AR", { maximumFractionDigits: 1 })} %`;

/** «dd/mm» en hora argentina (igual en el servidor y en el navegador). */
export const diaMes = (iso: string) =>
  new Date(iso).toLocaleDateString("es-AR", { day: "2-digit", month: "2-digit", timeZone: "America/Argentina/Buenos_Aires" });

const tiene = (p: ProductoTienda, ...i: InsigniaTienda[]) => i.some((x) => p.insignias.includes(x));

export function cumple(p: ProductoTienda, f: Filtros, texto = indiceTexto(p)): boolean {
  if (f.rubro && p.rubroId !== f.rubro) return false;
  if (f.clasificacion && p.clasificacionId !== f.clasificacion) return false;
  if (f.conStock && p.nivel === "agotado") return false;
  if (f.min !== null || f.max !== null) {
    const precio = precioFinal(p);
    if (precio === null) return false;
    if (f.min !== null && precio < f.min) return false;
    if (f.max !== null && precio > f.max) return false;
  }
  switch (f.ver) {
    case "novedades":
      if (!tiene(p, "nuevo")) return false;
      break;
    case "reingresos":
      if (!tiene(p, "reingreso")) return false;
      break;
    case "ofertas":
      if (!tiene(p, "oferta", "descuento", "promo")) return false;
      break;
    case "destacados":
      if (!tiene(p, "destacado", "oferta")) return false;
      break;
    case "mas_buscados":
      if (!tiene(p, "mas_buscado")) return false;
      break;
    case "subieron":
      if (cambioVisible(p)?.sube !== true) return false;
      break;
    case "bajaron":
      if (cambioVisible(p)?.sube !== false) return false;
      break;
    default:
      break;
  }
  const palabras = normalizar(f.q).split(" ").filter(Boolean);
  return palabras.every((w) => texto.includes(w));
}

/** Texto donde se busca: nombre, marca, código y descripción. */
export function indiceTexto(p: ProductoTienda): string {
  return ` ${normalizar(`${p.nombre} ${p.marca ?? ""} ${p.codigo} ${p.descripcion ?? ""}`)}`;
}

/** Puntaje para «destacados primero»: los más buscados de la semana arriba de todo, después ofertas; agotados al final. */
export function peso(p: ProductoTienda): number {
  if (p.nivel === "agotado") return -1;
  let n = 0;
  // Más que la suma de todo lo demás: siempre van primero.
  if (tiene(p, "mas_buscado")) n += 1000;
  if (tiene(p, "oferta")) n += 50;
  if (tiene(p, "destacado")) n += 40;
  if (tiene(p, "descuento", "promo")) n += 30;
  if (tiene(p, "nuevo", "reingreso")) n += 20;
  if (p.fotos.length > 0) n += 2;
  return n;
}

/** Entre dos más buscados manda cuánto se buscaron, no sus otras insignias. */
const entreMasBuscados = (a: ProductoTienda, b: ProductoTienda) =>
  a.nivel !== "agotado" && b.nivel !== "agotado" && tiene(a, "mas_buscado") && tiene(b, "mas_buscado")
    ? b.popularidad - a.popularidad
    : 0;

export function ordenar(lista: ProductoTienda[], orden: Orden): ProductoTienda[] {
  const agotadoAlFinal = (a: ProductoTienda, b: ProductoTienda) =>
    Number(a.nivel === "agotado") - Number(b.nivel === "agotado");
  const porNombre = (a: ProductoTienda, b: ProductoTienda) => a.nombre.localeCompare(b.nombre, "es");
  const copia = [...lista];
  switch (orden) {
    case "precio_asc":
      return copia.sort((a, b) => agotadoAlFinal(a, b) || (precioFinal(a) ?? 0) - (precioFinal(b) ?? 0) || porNombre(a, b));
    case "precio_desc":
      return copia.sort((a, b) => agotadoAlFinal(a, b) || (precioFinal(b) ?? 0) - (precioFinal(a) ?? 0) || porNombre(a, b));
    case "nombre":
      return copia.sort(porNombre);
    case "nuevos":
      return copia.sort((a, b) => agotadoAlFinal(a, b) || b.creadoAt.localeCompare(a.creadoAt));
    case "cambio":
      // Los sin cambio tienen fecha vacía: quedan al final.
      return copia.sort(
        (a, b) => (cambioVisible(b)?.at ?? "").localeCompare(cambioVisible(a)?.at ?? "") || agotadoAlFinal(a, b) || porNombre(a, b),
      );
    default:
      return copia.sort((a, b) => entreMasBuscados(a, b) || peso(b) - peso(a) || b.popularidad - a.popularidad || porNombre(a, b));
  }
}

/** Productos que pasan los filtros, ya ordenados. */
export function aplicarFiltros(productos: ProductoTienda[], f: Filtros, indice?: Map<string, string>): ProductoTienda[] {
  return ordenar(
    productos.filter((p) => cumple(p, f, indice?.get(p.id) ?? indiceTexto(p))),
    f.orden,
  );
}

/** Cuántos hay en cada atajo (para mostrar al lado del chip). */
export function contarVistas(productos: ProductoTienda[]): Record<Vista, number> {
  const r = Object.fromEntries(VISTAS.map((v) => [v, 0])) as Record<Vista, number>;
  for (const p of productos) {
    for (const v of VISTAS) if (cumple(p, { ...FILTROS_VACIOS, ver: v }, "")) r[v] += 1;
  }
  return r;
}

export const pesos = (n: number) =>
  n.toLocaleString("es-AR", {
    style: "currency",
    currency: "ARS",
    minimumFractionDigits: Number.isInteger(n) ? 0 : 2,
    maximumFractionDigits: 2,
  });

/** Cantidad de stock (puede tener decimales: metros, kilos). */
export const cantidad = (n: number) => n.toLocaleString("es-AR", { maximumFractionDigits: 3 });

/** WhatsApp «3751-345909» → «5493751345909» (el de SELLARA ya viene así). */
export function numeroWhatsapp(texto: string | null | undefined): string | null {
  const d = (texto ?? "").replace(/\D/g, "");
  if (!d) return null;
  if (d.startsWith("549") && d.length === 13) return d;
  if (d.length === 10) return `549${d}`;
  return d.length >= 8 && d.length <= 15 ? d : null;
}

export function enlaceWhatsapp(numero: string, texto?: string | null): string {
  const t = texto?.trim();
  return `https://wa.me/${numero}${t ? `?text=${encodeURIComponent(t)}` : ""}`;
}

export function mensajeProducto(p: ProductoTienda, base?: string | null): string {
  const saludo = base?.trim() || "Hola, vi este producto en la tienda web y quería consultar.";
  return `${saludo}\n\n• ${p.nombre} (cód. ${p.codigo})`;
}
