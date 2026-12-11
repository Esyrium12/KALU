import { API_TIENDA } from "./config";
import type { Tienda } from "./tipos";

/** Catálogo desde SELLARA para el primer render (servidor). null si SELLARA no responde o la tienda no está publicada. */
export async function cargarTienda(): Promise<Tienda | null> {
  try {
    const r = await fetch(API_TIENDA, { next: { revalidate: 30 }, signal: AbortSignal.timeout(8000) });
    if (!r.ok) return null;
    return (await r.json()) as Tienda;
  } catch {
    return null;
  }
}
