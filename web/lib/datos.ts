import { API_TIENDA } from "./config";
import type { Tienda } from "./tipos";

/**
 * Catálogo desde SELLARA para el primer render (servidor). null si SELLARA no responde o la tienda no está publicada.
 * Sin la caché de datos de Next: no guarda respuestas de más de 2 MB y, al pasarse el catálogo, servía para siempre la
 * última copia que había entrado. Las repeticiones ya las frena la CDN de SELLARA (15 s).
 */
export async function cargarTienda(): Promise<Tienda | null> {
  try {
    const r = await fetch(API_TIENDA, { cache: "no-store", signal: AbortSignal.timeout(8000) });
    if (!r.ok) return null;
    return (await r.json()) as Tienda;
  } catch {
    return null;
  }
}
