"use client";

import { useRef } from "react";
import type { EventoTienda } from "@/lib/tipos";
import { IconoCerrar } from "./Iconos";

const ESTILO: Record<EventoTienda["tipo"], { etiqueta: string; clase: string }> = {
  oferta: { etiqueta: "Oferta", clase: "bg-oro text-oscuro" },
  promo: { etiqueta: "Promo", clase: "bg-naranja text-white" },
  evento: { etiqueta: "Evento", clase: "bg-oscuro text-oro" },
  aviso: { etiqueta: "Aviso", clase: "bg-white text-oscuro ring-1 ring-borde" },
};

const fecha = (iso: string) =>
  new Date(`${iso}T12:00:00-03:00`).toLocaleDateString("es-AR", { day: "numeric", month: "short" });

function Vigencia({ e }: { e: EventoTienda }) {
  if (!e.desde && !e.hasta) return null;
  return (
    <p className="text-naranja text-xs font-bold">
      {e.desde && e.hasta ? `Del ${fecha(e.desde)} al ${fecha(e.hasta)}` : e.hasta ? `Hasta el ${fecha(e.hasta)}` : `Desde el ${fecha(e.desde!)}`}
    </p>
  );
}

/** Un evento con todo su texto (sin cortar). */
function Tarjeta({ e }: { e: EventoTienda }) {
  return (
    <article className="flex overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-borde">
      {e.imagenUrl ? (
        // eslint-disable-next-line @next/next/no-img-element -- imagen del evento (https, cargada en SELLARA)
        <img src={e.imagenUrl} alt="" className="w-28 shrink-0 object-cover" loading="lazy" />
      ) : null}
      <div className="min-w-0 space-y-1.5 p-4">
        <span className={`inline-block rounded-full px-2 py-0.5 text-[11px] font-extrabold uppercase ${ESTILO[e.tipo].clase}`}>
          {ESTILO[e.tipo].etiqueta}
        </span>
        <h3 className="leading-snug font-extrabold text-balance">{e.titulo}</h3>
        {e.descripcion ? <p className="text-gris text-sm break-words whitespace-pre-line">{e.descripcion}</p> : null}
        <Vigencia e={e} />
      </div>
    </article>
  );
}

/**
 * Ofertas, promos, eventos y avisos cargados en SELLARA → Tienda web. Uno solo: entero en la página. Más de uno: el
 * primero entero y un botón que abre una ventana con todos.
 */
export function Eventos({ eventos }: { eventos: EventoTienda[] }) {
  const ventana = useRef<HTMLDialogElement>(null);
  if (eventos.length === 0) return null;
  const [primero] = eventos;
  const varios = eventos.length > 1;
  return (
    <section aria-label="Ofertas, promos y eventos" className="mx-auto max-w-7xl space-y-2 px-4 pt-4">
      <div className="max-w-2xl">
        <Tarjeta e={primero!} />
      </div>
      {varios ? (
        <>
          <button
            type="button"
            onClick={() => ventana.current?.showModal()}
            className="bg-oscuro inline-flex items-center gap-2 rounded-full px-4 py-2.5 text-sm font-extrabold text-white shadow-sm hover:brightness-125"
          >
            <span className="bg-naranja grid size-6 place-items-center rounded-full text-xs">{eventos.length}</span>
            Ver todos los avisos, ofertas y eventos
          </button>
          <dialog
            ref={ventana}
            onClick={(ev) => ev.target === ventana.current && ventana.current?.close()}
            className="m-auto max-h-[85dvh] w-[min(36rem,calc(100vw-2rem))] overflow-hidden rounded-3xl bg-fondo p-0 shadow-2xl"
            aria-label="Avisos, ofertas y eventos"
          >
            <div className="flex max-h-[85dvh] flex-col">
              <header className="bg-oscuro flex items-center justify-between gap-3 px-5 py-4 text-white">
                <p className="text-lg font-extrabold">Avisos, ofertas y eventos</p>
                <button type="button" onClick={() => ventana.current?.close()} aria-label="Cerrar" className="rounded-full p-1.5 hover:bg-white/10">
                  <IconoCerrar />
                </button>
              </header>
              <div className="space-y-3 overflow-y-auto p-4">
                {eventos.map((e) => (
                  <Tarjeta key={e.id} e={e} />
                ))}
              </div>
            </div>
          </dialog>
        </>
      ) : null}
    </section>
  );
}
