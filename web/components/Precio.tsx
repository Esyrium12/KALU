import { cantidad, pesos, precioFinal } from "@/lib/filtros";
import type { ProductoTienda, StockModo } from "@/lib/tipos";

/** Precio de la tarjeta y la ficha. Agotado: sin precio. */
export function Precio({ producto, grande = false }: { producto: ProductoTienda; grande?: boolean }) {
  if (producto.nivel === "agotado") {
    return <p className={`text-gris font-bold ${grande ? "text-xl" : "text-base"}`}>Agotado</p>;
  }
  if (producto.precio === null) {
    // Con stock pero sin precio cargado en SELLARA: se consulta.
    return <p className={`text-naranja font-bold ${grande ? "text-xl" : "text-base"}`}>Consultar precio</p>;
  }
  const final = precioFinal(producto) ?? producto.precio;
  const conDescuento = final < producto.precio;
  const tam = grande ? "text-3xl" : "text-xl";
  return (
    <div className="space-y-0.5">
      {conDescuento ? <p className="text-gris text-xs line-through">{pesos(producto.precio)}</p> : null}
      <p className={`${tam} font-black tracking-tight ${conDescuento ? "text-naranja" : "text-oscuro"}`}>
        {pesos(final)}
        <span className="text-gris ml-1 text-xs font-semibold">/ {producto.unidad}</span>
      </p>
      {producto.oferta && producto.oferta.llevando > 1 && producto.oferta.precioOferta !== null ? (
        <p className="text-naranja text-xs font-bold">
          {producto.oferta.texto}: {pesos(producto.oferta.precioOferta)} c/u
        </p>
      ) : null}
    </div>
  );
}

export function Stock({ producto, modo }: { producto: ProductoTienda; modo: StockModo }) {
  if (producto.consultarStock) {
    return (
      <p className="text-naranja flex items-center gap-1.5 text-xs font-bold">
        <span className="size-2 rounded-full bg-current" aria-hidden />
        Consultar stock
      </p>
    );
  }
  if (producto.nivel === "agotado") return <p className="text-gris text-xs font-semibold">Sin stock por ahora</p>;
  const color = producto.nivel === "poco" ? "text-rojo" : "text-verde";
  const texto =
    modo === "exacto" && producto.stock !== null
      ? producto.nivel === "poco"
        ? `Quedan ${cantidad(producto.stock)}`
        : `Stock: ${cantidad(producto.stock)}`
      : producto.nivel === "poco"
        ? "Quedan pocas"
        : "Hay stock";
  return (
    <p className={`${color} flex items-center gap-1.5 text-xs font-bold`}>
      <span className="size-2 rounded-full bg-current" aria-hidden />
      {texto}
    </p>
  );
}

/** Todas las formas de venta con su precio (por metro, caño completo, caja…). */
export function FormasDeVenta({ producto }: { producto: ProductoTienda }) {
  const formas = producto.formas ?? [];
  if (formas.length === 0) return null;
  return (
    <div className="rounded-xl border border-neutral-200 p-3">
      <p className="mb-1.5 text-xs font-bold tracking-wide text-neutral-500 uppercase">Formas de venta</p>
      <ul className="divide-y divide-neutral-100 text-sm">
        {formas.map((f) => (
          <li key={f.nombre} className="flex items-baseline justify-between gap-3 py-1.5">
            <span>{f.nombre}</span>
            <span className="font-extrabold tabular-nums">{pesos(f.precio)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
