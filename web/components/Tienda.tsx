"use client";

import Link from "next/link";
import { Suscribirse } from "./Suscribirse";
import { BotonConfigurarCookies } from "./AvisoCookies";
import { DEFENSA_CONSUMIDOR_URL } from "@/lib/legal";
import {
  Fragment,
  useCallback,
  useDeferredValue,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { ASISTENTE_NOMBRE, enlaceMaps, MARCA } from "@/lib/config";
import {
  aplicarFiltros,
  cambioVisible,
  contarVistas,
  enlaceWhatsapp,
  filtrosAURL,
  indiceTexto,
  numeroWhatsapp,
  ORDENES,
  TEXTO_ORDEN,
  TEXTO_VISTA,
  VISTAS,
  type Filtros,
  type Orden,
} from "@/lib/filtros";
import type {
  GrupoTienda,
  ProductoTienda,
  Tienda as TiendaDTO,
} from "@/lib/tipos";
import { tematicaVisible, type TematicaVisible } from "@/lib/tematicas";
import { useTiendaEnVivo } from "@/lib/useTiendaEnVivo";
import { Asistente } from "./Asistente";
import { CreditoWeb } from "./CreditoWeb";
import { Eventos } from "./Eventos";
import { Ficha } from "./Ficha";
import {
  IconoBuscar,
  IconoCerrar,
  IconoFacebook,
  IconoFiltro,
  IconoInstagram,
  IconoTiktok,
  IconoUbicacion,
  IconoWhatsapp,
} from "./Iconos";
import { PanelFiltros } from "./PanelFiltros";
import { PromoSellara } from "./PromoSellara";
import { BloqueSugerencias, useSugerencias } from "./Sugerencias";
import { Tarjeta } from "./Tarjeta";
import { EfectoTematica, Guirnalda, SaludoTematica } from "./Tematica";

const POR_TANDA = 48;

export function Tienda({
  inicial,
  filtrosIniciales,
  productoInicial,
  tematicaPrevia,
}: {
  inicial: TiendaDTO | null;
  filtrosIniciales: Filtros;
  productoInicial: string | null;
  /** Vista previa desde SELLARA (`?tematica=`). */
  tematicaPrevia: string | null;
}) {
  const { tienda, conectado } = useTiendaEnVivo(inicial);
  const [filtros, setFiltros] = useState(filtrosIniciales);
  const [cantidad, setCantidad] = useState(POR_TANDA);
  const [abiertoId, setAbiertoId] = useState<string | null>(productoInicial);
  const filtrosMovil = useRef<HTMLDialogElement>(null);
  const q = useDeferredValue(filtros.q);

  const whatsapp = tienda?.whatsapp ?? numeroWhatsapp(MARCA.whatsapp);
  const direccion = tienda?.direccion || MARCA.address;
  const maps = enlaceMaps(direccion);
  const productos = useMemo(() => tienda?.productos ?? [], [tienda]);
  const porId = useMemo(
    () => new Map(productos.map((p) => [p.id, p])),
    [productos],
  );
  const indice = useMemo(
    () => new Map(productos.map((p) => [p.id, indiceTexto(p)])),
    [productos],
  );
  const grupos = useMemo(
    () =>
      new Map<string, GrupoTienda>(
        [...(tienda?.rubros ?? []), ...(tienda?.clasificaciones ?? [])].map(
          (g) => [g.id, g],
        ),
      ),
    [tienda],
  );
  const resultado = useMemo(
    () => aplicarFiltros(productos, { ...filtros, q }, indice),
    [productos, filtros, q, indice],
  );
  const vistas = useMemo(() => contarVistas(productos), [productos]);
  const hayCambios = useMemo(() => productos.some((p) => cambioVisible(p) !== null), [productos]);
  const ordenes = ORDENES.filter((o) => o !== "cambio" || hayCambios);
  // Búsqueda que encuentra poco: SELLARA sugiere productos parecidos (medidas, sinónimos, IA).
  const sugerencias = useSugerencias(q, resultado.length < 3);
  const idsResultado = useMemo(() => new Set(resultado.map((p) => p.id)), [resultado]);
  // Si el producto abierto cambió en SELLARA (precio, stock), la ficha se actualiza sola.
  const abierto = abiertoId ? (porId.get(abiertoId) ?? null) : null;

  const cambiar = useCallback((f: Partial<Filtros>) => {
    setFiltros((x) => ({ ...x, ...f }));
    setCantidad(POR_TANDA);
  }, []);

  // Filtros en la URL (para compartir una búsqueda) y producto abierto en `?p=`.
  useEffect(() => {
    const base = filtrosAURL(filtros);
    const p = new URLSearchParams(base.slice(1));
    if (abiertoId) p.set("p", abiertoId);
    const s = p.toString();
    window.history.replaceState(
      null,
      "",
      s ? `?${s}` : window.location.pathname,
    );
  }, [filtros, abiertoId]);

  const abrir = useCallback((p: ProductoTienda) => setAbiertoId(p.id), []);

  if (!tienda) {
    return <SinTienda whatsapp={whatsapp} conectado={conectado} />;
  }

  const visibles = resultado.slice(0, cantidad);
  const conLista = tienda.listaPrecios === true;
  const filtrosActivos =
    [filtros.rubro, filtros.clasificacion, filtros.min, filtros.max].filter(
      (x) => x !== null,
    ).length + (filtros.conStock ? 1 : 0);

  return (
    <>
      <Cabecera filtros={filtros} cambiar={cambiar} conectado={conectado} conLista={conLista} />
      <Portada whatsapp={whatsapp} total={productos.length} maps={maps} conLista={conLista} tematica={tematicaVisible(tienda.tematica, tematicaPrevia)} />
      <Eventos eventos={tienda.eventos} />

      <main
        id="productos"
        className="mx-auto max-w-7xl scroll-mt-24 px-4 pt-6 pb-32"
      >
        <div
          className="-mx-4 mb-4 flex gap-2 overflow-x-auto px-4 pb-1"
          role="group"
          aria-label="Atajos"
        >
          <Chip
            activo={filtros.ver === null}
            onClick={() => cambiar({ ver: null })}
          >
            Todo · {productos.length}
          </Chip>
          {VISTAS.filter((v) => vistas[v] > 0 || filtros.ver === v).map((v) => (
            <Chip
              key={v}
              activo={filtros.ver === v}
              onClick={() => cambiar({ ver: filtros.ver === v ? null : v })}
            >
              {TEXTO_VISTA[v]} · {vistas[v]}
            </Chip>
          ))}
        </div>

        <div className="grid gap-6 lg:grid-cols-[15rem_1fr]">
          <aside className="hidden lg:block">
            <div className="sticky top-24 max-h-[calc(100dvh-7rem)] overflow-y-auto rounded-2xl bg-white p-4 ring-1 ring-borde">
              <PanelFiltros
                filtros={filtros}
                cambiar={cambiar}
                rubros={tienda.rubros}
                clasificaciones={tienda.clasificaciones}
              />
            </div>
          </aside>

          <section aria-label="Productos">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <p className="text-gris text-sm font-semibold" aria-live="polite">
                {resultado.length === 1
                  ? "1 producto"
                  : `${resultado.length.toLocaleString("es-AR")} productos`}
              </p>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => filtrosMovil.current?.showModal()}
                  className="flex items-center gap-1.5 rounded-full bg-white px-3.5 py-2 text-sm font-bold ring-1 ring-borde lg:hidden"
                >
                  <IconoFiltro className="size-4" /> Filtros
                  {filtrosActivos ? ` (${filtrosActivos})` : ""}
                </button>
                <label className="sr-only" htmlFor="orden">
                  Ordenar
                </label>
                <select
                  id="orden"
                  value={ordenes.includes(filtros.orden) ? filtros.orden : "destacados"}
                  onChange={(e) => cambiar({ orden: e.target.value as Orden })}
                  className="rounded-full bg-white px-3.5 py-2 text-sm font-bold ring-1 ring-borde"
                >
                  {ordenes.map((o) => (
                    <option key={o} value={o}>
                      {TEXTO_ORDEN[o]}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {visibles.length ? (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 sm:gap-4 xl:grid-cols-4">
                {visibles.map((p) => (
                  <Tarjeta
                    key={p.id}
                    producto={p}
                    stockModo={tienda.stockModo}
                    whatsapp={whatsapp}
                    mensaje={tienda.mensaje}
                    alAbrir={abrir}
                  />
                ))}
              </div>
            ) : sugerencias?.productos.length ? null : (
              (filtros.ver === "subieron" || filtros.ver === "bajaron") && !filtros.q && !filtrosActivos ? (
                <p className="text-gris rounded-3xl bg-white px-6 py-12 text-center text-sm font-semibold ring-1 ring-borde">
                  No hay productos que hayan {filtros.ver === "subieron" ? "subido" : "bajado"} de precio en estos días.
                </p>
              ) : (
                <SinResultados whatsapp={whatsapp} consulta={filtros.q} />
              )
            )}

            {sugerencias ? (
              <BloqueSugerencias
                sugerencias={sugerencias}
                porId={porId}
                excluir={idsResultado}
                stockModo={tienda.stockModo}
                whatsapp={whatsapp}
                mensaje={tienda.mensaje}
                alAbrir={abrir}
                alBuscar={(texto) => cambiar({ q: texto })}
              />
            ) : null}

            {visibles.length < resultado.length ? (
              <div className="mt-8 text-center">
                <button
                  type="button"
                  onClick={() => setCantidad((n) => n + POR_TANDA)}
                  className="bg-oscuro rounded-full px-6 py-3 text-sm font-extrabold text-white hover:bg-oscuro-profundo"
                >
                  Ver más productos (
                  {(resultado.length - visibles.length).toLocaleString("es-AR")}
                  )
                </button>
              </div>
            ) : null}
          </section>
        </div>
      </main>

      <Pie
        whatsapp={whatsapp}
        actualizado={tienda.actualizado}
        direccion={direccion}
        maps={maps}
        horario={tienda.horario ?? null}
        redes={tienda.redes ?? {}}
        suscripcion={tienda.suscripcion === true}
        conLista={conLista}
      />

      <dialog
        ref={filtrosMovil}
        onClick={(e) =>
          e.target === filtrosMovil.current && filtrosMovil.current?.close()
        }
        className="mt-auto mb-0 max-h-[85dvh] w-full max-w-none overflow-y-auto rounded-t-3xl bg-white p-5"
        aria-label="Filtros"
      >
        <div className="mb-4 flex items-center justify-between">
          <p className="text-lg font-extrabold">Filtros</p>
          <button
            type="button"
            onClick={() => filtrosMovil.current?.close()}
            aria-label="Cerrar filtros"
            className="p-2"
          >
            <IconoCerrar />
          </button>
        </div>
        <PanelFiltros
          filtros={filtros}
          cambiar={cambiar}
          rubros={tienda.rubros}
          clasificaciones={tienda.clasificaciones}
        />
        <button
          type="button"
          onClick={() => filtrosMovil.current?.close()}
          className="bg-naranja mt-6 w-full rounded-full py-3 font-extrabold text-white"
        >
          Ver {resultado.length.toLocaleString("es-AR")} productos
        </button>
      </dialog>

      <Ficha
        producto={abierto}
        grupos={grupos}
        stockModo={tienda.stockModo}
        whatsapp={whatsapp}
        mensaje={tienda.mensaje}
        alCerrar={() => setAbiertoId(null)}
      />
      {tienda.asistente ? (
        <Asistente
          productos={porId}
          alAbrir={abrir}
          nombre={tienda.asistenteNombre || ASISTENTE_NOMBRE}
        />
      ) : null}
      {whatsapp ? (
        <BotonWhatsapp numero={whatsapp} mensaje={tienda.mensaje} />
      ) : null}
    </>
  );
}

function Cabecera({
  filtros,
  cambiar,
  conectado,
  conLista,
}: {
  filtros: Filtros;
  cambiar: (f: Partial<Filtros>) => void;
  conectado: boolean;
  conLista: boolean;
}) {
  return (
    <header className="bg-oscuro sticky top-0 z-20 text-white shadow-md">
      <div className="mx-auto flex max-w-7xl items-center gap-3 px-4 py-3">
        <a
          href="#"
          className="flex shrink-0 items-center gap-2.5"
          aria-label={MARCA.brand_name}
        >
          {/* eslint-disable-next-line @next/next/no-img-element -- logo local */}
          <img
            src="/img/logo.webp"
            alt=""
            width={44}
            height={44}
            className="size-11 rounded-full bg-white p-0.5"
          />
          <span className="hidden leading-tight sm:block">
            <span className="block text-lg font-black tracking-tight">
              Ferretería <span className="text-naranja">KALU</span>
            </span>
            <span className="text-oro block text-[11px] font-semibold">
              {MARCA.slogan}
            </span>
          </span>
        </a>
        <form
          role="search"
          onSubmit={(e) => {
            e.preventDefault();
            document.getElementById("productos")?.scrollIntoView();
          }}
          className="relative flex-1"
        >
          <IconoBuscar className="text-gris pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2" />
          <input
            type="search"
            value={filtros.q}
            onChange={(e) => cambiar({ q: e.target.value })}
            placeholder="¿Qué estás buscando?"
            aria-label="Buscar productos"
            className="text-oscuro w-full rounded-full bg-white py-2.5 pr-4 pl-10 text-sm font-medium outline-none focus-visible:ring-3 focus-visible:ring-naranja"
          />
        </form>
        {conLista ? (
          <Link href="/lista" className="hover:text-naranja hidden min-h-11 items-center text-sm font-bold md:flex">
            Lista de precios
          </Link>
        ) : null}
        <span
          className={`hidden items-center gap-1.5 text-xs font-semibold md:flex ${conectado ? "text-white/80" : "text-oro"}`}
          title={conectado ? "Precios y stock al día" : "Reconectando…"}
        >
          <span
            className={`size-2 rounded-full ${conectado ? "animate-pulse bg-green-400" : "bg-oro"}`}
            aria-hidden
          />
          {conectado ? "En vivo" : "Reconectando"}
        </span>
      </div>
    </header>
  );
}

function Portada({
  whatsapp,
  total,
  maps,
  conLista,
  tematica,
}: {
  whatsapp: string | null;
  total: number;
  maps: string;
  conLista: boolean;
  tematica: TematicaVisible | null;
}) {
  const colgantes = Boolean(tematica?.motivos.length);
  return (
    <section className="bg-oscuro relative overflow-hidden text-white">
      <div
        className="bg-naranja absolute -right-24 -bottom-32 hidden size-96 rounded-full sm:block"
        aria-hidden
      />
      {tematica ? (
        <Fragment key={tematica.id}>
          <EfectoTematica tematica={tematica} />
          <Guirnalda tematica={tematica} />
        </Fragment>
      ) : null}
      <div className={`relative mx-auto grid max-w-7xl items-end gap-4 px-4 sm:grid-cols-[1fr_auto] ${colgantes ? "pt-20 sm:pt-20" : "pt-8 sm:pt-10"}`}>
        <div className="space-y-4 pb-8">
          {tematica ? <SaludoTematica tematica={tematica} /> : null}
          <a
            href={maps}
            target="_blank"
            rel="noopener noreferrer"
            className="text-oro inline-flex items-center gap-1.5 text-sm font-extrabold uppercase tracking-widest hover:text-white"
          >
            <IconoUbicacion className="size-4" /> {MARCA.location}
          </a>
          <h1 className="max-w-xl text-3xl leading-[1.05] font-black tracking-tight text-balance sm:text-5xl">
            Todo para tu obra y tu casa,{" "}
            <span className="text-naranja">con precio y stock real.</span>
          </h1>
          <p className="max-w-lg text-sm text-white/80 sm:text-base">
            {total.toLocaleString("es-AR")} productos actualizados al instante
            desde nuestro local. ¿Dudas? {MARCA.slogan}.
          </p>
          <div className="flex flex-wrap gap-2">
            <a
              href="#productos"
              className="bg-naranja rounded-full px-5 py-3 text-sm font-extrabold hover:brightness-110"
            >
              Ver productos
            </a>
            {conLista ? (
              <Link href="/lista" className="rounded-full px-5 py-3 text-sm font-extrabold ring-2 ring-white/70 ring-inset hover:bg-white/10">
                Lista de precios
              </Link>
            ) : null}
            {whatsapp ? (
              <a
                href={enlaceWhatsapp(
                  whatsapp,
                  "Hola, quería hacer una consulta.",
                )}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-2 rounded-full bg-white px-5 py-3 text-sm font-extrabold text-oscuro"
              >
                <IconoWhatsapp className="text-whatsapp size-5" /> Consultanos
              </a>
            ) : null}
          </div>
        </div>
        {/* eslint-disable-next-line @next/next/no-img-element -- Dieguito, mascota de KALU */}
        <img
          src="/img/dieguito-saludo.webp"
          alt="Dieguito, la mascota de Ferretería KALU, saludando"
          className="hidden h-72 w-auto self-end drop-shadow-2xl sm:block lg:h-80"
          fetchPriority="high"
        />
      </div>
    </section>
  );
}

function Chip({
  activo,
  onClick,
  children,
}: {
  activo: boolean;
  onClick: () => void;
  children: React.ReactNode;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={activo}
      className={`shrink-0 rounded-full px-4 py-2 text-sm font-bold whitespace-nowrap transition-colors ${
        activo
          ? "bg-naranja text-white"
          : "hover:bg-naranja-suave bg-white ring-1 ring-borde"
      }`}
    >
      {children}
    </button>
  );
}

function SinResultados({
  whatsapp,
  consulta,
}: {
  whatsapp: string | null;
  consulta: string;
}) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-3xl bg-white px-6 py-12 text-center ring-1 ring-borde">
      {/* eslint-disable-next-line @next/next/no-img-element -- Dieguito */}
      <img
        src="/img/dieguito-sorprendido.webp"
        alt=""
        className="h-36 w-auto"
      />
      <p className="text-lg font-extrabold">No encontramos eso en la web</p>
      <p className="text-gris max-w-sm text-sm">
        Puede que lo tengamos igual o lo consigamos. Preguntanos sin compromiso.
      </p>
      {whatsapp ? (
        <a
          href={enlaceWhatsapp(
            whatsapp,
            consulta
              ? `Hola, ¿tienen ${consulta}?`
              : "Hola, quería hacer una consulta.",
          )}
          target="_blank"
          rel="noopener noreferrer"
          className="bg-whatsapp inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-sm font-extrabold text-white"
        >
          <IconoWhatsapp /> Preguntar por WhatsApp
        </a>
      ) : null}
    </div>
  );
}

function SinTienda({
  whatsapp,
  conectado,
}: {
  whatsapp: string | null;
  conectado: boolean;
}) {
  return (
    <main className="bg-oscuro grid min-h-dvh place-items-center px-6 text-center text-white">
      <div className="flex max-w-md flex-col items-center gap-4">
        {/* eslint-disable-next-line @next/next/no-img-element -- Dieguito */}
        <img
          src="/img/dieguito-explicando.webp"
          alt=""
          className="h-52 w-auto"
        />
        <h1 className="text-3xl font-black">
          Ferretería <span className="text-naranja">KALU</span>
        </h1>
        <p className="text-white/80">
          {conectado
            ? "Estamos preparando la tienda."
            : "Estamos actualizando la tienda. Volvé en unos minutos."}{" "}
          Mientras tanto, escribinos: {MARCA.slogan.toLowerCase()}.
        </p>
        {whatsapp ? (
          <a
            href={enlaceWhatsapp(whatsapp, "Hola, quería hacer una consulta.")}
            target="_blank"
            rel="noopener noreferrer"
            className="bg-whatsapp inline-flex items-center gap-2 rounded-full px-6 py-3 font-extrabold"
          >
            <IconoWhatsapp /> {MARCA.whatsapp}
          </a>
        ) : null}
      </div>
    </main>
  );
}

function BotonWhatsapp({
  numero,
  mensaje,
}: {
  numero: string;
  mensaje: string | null;
}) {
  return (
    <a
      href={enlaceWhatsapp(
        numero,
        mensaje ?? "Hola, quería hacer una consulta.",
      )}
      target="_blank"
      rel="noopener noreferrer"
      className="bg-whatsapp fixed right-4 bottom-5 z-30 grid size-14 place-items-center rounded-full text-white shadow-xl transition-transform hover:scale-110"
      aria-label="Escribinos por WhatsApp"
    >
      <IconoWhatsapp className="size-8" />
    </a>
  );
}

const REDES = [
  { red: "instagram", nombre: "Instagram", Icono: IconoInstagram },
  { red: "facebook", nombre: "Facebook", Icono: IconoFacebook },
  { red: "tiktok", nombre: "TikTok", Icono: IconoTiktok },
] as const;

function Pie({
  whatsapp,
  actualizado,
  direccion,
  maps,
  horario,
  redes,
  suscripcion,
  conLista,
}: {
  whatsapp: string | null;
  actualizado: string;
  direccion: string;
  maps: string;
  horario: string | null;
  redes: NonNullable<TiendaDTO["redes"]>;
  suscripcion: boolean;
  conLista: boolean;
}) {
  const conRedes = REDES.filter((r) => redes[r.red]?.startsWith("https://"));
  return (
    <footer className="bg-oscuro-profundo text-white/80">
      <div className="mx-auto grid max-w-7xl gap-6 px-4 py-10 sm:grid-cols-2">
        <div className="space-y-2">
          <p className="text-lg font-black text-white">
            Ferretería <span className="text-naranja">KALU</span>
          </p>
          <p className="text-oro text-sm font-semibold">{MARCA.slogan}</p>
          <a
            href={maps}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-start gap-1.5 text-sm hover:text-white"
          >
            <IconoUbicacion className="mt-0.5 size-4 shrink-0" />
            <span>
              {direccion}
              <span className="text-naranja block font-bold">
                Cómo llegar en Google Maps
              </span>
            </span>
          </a>
          {whatsapp ? (
            <a
              href={enlaceWhatsapp(whatsapp)}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-1.5 text-sm hover:text-white"
            >
              <IconoWhatsapp className="text-whatsapp size-4" />{" "}
              {MARCA.whatsapp}
            </a>
          ) : null}
          {conLista ? (
            <Link href="/lista" className="flex min-h-11 items-center text-sm font-bold underline underline-offset-4 hover:text-white">
              Lista de precios completa
            </Link>
          ) : null}
          {horario ? <p className="text-sm">Horario: {horario}</p> : null}
          {conRedes.length ? (
            <div className="flex gap-2 pt-1">
              {conRedes.map(({ red, nombre, Icono }) => (
                <a
                  key={red}
                  href={redes[red]}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={`${MARCA.brand_name} en ${nombre}`}
                  className="hover:bg-naranja grid size-10 place-items-center rounded-full bg-white/10 text-white transition-colors"
                >
                  <Icono className="size-5" />
                </a>
              ))}
            </div>
          ) : null}
        </div>
        <div className="space-y-4 sm:text-right">
          {suscripcion ? (
            <div className="sm:text-left">
              <Suscribirse />
            </div>
          ) : null}
          <p className="text-xs">
            Precios y stock en tiempo real desde nuestro sistema.
            <br />
            Última actualización:{" "}
            {new Date(actualizado).toLocaleString("es-AR", {
              dateStyle: "short",
              timeStyle: "short",
            })}
          </p>
        </div>
      </div>
      <nav aria-label="Legales" className="border-t border-white/10">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-4 gap-y-1 px-4 py-3 text-xs">
          <span>© {new Date(actualizado).getFullYear()} {MARCA.brand_name}</span>
          <Link href="/terminos" className="underline-offset-2 hover:text-white hover:underline">
            Términos y condiciones
          </Link>
          <Link href="/privacidad" className="underline-offset-2 hover:text-white hover:underline">
            Privacidad
          </Link>
          <Link href="/cookies" className="underline-offset-2 hover:text-white hover:underline">
            Cookies
          </Link>
          <BotonConfigurarCookies className="hover:text-white" />
          <a href={DEFENSA_CONSUMIDOR_URL} target="_blank" rel="noopener noreferrer" className="underline-offset-2 hover:text-white hover:underline">
            Defensa de las y los consumidores. Para reclamos ingrese aquí
          </a>
        </div>
      </nav>
      <PromoSellara />
      <CreditoWeb />
    </footer>
  );
}
