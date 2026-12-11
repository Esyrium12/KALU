"use client";

import { useState } from "react";

/** Foto del catálogo; si no carga, muestra el lugar vacío en vez del texto alternativo encima de las insignias. */
export function Foto({ src, alt, className }: { src: string | null | undefined; alt: string; className?: string }) {
  const [rota, setRota] = useState(false);
  if (!src || rota) {
    return <div className="bg-fondo text-gris grid size-full place-items-center text-xs font-semibold">Sin foto</div>;
  }
  // eslint-disable-next-line @next/next/no-img-element -- fotos del catálogo de SELLARA (Supabase), ya optimizadas
  return <img src={src} alt={alt} loading="lazy" decoding="async" onError={() => setRota(true)} className={className} />;
}
