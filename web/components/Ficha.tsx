"use client";

import { useEffect, useRef, useState } from "react";
import { API_TIENDA } from "@/lib/config";
import { useConsentimiento } from "@/lib/consentimiento";
import { enlaceWhatsapp, mensajeProducto, normalizar } from "@/lib/filtros";
import type { GrupoTienda, ProductoTienda, StockModo } from "@/lib/tipos";
import { Foto } from "./Foto";
import { IconoCerrar, IconoWhatsapp } from "./Iconos";
import { Insignia } from "./Insignias";
import { FormasDeVenta, Precio, Stock } from "./Precio";

/** Ficha del producto (diálogo). Con permiso de estadísticas, suma una vista en SELLARA para «más buscado». */
export function Ficha({
  producto,
  grupos,
  stockModo,
  whatsapp,
  mensaje,
  alCerrar,
}: {
  producto: ProductoTienda | null;
  grupos: Map<string, GrupoTienda>;
  stockModo: StockModo;
  whatsapp: string | null;
  mensaje: string | null;
  alCerrar: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const estadisticas = useConsentimiento()?.estadisticas === true;
  const contada = useRef<string | null>(null);

  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (producto) {
      if (!d.open) d.showModal();
    } else {
      contada.current = null;
      if (d.open) d.close();
    }
  }, [producto]);

  useEffect(() => {
    if (!producto || !estadisticas || contada.current === producto.id) return;
    contada.current = producto.id;
    void fetch(`${API_TIENDA}/vista`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ productoId: producto.id }),
      keepalive: true,
    }).catch(() => undefined);
  }, [producto, estadisticas]);

  const p = producto;
  const rubro = p?.rubroId ? grupos.get(p.rubroId)?.nombre : null;
  const categoria = p?.clasificacionId ? grupos.get(p.clasificacionId)?.nombre : null;

  return (
    <dialog
      ref={ref}
      onClose={alCerrar}
      onClick={(e) => e.target === ref.current && alCerrar()}
      className="m-auto w-[min(56rem,calc(100%-1.5rem))] max-h-[calc(100dvh-1.5rem)] overflow-y-auto rounded-3xl bg-white p-0 shadow-2xl"
      aria-labelledby="ficha-titulo"
    >
      {p ? (
        <div className="grid gap-0 md:grid-cols-2">
          <Galeria key={p.id} producto={p} />
          <div className="flex flex-col gap-4 p-5 md:p-6">
            <div className="flex items-start justify-between gap-3">
              <div className="space-y-1">
                <p className="text-gris text-xs font-bold uppercase tracking-wide">
                  {[rubro, categoria].filter(Boolean).join(" · ")}
                </p>
                <h2 id="ficha-titulo" className="text-xl leading-tight font-extrabold">
                  {p.nombre}
                </h2>
                <p className="text-gris text-xs">
                  Cód. {p.codigo}
                  {p.marca ? ` · ${p.marca}` : ""}
                </p>
              </div>
              <button type="button" onClick={alCerrar} className="hover:bg-fondo rounded-full p-2" aria-label="Cerrar">
                <IconoCerrar />
              </button>
            </div>
            {p.insignias.length ? (
              <div className="flex flex-wrap gap-1.5">
                {p.insignias.map((i) => (
                  <Insignia key={i} tipo={i} producto={p} />
                ))}
              </div>
            ) : null}
            <Precio producto={p} grande />
            <FormasDeVenta producto={p} />
            <Stock producto={p} modo={stockModo} />
            {p.descripcion && normalizar(p.descripcion) !== normalizar(p.nombre) ? <p className="text-sm leading-relaxed whitespace-pre-line">{p.descripcion}</p> : null}
            {whatsapp ? (
              <a
                href={enlaceWhatsapp(whatsapp, mensajeProducto(p, mensaje))}
                target="_blank"
                rel="noopener noreferrer"
                className="bg-whatsapp mt-auto inline-flex items-center justify-center gap-2 rounded-full px-5 py-3 font-extrabold text-white transition-transform hover:scale-[1.02]"
              >
                <IconoWhatsapp /> {p.nivel === "agotado" ? "Avisame cuando entre" : "Consultar por WhatsApp"}
              </a>
            ) : null}
          </div>
        </div>
      ) : null}
    </dialog>
  );
}

function Galeria({ producto: p }: { producto: ProductoTienda }) {
  const [foto, setFoto] = useState(0);
  const fotos = p.fotos;
  const actual = fotos[foto] ?? fotos[0];
  return (
          <div className="bg-white p-4 md:p-6">
            <div className="relative aspect-square overflow-hidden rounded-2xl bg-white ring-1 ring-borde">
              <Foto key={actual?.url ?? "sin"} src={actual?.url} alt={p.nombre} className="size-full object-contain p-4" />
              {p.insignias.includes("oferta") ? (
                // eslint-disable-next-line @next/next/no-img-element -- Dieguito
                <img src="/img/dieguito-cta.webp" alt="" aria-hidden className="pointer-events-none absolute right-0 bottom-0 h-40 w-auto" />
              ) : null}
            </div>
            {fotos.length > 1 ? (
              <div className="mt-3 flex gap-2 overflow-x-auto">
                {fotos.map((f, i) => (
                  <button
                    key={f.url}
                    type="button"
                    onClick={() => setFoto(i)}
                    className={`size-16 shrink-0 overflow-hidden rounded-lg bg-white ring-2 ${i === foto ? "ring-naranja" : "ring-borde"}`}
                    aria-label={`Foto ${i + 1}`}
                  >
                    <Foto src={f.mini ?? f.url} alt="" className="size-full object-contain p-1" />
                  </button>
                ))}
              </div>
            ) : null}
          </div>
  );
}
