import type { InsigniaTienda, ProductoTienda } from "@/lib/tipos";
import { IconoEstrella, IconoFlecha, IconoFuego } from "./Iconos";

/** Insignias de la tarjeta. La oferta lleva a Dieguito; el descuento, el %. */
export function Insignia({ tipo, producto }: { tipo: InsigniaTienda; producto: ProductoTienda }) {
  const base = "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-extrabold uppercase tracking-wide shadow-sm";
  switch (tipo) {
    case "oferta":
      return (
        <span className={`${base} bg-oro text-oscuro pl-0.5`}>
          {/* eslint-disable-next-line @next/next/no-img-element -- imagen local chica */}
          <img src="/img/dieguito-cara.webp" alt="" width={20} height={20} className="size-5 rounded-full bg-white object-cover" />
          Oferta
        </span>
      );
    case "descuento":
      return <span className={`${base} bg-naranja text-white`}>{producto.oferta?.texto.replace(/\s/g, "") ?? "%"}</span>;
    case "promo":
      return <span className={`${base} bg-naranja text-white normal-case`}>{producto.oferta?.texto ?? "Promo"}</span>;
    case "nuevo":
      return <span className={`${base} bg-oscuro text-oro`}>Nuevo</span>;
    case "reingreso":
      return (
        <span className={`${base} bg-white text-oscuro ring-1 ring-oscuro/15`}>
          <IconoFlecha className="size-3" /> Reingreso
        </span>
      );
    case "destacado":
      return (
        <span className={`${base} bg-oscuro text-white`}>
          <IconoEstrella className="text-oro size-3" /> Destacado
        </span>
      );
    case "mas_buscado":
      return (
        <span className={`${base} bg-white text-naranja ring-1 ring-naranja/30`}>
          <IconoFuego className="size-3" /> Más buscado
        </span>
      );
    case "poco_stock":
      return <span className={`${base} bg-rojo/10 text-rojo`}>¡Últimas!</span>;
    case "agotado":
      return <span className={`${base} bg-gris text-white`}>Agotado</span>;
    default:
      return null;
  }
}

export function ListaInsignias({ producto, max = 3 }: { producto: ProductoTienda; max?: number }) {
  if (producto.insignias.length === 0) return null;
  return (
    <div className="flex flex-wrap gap-1">
      {producto.insignias.slice(0, max).map((i) => (
        <Insignia key={i} tipo={i} producto={producto} />
      ))}
    </div>
  );
}
