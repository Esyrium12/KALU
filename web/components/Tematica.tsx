import type { TematicaVisible } from "@/lib/tematicas";
import { DibujoMotivo, MOTIVOS } from "./MotivosTematica";

const PASO = 72;

/** Guirnalda que cuelga del borde de arriba, repetida a todo el ancho. */
export function Guirnalda({ tematica }: { tematica: TematicaVisible }) {
  const { motivos, hilo, id } = tematica;
  if (motivos.length === 0) return null;
  // Con dos motivos el dibujo se repite para que cada curva del hilo cierre bien.
  const ancho = motivos.length * PASO;
  const patron = `guirnalda-${id}`;
  return (
    <svg className="pointer-events-none absolute inset-x-0 top-0 h-16 w-full" aria-hidden focusable="false">
      <defs>
        <pattern id={patron} width={ancho} height="64" patternUnits="userSpaceOnUse">
          {motivos.map((m, i) => (
            <g key={m} transform={`translate(${i * PASO} 0)`}>
              <path d={`M0 0Q${PASO / 2} 32 ${PASO} 0`} stroke={hilo} strokeWidth="2.5" fill="none" />
              <path d={`M${PASO / 2} 16v${i % 2 ? 12 : 6}`} stroke={hilo} strokeWidth="1.5" />
              <g transform={`translate(${PASO / 2 - 14} ${i % 2 ? 26 : 20}) scale(1.17)`}>{MOTIVOS[m]}</g>
            </g>
          ))}
        </pattern>
      </defs>
      <rect width="100%" height="64" fill={`url(#${patron})`} />
    </svg>
  );
}

/** Posiciones fijas: el servidor y el navegador dibujan lo mismo. */
const CAIDA = [4, 13, 22, 31, 41, 50, 59, 68, 77, 86, 94].map((x, i) => ({
  x,
  tamano: 16 + ((i * 7) % 12),
  demora: ((i * 5) % 11) * 0.45,
}));
const FUEGOS = [
  { x: 14, y: 34, demora: 0, color: "#f5c518" },
  { x: 47, y: 24, demora: 0.7, color: "#74acdf" },
  { x: 82, y: 36, demora: 1.3, color: "#f27aa8" },
  { x: 32, y: 62, demora: 1.9, color: "#7cc98f" },
  { x: 68, y: 58, demora: 2.5, color: "#ff7a1a" },
];

/** Animación corta de las fiestas: corre unos segundos al entrar y termina. */
export function EfectoTematica({ tematica }: { tematica: TematicaVisible }) {
  const { efecto, motivos } = tematica;
  if (!efecto) return null;
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden>
      {efecto === "caer"
        ? CAIDA.map((c, i) => (
            <span
              key={c.x}
              className="tematica-cae"
              style={{ left: `${c.x}%`, width: c.tamano, height: c.tamano, animationDelay: `${c.demora}s` }}
            >
              <DibujoMotivo motivo={motivos[i % motivos.length]!} className="size-full" />
            </span>
          ))
        : FUEGOS.map((f) => (
            <svg
              key={f.x}
              viewBox="0 0 100 100"
              className="tematica-fuego"
              style={{ left: `${f.x}%`, top: `${f.y}%`, animationDelay: `${f.demora}s` }}
            >
              {Array.from({ length: 12 }, (_, i) => (
                <path key={i} d="M50 34V8" stroke={f.color} strokeWidth="4" strokeLinecap="round" transform={`rotate(${i * 30} 50 50)`} />
              ))}
            </svg>
          ))}
    </div>
  );
}

/** Saludo del día, arriba del título. */
export function SaludoTematica({ tematica }: { tematica: TematicaVisible }) {
  const [primero] = tematica.motivos;
  return (
    <p className="flex w-fit max-w-full items-center gap-2 rounded-full bg-white/10 px-4 py-2 text-sm font-extrabold text-white ring-1 ring-white/20 ring-inset">
      {primero ? <DibujoMotivo motivo={primero} className="size-5 shrink-0" /> : null}
      <span className="min-w-0">{tematica.saludo}</span>
    </p>
  );
}
