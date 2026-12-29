"use client";

import { useEffect, useRef, useState } from "react";
import { API_TIENDA, INTERVALO_VERSION_MS } from "./config";
import type { Tienda } from "./tipos";

/**
 * Tiempo real: cada 10 s pregunta la versión a SELLARA (respuesta chica). Si cambió, baja el catálogo entero. Con la
 * pestaña oculta no pregunta; al volver, pregunta enseguida.
 */
export function useTiendaEnVivo(inicial: Tienda | null) {
  const [tienda, setTienda] = useState(inicial);
  const [conectado, setConectado] = useState(inicial !== null);
  const version = useRef(inicial?.version ?? "");

  useEffect(() => {
    let vivo = true;
    let ocupado = false;
    const revisar = async () => {
      if (ocupado || document.visibilityState === "hidden") return;
      ocupado = true;
      try {
        const r = await fetch(`${API_TIENDA}/version`, { cache: "no-store" });
        if (!r.ok) throw new Error(String(r.status));
        const { version: v } = (await r.json()) as { version: string };
        if (v !== version.current) {
          const c = await fetch(API_TIENDA, { cache: "no-store" });
          if (!c.ok) throw new Error(String(c.status));
          const nueva = (await c.json()) as Tienda;
          if (!vivo) return;
          version.current = nueva.version;
          setTienda(nueva);
        }
        if (vivo) setConectado(true);
      } catch {
        if (vivo) setConectado(false);
      } finally {
        ocupado = false;
      }
    };
    if (!inicial) void revisar();
    const id = window.setInterval(revisar, INTERVALO_VERSION_MS);
    const alVolver = () => document.visibilityState === "visible" && void revisar();
    document.addEventListener("visibilitychange", alVolver);
    window.addEventListener("online", alVolver);
    return () => {
      vivo = false;
      window.clearInterval(id);
      document.removeEventListener("visibilitychange", alVolver);
      window.removeEventListener("online", alVolver);
    };
  }, [inicial]);

  return { tienda, conectado };
}
