import type { Motivo } from "@/components/MotivosTematica";
import type { TematicaTienda } from "./tipos";

/** Cómo se dibuja cada temática que manda SELLARA (`tematica.id`). */
export interface Decoracion {
  /** Colgantes de la guirnalda, en orden. Vacío = sin adornos (días de respeto). */
  motivos: Motivo[];
  /** Color del hilo de la guirnalda. */
  hilo: string;
  /** Animación corta de las fiestas. */
  efecto?: "caer" | "fuegos";
  /** Solo para la vista previa: el saludo del día lo manda SELLARA. */
  saludo: string;
}

const CELESTE = "#74acdf";
const patria = (saludo: string, motivos: Motivo[] = ["banderin", "escarapela"]): Decoracion => ({ motivos, hilo: CELESTE, saludo });
const respeto = (saludo: string): Decoracion => ({ motivos: [], hilo: "", saludo });

export const DECORACIONES: Record<string, Decoracion> = {
  navidad: { motivos: ["bola", "estrella", "arbolito", "bolaVerde", "regalo"], hilo: "#2f9e5b", efecto: "caer", saludo: "¡Feliz Navidad!" },
  "ano-nuevo": { motivos: ["copa", "estrella", "globo"], hilo: "#f5c518", efecto: "fuegos", saludo: "¡Feliz Año Nuevo!" },
  reyes: { motivos: ["corona", "estrella", "regalo"], hilo: "#f5c518", efecto: "caer", saludo: "¡Felices Reyes!" },
  carnaval: { motivos: ["antifaz", "globo", "estrella"], hilo: "#8f6be8", efecto: "caer", saludo: "¡Feliz Carnaval!" },
  pascuas: { motivos: ["huevo", "conejo", "huevoRosa", "flor"], hilo: "#7cc98f", efecto: "caer", saludo: "¡Felices Pascuas!" },
  "25-de-mayo": { motivos: ["escarapela", "banderin", "solPatrio"], hilo: CELESTE, efecto: "caer", saludo: "¡Feliz Día de la Patria!" },
  "9-de-julio": { motivos: ["banderin", "solPatrio", "escarapela"], hilo: CELESTE, efecto: "caer", saludo: "¡Feliz Día de la Independencia!" },
  verano: { motivos: ["sol", "helado", "pelota"], hilo: "#f5c518", saludo: "¡Feliz verano!" },
  otono: { motivos: ["hoja", "hojaRoja"], hilo: "#9a6236", saludo: "¡Llegó el otoño!" },
  invierno: { motivos: ["copo", "taza"], hilo: "#cfe8ff", saludo: "¡Llegó el invierno!" },
  primavera: { motivos: ["flor", "margarita", "florCeleste"], hilo: "#2f9e5b", saludo: "¡Feliz primavera!" },
  "san-valentin": { motivos: ["corazon", "corazonRosa"], hilo: "#f27aa8", saludo: "¡Feliz San Valentín!" },
  padre: { motivos: ["corbata", "llave", "bigote"], hilo: "#3f83ea", saludo: "¡Feliz Día del Padre!" },
  madre: { motivos: ["flor", "corazon", "margarita"], hilo: "#f27aa8", saludo: "¡Feliz Día de la Madre!" },
  ninez: { motivos: ["barrilete", "pelota", "globo"], hilo: "#f5c518", saludo: "¡Feliz Día del Niño!" },
  amigo: { motivos: ["mate", "corazon", "estrella"], hilo: "#2f9e5b", saludo: "¡Feliz Día del Amigo!" },
  trabajador: { motivos: ["casco", "llave"], hilo: "#f5c518", saludo: "¡Feliz Día del Trabajador!" },
  bandera: patria("20 de junio · Día de la Bandera", ["banderin", "solPatrio"]),
  "san-martin": patria("17 de agosto · Homenaje a San Martín"),
  diversidad: { motivos: ["hoja", "sol", "florCeleste"], hilo: "#9a6236", saludo: "12 de octubre · Respeto a la Diversidad Cultural" },
  tradicion: patria("10 de noviembre · Día de la Tradición", ["sombrero", "mate", "escarapela"]),
  soberania: patria("20 de noviembre · Soberanía Nacional"),
  mujer: respeto("8 de marzo · Día Internacional de la Mujer"),
  memoria: respeto("24 de marzo · Memoria, Verdad y Justicia"),
  malvinas: respeto("2 de abril · Homenaje a los veteranos y caídos en Malvinas"),
};

export interface TematicaVisible extends Decoracion {
  id: string;
}

/**
 * La de la vista previa (`?tematica=navidad`, desde el panel de SELLARA) o la de hoy. Una que esta web todavía no sabe
 * dibujar muestra solo su saludo.
 */
export function tematicaVisible(deHoy: TematicaTienda | null | undefined, previa: string | null): TematicaVisible | null {
  if (previa && Object.hasOwn(DECORACIONES, previa)) return { id: previa, ...DECORACIONES[previa]! };
  if (!deHoy) return null;
  const d = Object.hasOwn(DECORACIONES, deHoy.id) ? DECORACIONES[deHoy.id]! : respeto(deHoy.saludo);
  return { ...d, id: deHoy.id, saludo: deHoy.saludo };
}
