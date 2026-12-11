import type { EventoTienda } from "@/lib/tipos";

const ESTILO: Record<EventoTienda["tipo"], { etiqueta: string; clase: string }> = {
  oferta: { etiqueta: "Oferta", clase: "bg-oro text-oscuro" },
  promo: { etiqueta: "Promo", clase: "bg-naranja text-white" },
  evento: { etiqueta: "Evento", clase: "bg-oscuro text-oro" },
  aviso: { etiqueta: "Aviso", clase: "bg-white text-oscuro ring-1 ring-borde" },
};

const fecha = (iso: string) =>
  new Date(`${iso}T12:00:00-03:00`).toLocaleDateString("es-AR", { day: "numeric", month: "short" });

/** Ofertas, promos, eventos y avisos cargados en SELLARA → Tienda web. */
export function Eventos({ eventos }: { eventos: EventoTienda[] }) {
  if (eventos.length === 0) return null;
  return (
    <section aria-label="Ofertas, promos y eventos" className="mx-auto max-w-7xl px-4">
      <div className="-mx-4 flex snap-x gap-3 overflow-x-auto px-4 pb-2">
        {eventos.map((e) => (
          <article
            key={e.id}
            className="flex w-[min(22rem,85vw)] shrink-0 snap-start overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-borde"
          >
            {e.imagenUrl ? (
              // eslint-disable-next-line @next/next/no-img-element -- imagen del evento (https, cargada en SELLARA)
              <img src={e.imagenUrl} alt="" className="w-28 shrink-0 object-cover" loading="lazy" />
            ) : null}
            <div className="space-y-1.5 p-4">
              <span className={`inline-block rounded-full px-2 py-0.5 text-[11px] font-extrabold uppercase ${ESTILO[e.tipo].clase}`}>
                {ESTILO[e.tipo].etiqueta}
              </span>
              <h3 className="leading-snug font-extrabold">{e.titulo}</h3>
              {e.descripcion ? <p className="text-gris line-clamp-3 text-sm">{e.descripcion}</p> : null}
              {e.desde || e.hasta ? (
                <p className="text-naranja text-xs font-bold">
                  {e.desde && e.hasta ? `Del ${fecha(e.desde)} al ${fecha(e.hasta)}` : e.hasta ? `Hasta el ${fecha(e.hasta)}` : `Desde el ${fecha(e.desde!)}`}
                </p>
              ) : null}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
