"use client";

import { useMemo, useState } from "react";
import { FILTROS_VACIOS, type Filtros } from "@/lib/filtros";
import type { GrupoTienda } from "@/lib/tipos";

/** Sub-rubro (rubro de SELLARA), categoría (clasificación), precio y stock. */
export function PanelFiltros({
  filtros,
  cambiar,
  rubros,
  clasificaciones,
}: {
  filtros: Filtros;
  cambiar: (f: Partial<Filtros>) => void;
  rubros: GrupoTienda[];
  clasificaciones: GrupoTienda[];
}) {
  const [buscarCat, setBuscarCat] = useState("");
  const cats = useMemo(() => {
    const t = buscarCat.trim().toLowerCase();
    return t ? clasificaciones.filter((c) => c.nombre.toLowerCase().includes(t)) : clasificaciones;
  }, [buscarCat, clasificaciones]);
  const hayFiltros =
    filtros.rubro || filtros.clasificacion || filtros.min !== null || filtros.max !== null || filtros.conStock;

  return (
    <div className="space-y-6">
      {rubros.length > 1 ? (
        <Grupo titulo="Sub-rubro">
          <Opcion activo={!filtros.rubro} onClick={() => cambiar({ rubro: null })}>
            Todos
          </Opcion>
          {rubros.map((r) => (
            <Opcion key={r.id} activo={filtros.rubro === r.id} onClick={() => cambiar({ rubro: r.id })} cantidad={r.cantidad}>
              {r.nombre}
            </Opcion>
          ))}
        </Grupo>
      ) : null}

      {clasificaciones.length > 0 ? (
        <Grupo titulo="Categoría">
          {clasificaciones.length > 10 ? (
            <input
              type="search"
              value={buscarCat}
              onChange={(e) => setBuscarCat(e.target.value)}
              placeholder="Buscar categoría"
              className="border-borde mb-1 w-full rounded-lg border bg-white px-3 py-1.5 text-sm"
              aria-label="Buscar categoría"
            />
          ) : null}
          <div className="max-h-72 space-y-0.5 overflow-y-auto pr-1">
            <Opcion activo={!filtros.clasificacion} onClick={() => cambiar({ clasificacion: null })}>
              Todas
            </Opcion>
            {cats.map((c) => (
              <Opcion
                key={c.id}
                activo={filtros.clasificacion === c.id}
                onClick={() => cambiar({ clasificacion: c.id })}
                cantidad={c.cantidad}
              >
                {c.nombre}
              </Opcion>
            ))}
          </div>
        </Grupo>
      ) : null}

      <Grupo titulo="Precio">
        <div className="flex items-center gap-2">
          <CampoPrecio etiqueta="Desde" valor={filtros.min} alCambiar={(min) => cambiar({ min })} />
          <span className="text-gris">–</span>
          <CampoPrecio etiqueta="Hasta" valor={filtros.max} alCambiar={(max) => cambiar({ max })} />
        </div>
      </Grupo>

      <label className="flex cursor-pointer items-center gap-2 text-sm font-semibold">
        <input
          type="checkbox"
          checked={filtros.conStock}
          onChange={(e) => cambiar({ conStock: e.target.checked })}
          className="accent-naranja size-4"
        />
        Solo con stock
      </label>

      {hayFiltros ? (
        <button
          type="button"
          onClick={() => cambiar({ ...FILTROS_VACIOS, q: filtros.q, ver: filtros.ver, orden: filtros.orden })}
          className="text-naranja text-sm font-bold underline underline-offset-4"
        >
          Limpiar filtros
        </button>
      ) : null}
    </div>
  );
}

function Grupo({ titulo, children }: { titulo: string; children: React.ReactNode }) {
  return (
    <fieldset className="min-w-0 space-y-1">
      <legend className="text-gris mb-1.5 text-xs font-extrabold uppercase tracking-wider">{titulo}</legend>
      {children}
    </fieldset>
  );
}

function Opcion({
  activo,
  onClick,
  cantidad,
  children,
}: {
  activo: boolean;
  onClick: () => void;
  cantidad?: number;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={activo}
      className={`flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-1.5 text-left text-sm capitalize transition-colors ${
        activo ? "bg-naranja font-bold text-white" : "hover:bg-naranja-suave"
      }`}
    >
      <span className="truncate">{children}</span>
      {cantidad !== undefined ? <span className={`text-xs ${activo ? "text-white/80" : "text-gris"}`}>{cantidad}</span> : null}
    </button>
  );
}

function CampoPrecio({ etiqueta, valor, alCambiar }: { etiqueta: string; valor: number | null; alCambiar: (v: number | null) => void }) {
  return (
    <label className="flex-1">
      <span className="sr-only">{etiqueta}</span>
      <input
        type="number"
        inputMode="numeric"
        min={0}
        placeholder={etiqueta}
        value={valor ?? ""}
        onChange={(e) => alCambiar(e.target.value === "" ? null : Math.max(0, Number(e.target.value)))}
        className="border-borde w-full rounded-lg border bg-white px-3 py-1.5 text-sm"
      />
    </label>
  );
}
