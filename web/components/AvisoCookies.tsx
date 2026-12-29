"use client";

import Link from "next/link";
import { Analytics } from "@vercel/analytics/next";
import { useEffect, useRef, useState } from "react";
import {
  EVENTO_ABRIR_PREFERENCIAS,
  guardarConsentimiento,
  TODO_ACEPTADO,
  TODO_RECHAZADO,
  useConsentimiento,
  type Preferencias,
} from "@/lib/consentimiento";

/**
 * Aviso de cookies abajo (la tienda se ve igual) + panel «Configurar».
 * Hasta que el visitante decide no se guarda nada ni se cargan estadísticas.
 * «Aceptar» y «Rechazar» tienen el mismo peso visual: rechazar es tan fácil como aceptar.
 */
export function AvisoCookies() {
  const consentimiento = useConsentimiento();
  const [configurando, setConfigurando] = useState(false);

  useEffect(() => {
    const abrir = () => setConfigurando(true);
    window.addEventListener(EVENTO_ABRIR_PREFERENCIAS, abrir);
    return () => window.removeEventListener(EVENTO_ABRIR_PREFERENCIAS, abrir);
  }, []);

  return (
    <>
      {consentimiento?.estadisticas ? <Analytics /> : null}
      {consentimiento === null && !configurando ? (
        <>
          {/* Espacio para que el aviso no tape el final de la página. */}
          <div aria-hidden className="h-56 md:h-28" />
          <Banner alConfigurar={() => setConfigurando(true)} />
        </>
      ) : null}
      {configurando ? (
        <PanelPreferencias
          iniciales={consentimiento ?? TODO_RECHAZADO}
          alCerrar={() => setConfigurando(false)}
        />
      ) : null}
    </>
  );
}

const BOTON = "rounded-full px-5 py-2.5 text-sm font-extrabold transition-colors focus-visible:outline-offset-2";

function Banner({ alConfigurar }: { alConfigurar: () => void }) {
  return (
    <section
      role="region"
      aria-label="Aviso de cookies"
      className="bg-oscuro fixed inset-x-0 bottom-0 z-50 border-t-4 border-naranja text-white shadow-[0_-8px_30px_rgb(0_0_0/0.25)]"
    >
      <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-4 md:flex-row md:items-center md:gap-6">
        <div className="flex-1 space-y-1 text-sm">
          <p className="font-extrabold">Usamos cookies solo si nos das permiso</p>
          <p className="text-white/80">
            Las necesarias hacen funcionar la página. Con tu permiso medimos visitas (sin publicidad ni seguimiento entre
            sitios) y activamos el asistente con IA. Podés cambiarlo cuando quieras desde «Configurar cookies» al pie.{" "}
            <Link href="/cookies" className="text-oro font-bold underline underline-offset-2 hover:text-white">
              Política de cookies
            </Link>{" "}
            ·{" "}
            <Link href="/privacidad" className="text-oro font-bold underline underline-offset-2 hover:text-white">
              Privacidad
            </Link>
          </p>
        </div>
        <div className="flex flex-wrap gap-2 md:shrink-0">
          <button type="button" onClick={() => guardarConsentimiento(TODO_RECHAZADO)} className={`${BOTON} bg-white text-oscuro hover:bg-fondo`}>
            Rechazar
          </button>
          <button type="button" onClick={() => guardarConsentimiento(TODO_ACEPTADO)} className={`${BOTON} bg-naranja text-white hover:bg-naranja-logo`}>
            Aceptar
          </button>
          <button type="button" onClick={alConfigurar} className={`${BOTON} text-white underline underline-offset-4 hover:text-oro`}>
            Configurar
          </button>
        </div>
      </div>
    </section>
  );
}

const CATEGORIAS: { clave: keyof Preferencias | "necesarias"; titulo: string; texto: string }[] = [
  {
    clave: "necesarias",
    titulo: "Necesarias",
    texto:
      "Muestran el catálogo, los precios y el stock al día, y recuerdan esta elección. No se pueden desactivar y no identifican a nadie.",
  },
  {
    clave: "estadisticas",
    titulo: "Estadísticas",
    texto:
      "Cuentan visitas y qué productos se miran más (Vercel Web Analytics y el contador «Más buscado»). Son anónimas, sin cookies de publicidad ni seguimiento entre sitios.",
  },
  {
    clave: "asistente",
    titulo: "Asistente con IA",
    texto:
      "Permite usar a Kal, el asistente. Lo que le escribís se envía a nuestro sistema y a un proveedor de inteligencia artificial para responderte. No guardamos la conversación.",
  },
];

function PanelPreferencias({ iniciales, alCerrar }: { iniciales: Preferencias; alCerrar: () => void }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [p, setP] = useState<Preferencias>({ estadisticas: iniciales.estadisticas, asistente: iniciales.asistente });

  useEffect(() => {
    const d = ref.current;
    if (d && !d.open) d.showModal();
  }, []);

  const guardar = (valor: Preferencias) => {
    guardarConsentimiento(valor);
    alCerrar();
  };

  return (
    <dialog
      ref={ref}
      onClose={alCerrar}
      aria-labelledby="cookies-titulo"
      className="m-auto w-[min(34rem,calc(100%-1.5rem))] max-h-[calc(100dvh-1.5rem)] overflow-y-auto rounded-3xl bg-white p-0 shadow-2xl"
    >
      <div className="space-y-4 p-6">
        <div className="space-y-1">
          <h2 id="cookies-titulo" className="text-xl font-black">
            Configurar cookies
          </h2>
          <p className="text-gris text-sm">
            Elegí qué permitís. Lo opcional queda apagado hasta que lo actives.{" "}
            <Link href="/cookies" className="text-naranja font-bold underline underline-offset-2" onClick={alCerrar}>
              Más información
            </Link>
          </p>
        </div>
        <ul className="space-y-3">
          {CATEGORIAS.map((c) => {
            const fija = c.clave === "necesarias";
            const activo = fija ? true : p[c.clave as keyof Preferencias];
            const id = `cookie-${c.clave}`;
            return (
              <li key={c.clave} className="flex gap-3 rounded-2xl p-4 ring-1 ring-borde">
                <div className="flex-1 space-y-1">
                  <label htmlFor={id} className="font-extrabold">
                    {c.titulo}
                    {fija ? <span className="text-gris ml-2 text-xs font-semibold">Siempre activas</span> : null}
                  </label>
                  <p className="text-gris text-sm">{c.texto}</p>
                </div>
                <input
                  id={id}
                  type="checkbox"
                  role="switch"
                  checked={activo}
                  disabled={fija}
                  onChange={(e) => !fija && setP((v) => ({ ...v, [c.clave]: e.target.checked }))}
                  className="accent-naranja mt-1 size-5 shrink-0 disabled:opacity-60"
                />
              </li>
            );
          })}
        </ul>
        <div className="flex flex-wrap justify-end gap-2">
          <button type="button" onClick={() => guardar(TODO_RECHAZADO)} className={`${BOTON} bg-fondo text-oscuro ring-1 ring-borde hover:bg-borde`}>
            Rechazar todo
          </button>
          <button type="button" onClick={() => guardar(p)} className={`${BOTON} bg-oscuro text-white hover:bg-oscuro-profundo`}>
            Guardar selección
          </button>
          <button type="button" onClick={() => guardar(TODO_ACEPTADO)} className={`${BOTON} bg-naranja text-white hover:bg-naranja-logo`}>
            Aceptar todo
          </button>
        </div>
      </div>
    </dialog>
  );
}

/** Botón «Configurar cookies» para el pie y las páginas legales. */
export function BotonConfigurarCookies({ className = "" }: { className?: string }) {
  return (
    <button
      type="button"
      onClick={() => window.dispatchEvent(new Event(EVENTO_ABRIR_PREFERENCIAS))}
      className={`underline-offset-2 hover:underline ${className}`}
    >
      Configurar cookies
    </button>
  );
}
