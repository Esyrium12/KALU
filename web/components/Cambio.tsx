import { pesos, porcentaje } from "@/lib/filtros";
import type { CambioPrecio } from "@/lib/tipos";
import { IconoBaja, IconoSube } from "./Iconos";

/** Flecha y porcentaje: verde si subió, roja si bajó. El lector de pantalla recibe la frase completa. */
export function Cambio({
  cambio,
  deLista = false,
  grande = false,
}: {
  cambio: CambioPrecio;
  /** Hay oferta: aclara que el cambio es del precio de lista. */
  deLista?: boolean;
  grande?: boolean;
}) {
  const Flecha = cambio.sube ? IconoSube : IconoBaja;
  const frase = `${cambio.sube ? "Subió" : "Bajó"} ${porcentaje(cambio.pct)}${deLista ? " el precio de lista" : ""}, antes ${pesos(cambio.anterior)}`;
  return (
    <span
      className={`inline-flex items-center gap-1 font-extrabold whitespace-nowrap tabular-nums ${grande ? "text-base" : "text-xs"} ${
        cambio.sube ? "text-sube" : "text-baja"
      }`}
    >
      <Flecha className={grande ? "size-3.5" : "size-2.5"} />
      <span aria-hidden>{porcentaje(cambio.pct)}</span>
      <span className="sr-only">{frase}</span>
    </span>
  );
}
