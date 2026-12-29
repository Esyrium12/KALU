import { enlaceWhatsapp, mensajeProducto } from "@/lib/filtros";
import type { ProductoTienda, StockModo } from "@/lib/tipos";
import { Foto } from "./Foto";
import { IconoWhatsapp } from "./Iconos";
import { ListaInsignias } from "./Insignias";
import { Precio, Stock } from "./Precio";

export function Tarjeta({
  producto,
  stockModo,
  whatsapp,
  mensaje,
  alAbrir,
}: {
  producto: ProductoTienda;
  stockModo: StockModo;
  whatsapp: string | null;
  mensaje: string | null;
  alAbrir: (p: ProductoTienda) => void;
}) {
  const foto = producto.fotos[0];
  const agotado = producto.nivel === "agotado";
  const oferta = producto.insignias.includes("oferta");
  return (
    <article
      className={`group relative flex flex-col overflow-hidden rounded-2xl bg-white ring-1 transition-shadow hover:shadow-lg ${
        oferta ? "ring-oro ring-2" : "ring-borde"
      }`}
    >
      <button
        type="button"
        onClick={() => alAbrir(producto)}
        className="relative block aspect-square w-full bg-white text-left"
        aria-label={`Ver ${producto.nombre}`}
      >
        <Foto
          src={foto?.mini ?? foto?.url}
          alt={producto.nombre}
          className={`size-full object-contain p-3 transition-transform duration-300 group-hover:scale-[1.03] ${agotado ? "opacity-50 grayscale" : ""}`}
        />
        <div className="absolute top-2 left-2 right-2">
          <ListaInsignias producto={producto} />
        </div>
        {oferta ? (
          // eslint-disable-next-line @next/next/no-img-element -- Dieguito, imagen local chica
          <img
            src="/img/dieguito-mostrando.webp"
            alt=""
            aria-hidden
            className="pointer-events-none absolute -right-2 bottom-0 h-24 w-auto drop-shadow-md"
          />
        ) : null}
      </button>
      <div className="flex flex-1 flex-col gap-2 p-3">
        <div className="min-h-0 flex-1">
          {producto.marca ? <p className="text-gris text-[11px] font-bold uppercase tracking-wide">{producto.marca}</p> : null}
          <h3 className="line-clamp-2 text-sm break-words leading-snug font-bold">
            <button type="button" onClick={() => alAbrir(producto)} className="text-left hover:underline">
              {producto.nombre}
            </button>
          </h3>
        </div>
        <Precio producto={producto} />
        <div className="flex items-center justify-between gap-2">
          <Stock producto={producto} modo={stockModo} />
          {whatsapp ? (
            <a
              href={enlaceWhatsapp(whatsapp, mensajeProducto(producto, mensaje))}
              target="_blank"
              rel="noopener noreferrer"
              className="bg-whatsapp grid size-9 shrink-0 place-items-center rounded-full text-white transition-transform hover:scale-105"
              aria-label={`Consultar por WhatsApp: ${producto.nombre}`}
            >
              <IconoWhatsapp className="size-5" />
            </a>
          ) : null}
        </div>
      </div>
    </article>
  );
}
