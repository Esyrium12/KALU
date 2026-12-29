"use client";

import { useSyncExternalStore } from "react";

/**
 * Consentimiento de cookies y datos del visitante.
 *
 * - Antes de decidir no se guarda nada ni se envía nada opcional (estadísticas, vistas, asistente con IA).
 * - La elección se guarda en `localStorage` (técnicamente necesaria: si no, el aviso aparecería en cada visita).
 * - Vence a los 12 meses o cuando cambia la versión de esta política: se vuelve a preguntar.
 */
export const CLAVE_CONSENTIMIENTO = "kalu-consentimiento";
export const VERSION_CONSENTIMIENTO = 1;
export const VIGENCIA_DIAS = 365;

export type Preferencias = { estadisticas: boolean; asistente: boolean };
export type Consentimiento = Preferencias & { version: number; fecha: string };

/** `undefined` = todavía no se leyó (servidor / primer render); `null` = el visitante no decidió. */
export type EstadoConsentimiento = Consentimiento | null | undefined;

export const TODO_RECHAZADO: Preferencias = { estadisticas: false, asistente: false };
export const TODO_ACEPTADO: Preferencias = { estadisticas: true, asistente: true };

/** Valida lo guardado: formato, versión y vigencia. Si algo no cuadra, es como si no hubiera decidido. */
export function leerGuardado(crudo: string | null, ahora: Date = new Date()): Consentimiento | null {
  if (!crudo) return null;
  try {
    const c = JSON.parse(crudo) as Partial<Consentimiento>;
    if (c.version !== VERSION_CONSENTIMIENTO) return null;
    if (typeof c.estadisticas !== "boolean" || typeof c.asistente !== "boolean" || typeof c.fecha !== "string") return null;
    const fecha = Date.parse(c.fecha);
    if (Number.isNaN(fecha)) return null;
    if (ahora.getTime() - fecha > VIGENCIA_DIAS * 86_400_000) return null;
    return { version: c.version, fecha: c.fecha, estadisticas: c.estadisticas, asistente: c.asistente };
  } catch {
    return null;
  }
}

const oyentes = new Set<() => void>();
let cache: { crudo: string | null; valor: Consentimiento | null } | null = null;
/** Si el navegador no deja guardar (modo privado estricto), la elección vale solo para esta visita. */
let respaldo: string | null = null;

function leerAlmacen(): Consentimiento | null {
  let crudo: string | null = null;
  try {
    crudo = window.localStorage.getItem(CLAVE_CONSENTIMIENTO);
  } catch {
    crudo = null;
  }
  crudo ??= respaldo;
  if (!cache || cache.crudo !== crudo) cache = { crudo, valor: leerGuardado(crudo) };
  return cache.valor;
}

function avisar() {
  for (const o of oyentes) o();
}

function suscribir(o: () => void) {
  oyentes.add(o);
  const alCambiarOtraPestana = (e: StorageEvent) => e.key === CLAVE_CONSENTIMIENTO && o();
  window.addEventListener("storage", alCambiarOtraPestana);
  return () => {
    oyentes.delete(o);
    window.removeEventListener("storage", alCambiarOtraPestana);
  };
}

/** Guarda la elección del visitante. Si retira el permiso de estadísticas, recarga para descargar el script. */
export function guardarConsentimiento(p: Preferencias) {
  const antes = leerAlmacen();
  const nuevo: Consentimiento = {
    version: VERSION_CONSENTIMIENTO,
    fecha: new Date().toISOString(),
    estadisticas: p.estadisticas,
    asistente: p.asistente,
  };
  const crudo = JSON.stringify(nuevo);
  try {
    window.localStorage.setItem(CLAVE_CONSENTIMIENTO, crudo);
  } catch {
    respaldo = crudo;
  }
  avisar();
  if (antes?.estadisticas && !p.estadisticas) window.location.reload();
}

export function useConsentimiento(): EstadoConsentimiento {
  return useSyncExternalStore<EstadoConsentimiento>(suscribir, leerAlmacen, () => undefined);
}

/** Abre el panel «Configurar cookies» desde cualquier lugar (pie, páginas legales). */
export const EVENTO_ABRIR_PREFERENCIAS = "kalu:preferencias-cookies";
export function abrirPreferencias() {
  window.dispatchEvent(new Event(EVENTO_ABRIR_PREFERENCIAS));
}
