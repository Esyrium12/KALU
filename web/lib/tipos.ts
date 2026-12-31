/** «consultar» (v0.67.0): la tienda pide consultar el stock de todos los productos. */
export type StockModo = "exacto" | "niveles" | "consultar";

/**
 * Lo que manda SELLARA en `/api/tienda/<slug>` (copia de `src/domain/tienda/tienda.ts` de SELLARA, v0.63.0).
 * Si SELLARA agrega campos, esta web los ignora hasta que se sumen acá.
 */

export type InsigniaTienda =
  | "agotado"
  | "oferta"
  | "descuento"
  | "promo"
  | "nuevo"
  | "reingreso"
  | "destacado"
  | "mas_buscado"
  | "poco_stock";

export type NivelStock = "agotado" | "poco" | "hay";

export interface OfertaTienda {
  texto: string;
  precioOferta: number | null;
  llevando: number;
}

/** Cambio del precio de lista en la ventana que configura el comercio (v0.87.0). Nunca trae costos. */
export interface CambioPrecio {
  anterior: number;
  /** Porcentaje con 1 decimal (positivo o negativo). */
  pct: number;
  sube: boolean;
  /** ISO del último cambio de precio. */
  at: string;
}

export interface ProductoTienda {
  id: string;
  codigo: string;
  nombre: string;
  descripcion: string | null;
  marca: string | null;
  unidad: string;
  rubroId: string | null;
  clasificacionId: string | null;
  precio: number | null;
  /** v0.87.0: opcional mientras la API no lo mande. */
  cambioPrecio?: CambioPrecio | null;
  oferta: OfertaTienda | null;
  nivel: NivelStock;
  stock: number | null;
  /** v0.64.0: el comercio pide consultar el stock (no hay cantidad ni «agotado»). */
  consultarStock?: boolean;
  /** Otras formas de venta con su precio («Caño 4 m», «Caja x100»). */
  formas?: { nombre: string; precio: number }[];
  stockPorDeposito?: { deposito: string; cantidad: number }[];
  fotos: { url: string; mini: string | null }[];
  insignias: InsigniaTienda[];
  creadoAt: string;
  reingresoAt: string | null;
  popularidad: number;
}

export interface GrupoTienda {
  id: string;
  nombre: string;
  cantidad: number;
}

export interface EventoTienda {
  id: string;
  tipo: "evento" | "oferta" | "promo" | "aviso";
  titulo: string;
  descripcion: string | null;
  desde: string | null;
  hasta: string | null;
  imagenUrl: string | null;
}

export interface TematicaTienda {
  id: string;
  grupo: string;
  saludo: string;
}

export interface Tienda {
  comercio: string;
  slug: string;
  logo: string | null;
  whatsapp: string | null;
  mensaje: string | null;
  asistente: boolean;
  diasNovedad: number;
  stockModo: StockModo;
  /** v0.64.0: de SELLARA → Tienda web y Mi comercio. */
  direccion?: string | null;
  horario?: string | null;
  asistenteNombre?: string | null;
  redes?: Partial<Record<"instagram" | "facebook" | "tiktok", string>>;
  /** SELLARA ofrece novedades por correo (v0.66.0). */
  suscripcion?: boolean;
  /** v0.87.0: el comercio publica la lista de precios completa (`/lista`). */
  listaPrecios?: boolean;
  /** v0.87.0: días que abarca el cambio de precio; null = el comercio no muestra cambios. */
  diasCambioPrecio?: number | null;
  /** v0.94.0: temática de hoy (fiesta, estación, feriado); null o ausente = web normal. */
  tematica?: TematicaTienda | null;
  version: string;
  actualizado: string;
  rubros: GrupoTienda[];
  clasificaciones: GrupoTienda[];
  eventos: EventoTienda[];
  productos: ProductoTienda[];
}

export interface RespuestaAsistente {
  texto: string;
  productos: string[];
  sinIA: boolean;
}
