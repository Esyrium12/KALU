"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { API_TIENDA } from "@/lib/config";
import { guardarConsentimiento, useConsentimiento } from "@/lib/consentimiento";
import { pesos, precioFinal } from "@/lib/filtros";
import type { ProductoTienda, RespuestaAsistente } from "@/lib/tipos";
import { Foto } from "./Foto";
import { IconoCerrar, IconoEnviar } from "./Iconos";

interface Mensaje {
  rol: "user" | "assistant";
  texto: string;
  productos?: string[];
}

const bienvenida = (nombre: string): Mensaje => ({
  rol: "assistant",
  texto: `¡Hola! Soy ${nombre}. Contame qué necesitás o qué trabajo vas a hacer y te recomiendo productos. Tu consulta no molesta.`,
});

const SUGERENCIAS = ["Necesito colgar un cuadro en pared de ladrillo", "¿Qué ofertas hay?", "Busco una mecha para hormigón"];

/** Chat con el asistente de SELLARA: recomienda productos de la tienda con stock y deriva a WhatsApp. */
export function Asistente({
  productos,
  alAbrir,
  nombre,
}: {
  productos: Map<string, ProductoTienda>;
  alAbrir: (p: ProductoTienda) => void;
  nombre: string;
}) {
  const [abierto, setAbierto] = useState(false);
  const [mensajes, setMensajes] = useState<Mensaje[]>(() => [bienvenida(nombre)]);
  const [texto, setTexto] = useState("");
  const [esperando, setEsperando] = useState(false);
  const lista = useRef<HTMLDivElement>(null);
  const consentimiento = useConsentimiento();
  const permitido = consentimiento?.asistente === true;

  useEffect(() => {
    lista.current?.scrollTo({ top: lista.current.scrollHeight, behavior: "smooth" });
  }, [mensajes, esperando]);

  const enviar = async (consulta: string) => {
    const t = consulta.trim();
    if (!t || esperando || !permitido) return;
    const nuevos: Mensaje[] = [...mensajes, { rol: "user", texto: t.slice(0, 500) }];
    setMensajes(nuevos);
    setTexto("");
    setEsperando(true);
    try {
      const r = await fetch(`${API_TIENDA}/asistente`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mensajes: nuevos.slice(1).map(({ rol, texto }) => ({ rol, texto })) }),
      });
      const datos = (await r.json().catch(() => null)) as (RespuestaAsistente & { error?: string }) | null;
      setMensajes((m) => [
        ...m,
        r.ok && datos
          ? { rol: "assistant", texto: datos.texto, productos: datos.productos }
          : { rol: "assistant", texto: datos?.error ?? "No pude responder ahora. Escribinos por WhatsApp y te ayudamos." },
      ]);
    } catch {
      setMensajes((m) => [...m, { rol: "assistant", texto: "Sin conexión. Probá de nuevo o escribinos por WhatsApp." }]);
    } finally {
      setEsperando(false);
    }
  };

  return (
    <>
      <button
        type="button"
        onClick={() => setAbierto((a) => !a)}
        className="bg-oscuro fixed right-20 bottom-5 z-30 sm:right-4 sm:bottom-24 flex items-center gap-2 rounded-full p-1.5 sm:pr-4 text-sm font-extrabold text-white shadow-xl transition-transform hover:scale-105"
        aria-expanded={abierto}
        aria-controls="asistente"
      >
        {/* eslint-disable-next-line @next/next/no-img-element -- Dieguito */}
        <img src="/img/dieguito-cara.webp" alt="" className="bg-naranja size-9 rounded-full object-cover" />
        <span className="hidden sm:inline">{abierto ? "Cerrar" : "¿Te ayudo?"}</span>
        <span className="sr-only sm:hidden">{abierto ? "Cerrar asistente" : "Abrir asistente"}</span>
      </button>
      {abierto ? (
        <section
          id="asistente"
          aria-label="Asistente de la ferretería"
          className="fixed right-4 bottom-24 z-30 flex h-[min(34rem,calc(100dvh-8rem))] sm:bottom-40 sm:h-[min(34rem,calc(100dvh-12rem))] w-[min(24rem,calc(100vw-2rem))] flex-col overflow-hidden rounded-3xl bg-white shadow-2xl ring-1 ring-borde"
        >
          <header className="bg-oscuro flex items-center gap-3 px-4 py-3 text-white">
            {/* eslint-disable-next-line @next/next/no-img-element -- Dieguito */}
            <img src="/img/dieguito-cara.webp" alt="" className="bg-naranja size-10 rounded-full object-cover" />
            <div className="flex-1">
              <p className="font-extrabold">{nombre}</p>
              <p className="text-xs text-white/70">Asistente de la ferretería</p>
            </div>
            <button type="button" onClick={() => setAbierto(false)} aria-label="Cerrar asistente" className="rounded-full p-1.5 hover:bg-white/10">
              <IconoCerrar />
            </button>
          </header>
          {!permitido ? (
            <div className="bg-fondo flex flex-1 flex-col justify-center gap-3 overflow-y-auto p-5 text-sm">
              <p className="font-extrabold">Para usar a {nombre} necesitamos tu permiso</p>
              <p className="text-gris">
                Lo que le escribas se envía a nuestro sistema y a un proveedor de inteligencia artificial para responderte.
                No guardamos la conversación. No escribas datos personales.
              </p>
              <button
                type="button"
                onClick={() => guardarConsentimiento({ estadisticas: consentimiento?.estadisticas ?? false, asistente: true })}
                className="bg-naranja rounded-full px-4 py-2.5 font-extrabold text-white"
              >
                Activar asistente
              </button>
              <Link href="/privacidad#asistente" className="text-naranja text-center text-xs font-bold underline underline-offset-2">
                Cómo usamos tus datos
              </Link>
            </div>
          ) : (
          <>
          <div ref={lista} className="bg-fondo flex-1 space-y-3 overflow-y-auto p-4" aria-live="polite">
            {mensajes.map((m, i) => (
              <div key={i} className={`flex flex-col gap-2 ${m.rol === "user" ? "items-end" : "items-start"}`}>
                <p
                  className={`max-w-[85%] rounded-2xl px-3.5 py-2 text-sm whitespace-pre-line ${
                    m.rol === "user" ? "bg-naranja rounded-br-sm text-white" : "rounded-bl-sm bg-white ring-1 ring-borde"
                  }`}
                >
                  {m.texto}
                </p>
                {m.productos?.length ? (
                  <div className="w-full space-y-1.5">
                    {m.productos.flatMap((id) => {
                      const p = productos.get(id);
                      if (!p) return [];
                      const precio = precioFinal(p);
                      return [
                        <button
                          key={id}
                          type="button"
                          onClick={() => alAbrir(p)}
                          className="hover:ring-naranja flex w-full items-center gap-3 rounded-xl bg-white p-2 text-left ring-1 ring-borde"
                        >
                          <span className="size-12 shrink-0 overflow-hidden rounded-lg">
                            <Foto src={p.fotos[0]?.mini ?? p.fotos[0]?.url} alt="" className="size-full object-contain" />
                          </span>
                          <span className="min-w-0 flex-1">
                            <span className="line-clamp-2 text-xs font-bold">{p.nombre}</span>
                            <span className={`text-xs font-extrabold ${precio === null ? "text-gris" : "text-naranja"}`}>
                              {precio === null ? "Agotado" : pesos(precio)}
                            </span>
                          </span>
                        </button>,
                      ];
                    })}
                  </div>
                ) : null}
              </div>
            ))}
            {esperando ? <p className="text-gris text-xs font-semibold">{nombre} está escribiendo…</p> : null}
            {mensajes.length === 1 ? (
              <div className="flex flex-wrap gap-1.5">
                {SUGERENCIAS.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => void enviar(s)}
                    className="text-oscuro hover:bg-naranja-suave rounded-full bg-white px-3 py-1 text-xs font-semibold ring-1 ring-borde"
                  >
                    {s}
                  </button>
                ))}
              </div>
            ) : null}
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void enviar(texto);
            }}
            className="flex items-center gap-2 border-t border-borde p-3"
          >
            <input
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              maxLength={500}
              placeholder="Escribí tu consulta…"
              aria-label="Tu consulta"
              className="bg-fondo flex-1 rounded-full px-4 py-2 text-sm outline-none focus-visible:ring-2 focus-visible:ring-naranja"
            />
            <button
              type="submit"
              disabled={esperando || !texto.trim()}
              className="bg-naranja grid size-10 place-items-center rounded-full text-white disabled:opacity-40"
              aria-label="Enviar"
            >
              <IconoEnviar className="size-4" />
            </button>
          </form>
          </>
          )}
        </section>
      ) : null}
    </>
  );
}
