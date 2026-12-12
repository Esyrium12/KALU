"use client";

import { useEffect, useState } from "react";
import { API_TIENDA } from "@/lib/config";
import type { ProductoTienda, StockModo } from "@/lib/tipos";
import { Tarjeta } from "./Tarjeta";

interface Sugerencias {
  productos: string[];
  terminos: string[];
}

/**
 * «Te puede servir»: cuando la búsqueda exacta encuentra poco («mecha pared»), SELLARA busca con medidas, sinónimos de
 * ferretería y, si hace falta, la IA del comercio, y devuelve productos parecidos y palabras para probar.
 */
export function useSugerencias(q: string, activo: boolean): Sugerencias | null {
  const [datos, setDatos] = useState<{ q: string; s: Sugerencias } | null>(null);
  const consulta = q.trim();
  useEffect(() => {
    if (!activo || consulta.length < 3) return;
    const ctrl = new AbortController();
    const t = setTimeout(async () => {
      try {
        const r = await fetch(`${API_TIENDA}/sugerir`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ q: consulta.slice(0, 80) }),
          signal: ctrl.signal,
        });
        if (!r.ok) return;
        const s = (await r.json()) as Sugerencias;
        setDatos({ q: consulta, s });
      } catch {
        // Sin sugerencias: queda el aviso de «no encontramos».
      }
    }, 600);
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [consulta, activo]);
  return activo && datos?.q === consulta ? datos.s : null;
}

export function BloqueSugerencias({
  sugerencias,
  porId,
  excluir,
  stockModo,
  whatsapp,
  mensaje,
  alAbrir,
  alBuscar,
}: {
  sugerencias: Sugerencias;
  porId: ReadonlyMap<string, ProductoTienda>;
  excluir: ReadonlySet<string>;
  stockModo: StockModo;
  whatsapp: string | null;
  mensaje: string | null;
  alAbrir: (p: ProductoTienda) => void;
  alBuscar: (q: string) => void;
}) {
  const productos = sugerencias.productos.flatMap((id) => {
    const p = porId.get(id);
    return p && !excluir.has(id) ? [p] : [];
  });
  if (productos.length === 0 && sugerencias.terminos.length === 0) return null;
  return (
    <section className="mt-6 space-y-3" aria-label="Te puede servir">
      {sugerencias.terminos.length ? (
        <div className="flex flex-wrap items-center gap-2 text-sm">
          <span className="text-gris font-semibold">¿Buscabas…?</span>
          {sugerencias.terminos.map((t) => (
            <button
              key={t}
              type="button"
              onClick={() => alBuscar(t)}
              className="ring-borde rounded-full bg-white px-3 py-1 font-bold ring-1 hover:ring-2"
            >
              {t}
            </button>
          ))}
        </div>
      ) : null}
      {productos.length ? (
        <>
          <h2 className="text-lg font-extrabold">Te puede servir</h2>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4 xl:grid-cols-4">
            {productos.map((p) => (
              <Tarjeta
                key={p.id}
                producto={p}
                stockModo={stockModo}
                whatsapp={whatsapp}
                mensaje={mensaje}
                alAbrir={alAbrir}
              />
            ))}
          </div>
        </>
      ) : null}
    </section>
  );
}
