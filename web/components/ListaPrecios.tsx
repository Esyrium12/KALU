"use client";

import Link from "next/link";
import { useDeferredValue, useMemo, useState } from "react";
import { MARCA } from "@/lib/config";
import { indiceTexto } from "@/lib/filtros";
import { filtrarLista, ordenarLista, siguienteOrden, type CambioLista, type OrdenLista } from "@/lib/lista";
import type { Tienda } from "@/lib/tipos";
import { tematicaVisible } from "@/lib/tematicas";
import { useTiendaEnVivo } from "@/lib/useTiendaEnVivo";
import { IconoBuscar } from "./Iconos";
import { PieLegal } from "./PaginaLegal";
import { TablaPrecios } from "./TablaPrecios";
import { Guirnalda, SaludoTematica } from "./Tematica";

const CAMBIOS: { valor: CambioLista; texto: string }[] = [
  { valor: "todos", texto: "Todos" },
  { valor: "subieron", texto: "Subieron" },
  { valor: "bajaron", texto: "Bajaron" },
];
const ORDENES_CELULAR: { texto: string; orden: OrdenLista }[] = [
  { texto: "Producto (A-Z)", orden: { columna: "nombre", asc: true } },
  { texto: "Producto (Z-A)", orden: { columna: "nombre", asc: false } },
  { texto: "Código", orden: { columna: "codigo", asc: true } },
  { texto: "Menor precio", orden: { columna: "precio", asc: true } },
  { texto: "Mayor precio", orden: { columna: "precio", asc: false } },
  { texto: "Mayor suba", orden: { columna: "cambio", asc: false } },
  { texto: "Mayor baja", orden: { columna: "cambio", asc: true } },
];
const clave = (o: OrdenLista) => `${o.columna}-${o.asc}`;
const CAMPO = "border-borde h-11 rounded-lg border bg-white px-3 text-base font-semibold sm:text-sm";

/** Lista de precios completa, tipo planilla, en vivo. Solo si el comercio la activó en SELLARA. */
export function ListaPrecios({ inicial }: { inicial: Tienda | null }) {
  const { tienda } = useTiendaEnVivo(inicial);
  const activa = tienda?.listaPrecios === true;
  const tematica = tematicaVisible(tienda?.tematica, null);
  return (
    <div className="flex min-h-dvh flex-col">
      <header className="bg-oscuro text-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-4 py-3">
          <Link href="/" className="flex min-h-11 items-center gap-2 font-black">
            {/* eslint-disable-next-line @next/next/no-img-element -- logo local */}
            <img src="/img/logo.webp" alt="" width={36} height={36} className="size-9 rounded-full bg-white object-contain" />
            <span>{MARCA.brand_name}</span>
          </Link>
          <Link href="/" className="flex min-h-11 items-center text-sm font-bold underline-offset-4 hover:underline">
            ← Volver a la tienda
          </Link>
        </div>
        {tematica ? (
          <div className={`relative flex justify-center px-4 pb-4 ${tematica.motivos.length ? "pt-18" : "pt-1"}`}>
            <Guirnalda tematica={tematica} />
            <SaludoTematica tematica={tematica} />
          </div>
        ) : null}
      </header>
      <main className="mx-auto w-full max-w-7xl flex-1 px-2 py-6 sm:px-4">
        {activa ? <Planilla tienda={tienda} /> : <NoDisponible />}
      </main>
      <PieLegal ancho="max-w-7xl" />
    </div>
  );
}

function NoDisponible() {
  return (
    <div className="mx-auto flex max-w-md flex-col items-center gap-4 py-16 text-center">
      <h1 className="text-2xl font-black text-balance">La lista de precios no está disponible</h1>
      <p className="text-gris text-sm">En la tienda podés buscar cualquier producto y ver su precio, o consultarnos.</p>
      <Link href="/" className="bg-oscuro rounded-full px-6 py-3 text-sm font-extrabold text-white">
        Ir a la tienda
      </Link>
    </div>
  );
}

function Planilla({ tienda }: { tienda: Tienda }) {
  const [q, setQ] = useState("");
  const [rubro, setRubro] = useState<string | null>(null);
  const [cambio, setCambio] = useState<CambioLista>("todos");
  const [orden, setOrden] = useState<OrdenLista>({ columna: "nombre", asc: true });
  const busqueda = useDeferredValue(q);

  const indice = useMemo(() => new Map(tienda.productos.map((p) => [p.id, indiceTexto(p)])), [tienda]);
  const rubros = useMemo(() => new Map(tienda.rubros.map((r) => [r.id, r.nombre])), [tienda]);
  const filas = useMemo(
    () => ordenarLista(filtrarLista(tienda.productos, { q: busqueda, rubro, cambio }, indice), orden, rubros),
    [tienda, busqueda, rubro, cambio, orden, rubros, indice],
  );
  const dias = tienda.diasCambioPrecio;

  return (
    <>
      <h1 className="px-2 text-2xl font-black tracking-tight sm:px-0 sm:text-3xl">Lista de precios completa</h1>
      <p className="text-gris mt-1 px-2 text-sm sm:px-0" aria-live="polite">
        {filas.length === 1 ? "1 producto" : `${filas.length.toLocaleString("es-AR")} productos`}
        {dias ? ` · Las flechas marcan cambios de los últimos ${dias} días` : ""}
      </p>

      <div className="my-4 flex flex-wrap items-center gap-2 px-2 sm:px-0">
        <div className="relative w-full sm:w-80">
          <IconoBuscar className="text-gris pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2" />
          <input
            type="search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Buscar por nombre, marca o código"
            aria-label="Buscar en la lista"
            className={`${CAMPO} w-full pl-9`}
          />
        </div>
        {tienda.rubros.length > 1 ? (
          <select value={rubro ?? ""} onChange={(e) => setRubro(e.target.value || null)} aria-label="Rubro" className={`${CAMPO} min-w-0 flex-1 basis-36 sm:max-w-60 sm:flex-none sm:basis-60`}>
            <option value="">Todos los rubros</option>
            {tienda.rubros.map((r) => (
              <option key={r.id} value={r.id}>
                {r.nombre}
              </option>
            ))}
          </select>
        ) : null}
        <select
          value={clave(orden)}
          onChange={(e) => setOrden(ORDENES_CELULAR.find((o) => clave(o.orden) === e.target.value)?.orden ?? orden)}
          aria-label="Ordenar"
          className={`${CAMPO} min-w-0 flex-1 basis-36 md:hidden`}
        >
          {ORDENES_CELULAR.map((o) => (
            <option key={o.texto} value={clave(o.orden)}>
              {o.texto}
            </option>
          ))}
        </select>
        <div className="flex w-full gap-1.5 sm:w-auto" role="group" aria-label="Cambios de precio">
          {CAMBIOS.map((c) => (
            <button
              key={c.valor}
              type="button"
              onClick={() => setCambio(c.valor)}
              aria-pressed={cambio === c.valor}
              className={`h-11 flex-1 rounded-full px-4 text-sm font-bold ${cambio === c.valor ? "bg-oscuro text-white" : "ring-borde hover:bg-naranja-suave bg-white ring-1"}`}
            >
              {c.texto}
            </button>
          ))}
        </div>
      </div>

      <TablaPrecios
        // Al cambiar filtros u orden vuelve a la primera tanda; los cambios en vivo no la reinician.
        key={`${busqueda}|${rubro}|${cambio}|${clave(orden)}`}
        filas={filas}
        rubros={rubros}
        orden={orden}
        alOrdenar={(columna) => setOrden((o) => siguienteOrden(o, columna))}
      />
    </>
  );
}
