"use client";

import Link from "next/link";
import { memo, useEffect, useRef, useState } from "react";
import { cambioVisible, pesos, precioFinal } from "@/lib/filtros";
import type { ColumnaOrden, OrdenLista } from "@/lib/lista";
import type { ProductoTienda } from "@/lib/tipos";
import { Cambio } from "./Cambio";
import { Foto } from "./Foto";

const POR_TANDA = 100;
const CELDA = "border-borde border-r border-b px-1.5 py-1.5 md:px-2 align-middle";

const COLUMNAS: { id: ColumnaOrden | "foto"; texto: string; clase: string }[] = [
  { id: "foto", texto: "Foto", clase: "w-14 md:w-16" },
  { id: "codigo", texto: "Código", clase: "w-16 md:w-28" },
  { id: "nombre", texto: "Producto", clase: "" },
  { id: "rubro", texto: "Rubro", clase: "hidden w-40 lg:table-cell" },
  { id: "unidad", texto: "Unidad", clase: "hidden w-24 lg:table-cell" },
  { id: "precio", texto: "Precio", clase: "w-[6.75rem] md:w-36" },
  { id: "cambio", texto: "Cambio", clase: "hidden w-44 md:table-cell" },
];
const aDerecha = (id: string) => id === "precio" || id === "cambio";

/** Planilla con encabezado fijo. Carga por tandas al acercarse al final, para ~2.000 productos. */
export function TablaPrecios({
  filas,
  rubros,
  orden,
  alOrdenar,
}: {
  filas: ProductoTienda[];
  rubros: Map<string, string>;
  orden: OrdenLista;
  alOrdenar: (c: ColumnaOrden) => void;
}) {
  const [cantidad, setCantidad] = useState(POR_TANDA);
  const fin = useRef<HTMLDivElement>(null);
  const faltan = filas.length - cantidad;

  useEffect(() => {
    const el = fin.current;
    if (!el) return;
    const obs = new IntersectionObserver(([e]) => e?.isIntersecting && setCantidad((n) => n + POR_TANDA), { rootMargin: "800px" });
    obs.observe(el);
    return () => obs.disconnect();
  }, [cantidad, faltan]);

  if (filas.length === 0) {
    return <p className="text-gris ring-borde rounded-xl bg-white px-6 py-12 text-center text-sm font-semibold ring-1">No hay productos con esos filtros.</p>;
  }
  return (
    <>
      <table className="border-borde w-full table-fixed border-separate border-spacing-0 border-t border-l bg-white text-sm">
        <caption className="sr-only">Lista de precios. Tocá el encabezado de una columna para ordenar.</caption>
        <thead>
          <tr>
            {COLUMNAS.map((c) => {
              const activa = orden.columna === c.id;
              return (
                <th
                  key={c.id}
                  scope="col"
                  aria-sort={activa ? (orden.asc ? "ascending" : "descending") : undefined}
                  className={`${c.clase} bg-oscuro border-oscuro-profundo sticky top-0 z-10 border-r border-b p-0 text-xs font-extrabold text-white`}
                >
                  {c.id === "foto" ? (
                    <span className="sr-only">{c.texto}</span>
                  ) : (
                    <button
                      type="button"
                      onClick={() => alOrdenar(c.id as ColumnaOrden)}
                      className={`hover:bg-oscuro-profundo flex min-h-11 w-full items-center gap-1 px-1.5 md:px-2 ${aDerecha(c.id) ? "justify-end" : ""}`}
                    >
                      {c.texto}
                      <span aria-hidden className={activa ? "text-oro" : "text-white/40"}>
                        {activa ? (orden.asc ? "↑" : "↓") : "↕"}
                      </span>
                    </button>
                  )}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {filas.slice(0, cantidad).map((p) => (
            <Fila key={p.id} producto={p} rubro={p.rubroId ? (rubros.get(p.rubroId) ?? "") : ""} />
          ))}
        </tbody>
      </table>
      {faltan > 0 ? (
        <div ref={fin} className="py-6 text-center">
          <button
            type="button"
            onClick={() => setCantidad((n) => n + POR_TANDA)}
            className="bg-oscuro rounded-full px-6 py-3 text-sm font-extrabold text-white"
          >
            Ver más ({faltan.toLocaleString("es-AR")})
          </button>
        </div>
      ) : null}
    </>
  );
}

const Fila = memo(function Fila({ producto: p, rubro }: { producto: ProductoTienda; rubro: string }) {
  const foto = p.fotos[0];
  const cambio = cambioVisible(p);
  const href = `/?p=${encodeURIComponent(p.id)}`;
  return (
    <tr className="even:bg-fondo/60 hover:bg-naranja-suave">
      <td className={`${CELDA} !px-1`}>
        <Link href={href} prefetch={false} tabIndex={-1} aria-hidden className="mx-auto block size-11 md:size-12 overflow-hidden rounded bg-white text-center text-[10px] leading-none">
          <Foto src={foto?.mini ?? foto?.url} alt="" className="size-11 object-contain md:size-12" />
        </Link>
      </td>
      <td className={`${CELDA} text-xs font-semibold break-all tabular-nums`}>{p.codigo}</td>
      <td className={CELDA}>
        <Link href={href} prefetch={false} className="flex min-h-11 flex-col justify-center leading-snug font-bold hover:underline">
          <span className="line-clamp-3 break-words md:line-clamp-2">{p.nombre}</span>
          {p.marca ? <span className="text-gris truncate text-[11px] font-semibold uppercase">{p.marca}</span> : null}
        </Link>
      </td>
      <td className={`${CELDA} hidden truncate capitalize lg:table-cell`}>{rubro}</td>
      <td className={`${CELDA} hidden truncate lg:table-cell`}>{p.unidad}</td>
      <td className={`${CELDA} text-right text-[13px] break-words tabular-nums md:text-sm`}>
        <CeldaPrecio producto={p} />
        {cambio ? (
          <span className="flex justify-end md:hidden">
            <Cambio cambio={cambio} />
          </span>
        ) : null}
      </td>
      <td className={`${CELDA} hidden text-right tabular-nums md:table-cell`}>
        {cambio ? (
          <>
            <Cambio cambio={cambio} />
            <span className="text-gris block text-xs" aria-hidden>
              antes {pesos(cambio.anterior)}
            </span>
          </>
        ) : null}
      </td>
    </tr>
  );
});

function CeldaPrecio({ producto: p }: { producto: ProductoTienda }) {
  if (p.nivel === "agotado") return <span className="text-gris font-bold">Agotado</span>;
  const final = precioFinal(p);
  if (p.precio === null || final === null) return <span className="text-naranja text-xs font-bold">Consultar precio</span>;
  return (
    <>
      {final < p.precio ? <span className="text-gris block text-xs line-through">{pesos(p.precio)}</span> : null}
      <span className={`font-extrabold ${final < p.precio ? "text-naranja" : ""}`}>{pesos(final)}</span>
    </>
  );
}
