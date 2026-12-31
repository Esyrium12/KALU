import type { ReactNode } from "react";

const BLANCO = "#ffffff";
const CELESTE = "#74acdf";
const ORO = "#f5c518";
const VERDE = "#2f9e5b";
const ROJO = "#e03b3b";
const NARANJA = "#ff7a1a";
const ROSA = "#f27aa8";
const VIOLETA = "#8f6be8";
const MARRON = "#9a6236";

const petalos = (color: string, n: number, largo: number) =>
  Array.from({ length: n }, (_, i) => (
    <ellipse key={i} cx="12" cy={12 - largo} rx="2.9" ry="4" fill={color} transform={`rotate(${(360 / n) * i} 12 12)`} />
  ));

/** Dibujos propios de las temáticas, cada uno en una caja de 24 × 24. */
export const MOTIVOS = {
  estrella: <path d="M12 2l3 6.6 7.2.8-5.4 4.8 1.6 7.1L12 17.7l-6.4 3.6 1.6-7.1L1.8 9.4 9 8.600z" fill={ORO} />,
  bola: (
    <>
      <rect x="10" y="2" width="4" height="4" rx="1" fill={ORO} />
      <circle cx="12" cy="14" r="8.5" fill={ROJO} />
      <path d="M4 12.500c5 2.5 11 2.5 16 0v3c-5 2.5-11 2.5-16 0z" fill={BLANCO} opacity=".9" />
    </>
  ),
  bolaVerde: (
    <>
      <rect x="10" y="2" width="4" height="4" rx="1" fill={ORO} />
      <circle cx="12" cy="14" r="8.5" fill={VERDE} />
      <path d="M8 9.500a6 6 0 0 0-2 4" stroke={BLANCO} strokeWidth="1.8" strokeLinecap="round" fill="none" opacity=".8" />
    </>
  ),
  arbolito: (
    <>
      <path d="M12 3l5 6h-2.500l4 5H16l4 5H4l4-5H5.500l4-5H7z" fill={VERDE} />
      <rect x="10.5" y="19" width="3" height="3" fill={MARRON} />
      <circle cx="12" cy="3" r="1.8" fill={ORO} />
      <circle cx="10" cy="12" r="1.2" fill={ROJO} />
      <circle cx="14.5" cy="16.5" r="1.2" fill={ORO} />
    </>
  ),
  regalo: (
    <>
      <rect x="3.5" y="10" width="17" height="11" rx="1.5" fill={ROJO} />
      <rect x="2.5" y="7" width="19" height="4.5" rx="1" fill="#f25a5a" />
      <rect x="10.5" y="7" width="3" height="14" fill={ORO} />
      <path d="M12 7C9 7 7 5.5 7.6 3.800S11 3 12 7c1-4 3.8-4.9 4.4-3.200S15 7 12 7z" fill={ORO} />
    </>
  ),
  copa: (
    <>
      <path d="M8 2h8l-.8 9a3.2 3.2 0 0 1-6.4 0z" fill={BLANCO} opacity=".35" />
      <path d="M8.4 6h7.200l-.5 5a3.1 3.1 0 0 1-6.2 0z" fill={ORO} />
      <path d="M12 14v6M8.5 21h7" stroke={BLANCO} strokeWidth="1.8" strokeLinecap="round" />
      <circle cx="11" cy="9" r=".8" fill={BLANCO} />
      <circle cx="13.2" cy="11" r=".7" fill={BLANCO} />
    </>
  ),
  corona: (
    <>
      <path d="M3 7l4.5 4L12 4l4.5 7L21 7l-1.8 11H4.800z" fill={ORO} />
      <circle cx="12" cy="14" r="1.8" fill={ROJO} />
      <circle cx="7.5" cy="14.5" r="1.3" fill={CELESTE} />
      <circle cx="16.5" cy="14.5" r="1.3" fill={CELESTE} />
    </>
  ),
  sol: (
    <>
      {Array.from({ length: 12 }, (_, i) => (
        <path key={i} d="M11 6L12 1l1 5z" fill={ORO} transform={`rotate(${i * 30} 12 12)`} />
      ))}
      <circle cx="12" cy="12" r="5.8" fill={ORO} />
    </>
  ),
  helado: (
    <>
      <path d="M7 11h10l-5 11z" fill="#e0a45c" />
      <circle cx="9" cy="8.5" r="4" fill={ROSA} />
      <circle cx="15" cy="8.5" r="4" fill={BLANCO} />
      <circle cx="12" cy="5.5" r="3.8" fill={CELESTE} />
    </>
  ),
  antifaz: (
    <>
      <path d="M2 9c3-2.5 7-2 10 0 3-2 7-2.5 10 0 .3 5-2 8-5.5 8-2.3 0-3.3-2-4.5-2s-2.2 2-4.5 2C4 17 1.7 14 2 9z" fill={VIOLETA} />
      <ellipse cx="7.8" cy="11.8" rx="2.3" ry="1.6" fill="#181b22" />
      <ellipse cx="16.2" cy="11.8" rx="2.3" ry="1.6" fill="#181b22" />
      <path d="M12 9c-1.5-2-1.5-4.5 0-7 1.5 2.5 1.5 5 0 7z" fill={ORO} />
    </>
  ),
  globo: (
    <>
      <path d="M12 2c4.5 0 7 3.2 7 7 0 4-3.5 7.5-7 8.500C8.5 16.5 5 13 5 9c0-3.8 2.5-7 7-7z" fill={ROSA} />
      <path d="M10.5 19l1.5-2 1.5 2z" fill={ROSA} />
      <path d="M12 19c-1 1.2 1 2 0 3.5" stroke={BLANCO} strokeWidth="1" fill="none" />
      <path d="M8.5 6.500a4 4 0 0 1 2-2" stroke={BLANCO} strokeWidth="1.4" strokeLinecap="round" fill="none" opacity=".8" />
    </>
  ),
  corazon: <path d="M12 21C5 16 2 12 2 8a5.2 5.2 0 0 1 10-2 5.2 5.2 0 0 1 10 2c0 4-3 8-10 13z" fill={ROJO} />,
  corazonRosa: <path d="M12 21C5 16 2 12 2 8a5.2 5.2 0 0 1 10-2 5.2 5.2 0 0 1 10 2c0 4-3 8-10 13z" fill={ROSA} />,
  hoja: (
    <>
      <path d="M12 2c6 3 8 9 5 14-1.3 2-3 3-5 3s-3.7-1-5-3C4 11 6 5 12 2z" fill={NARANJA} />
      <path d="M12 6v16M12 11l3-2.500M12 11L9 8.500M12 15.500l3.5-3M12 15.500l-3.5-3" stroke="#a8430a" strokeWidth="1.2" strokeLinecap="round" fill="none" />
    </>
  ),
  hojaRoja: (
    <>
      <path d="M12 2c6 3 8 9 5 14-1.3 2-3 3-5 3s-3.7-1-5-3C4 11 6 5 12 2z" fill="#c8452c" />
      <path d="M12 6v16M12 11l3-2.500M12 11L9 8.500M12 15.500l3.5-3M12 15.500l-3.5-3" stroke="#7d2212" strokeWidth="1.2" strokeLinecap="round" fill="none" />
    </>
  ),
  huevo: (
    <>
      <path d="M12 2c4.5 0 8 6.5 8 11.500a8 8 0 0 1-16 0C4 8.5 7.5 2 12 2z" fill={CELESTE} />
      <path d="M4.8 9.500l2.4 2 2.4-2 2.4 2 2.4-2 2.4 2 2.4-2" stroke={BLANCO} strokeWidth="1.8" fill="none" />
      <circle cx="8" cy="16" r="1.3" fill={ORO} />
      <circle cx="12" cy="17" r="1.3" fill={ROSA} />
      <circle cx="16" cy="16" r="1.3" fill={ORO} />
    </>
  ),
  huevoRosa: (
    <>
      <path d="M12 2c4.5 0 8 6.5 8 11.500a8 8 0 0 1-16 0C4 8.5 7.5 2 12 2z" fill={ROSA} />
      <path d="M4.3 11h15.400M4.1 15.500h15.8" stroke={ORO} strokeWidth="2" />
    </>
  ),
  conejo: (
    <>
      <ellipse cx="8.5" cy="6" rx="2.4" ry="5" fill={BLANCO} />
      <ellipse cx="15.5" cy="6" rx="2.4" ry="5" fill={BLANCO} />
      <ellipse cx="8.5" cy="6.3" rx="1.1" ry="3.3" fill={ROSA} />
      <ellipse cx="15.5" cy="6.3" rx="1.1" ry="3.3" fill={ROSA} />
      <circle cx="12" cy="15" r="7" fill={BLANCO} />
      <circle cx="9.5" cy="14" r="1" fill="#181b22" />
      <circle cx="14.5" cy="14" r="1" fill="#181b22" />
      <path d="M11 16.500h2l-1 1.200z" fill={ROSA} />
    </>
  ),
  flor: (
    <>
      {petalos(ROSA, 6, 6)}
      <circle cx="12" cy="12" r="3.3" fill={ORO} />
    </>
  ),
  margarita: (
    <>
      {petalos(BLANCO, 8, 6)}
      <circle cx="12" cy="12" r="3.3" fill={ORO} />
    </>
  ),
  florCeleste: (
    <>
      {petalos(VIOLETA, 6, 6)}
      <circle cx="12" cy="12" r="3.3" fill={ORO} />
    </>
  ),
  copo: (
    <g stroke="#cfe8ff" strokeWidth="1.7" strokeLinecap="round" fill="none">
      {[0, 60, 120].map((g) => (
        <path key={g} d="M12 2v20M9.5 4.500L12 7l2.5-2.500M9.5 19.500L12 17l2.5 2.5" transform={`rotate(${g} 12 12)`} />
      ))}
    </g>
  ),
  taza: (
    <>
      <path d="M4 10h13v6a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5z" fill={NARANJA} />
      <path d="M17 11.500h1.500a2.5 2.5 0 0 1 0 5H17" stroke={NARANJA} strokeWidth="2" fill="none" />
      <path d="M8 7.500c-1.3-1.5 1.3-2.5 0-4.500M12.5 7.500c-1.3-1.5 1.3-2.5 0-4.5" stroke={BLANCO} strokeWidth="1.4" strokeLinecap="round" fill="none" />
    </>
  ),
  mate: (
    <>
      <path d="M13.5 9L18 1.5" stroke="#c9ced8" strokeWidth="1.8" strokeLinecap="round" />
      <path d="M6 9h12c1.5 3 1.5 6.5 0 9.5-1 2-3 3-6 3s-5-1-6-3C4.5 15.5 4.5 12 6 9z" fill={MARRON} />
      <rect x="5.5" y="7.5" width="13" height="3" rx="1.5" fill="#c9ced8" />
      <path d="M8 8.500c1-2 7-2 8 0z" fill={VERDE} />
    </>
  ),
  escarapela: (
    <>
      <path d="M8.5 14L6 22.500l3-1 1.8 1.500L12 16l1.2 7 1.8-1.5 3 1L15.5 14z" fill={CELESTE} />
      <circle cx="12" cy="9.5" r="8" fill={CELESTE} />
      <circle cx="12" cy="9.5" r="5.3" fill={BLANCO} />
      <circle cx="12" cy="9.5" r="2.6" fill={CELESTE} />
    </>
  ),
  banderin: (
    <>
      <path d="M3 1h18l-9 21z" fill={CELESTE} />
      <path d="M6 8h12l-3 7H9z" fill={BLANCO} />
    </>
  ),
  solPatrio: (
    <>
      {Array.from({ length: 16 }, (_, i) => (
        <path key={i} d="M11.2 6L12 1.500l.8 4.500z" fill="#f6b40e" transform={`rotate(${i * 22.5} 12 12)`} />
      ))}
      <circle cx="12" cy="12" r="5.5" fill="#f6b40e" stroke="#a8730a" strokeWidth=".8" />
    </>
  ),
  corbata: (
    <>
      <path d="M9 2h6l-1.5 4.500h-3z" fill="#2f6fd0" />
      <path d="M10.5 6.500h3L16 18l-4 4-4-4z" fill="#3f83ea" />
      <path d="M9.7 10.500l4.7 3.200M8.9 14.500l5.9 4" stroke={BLANCO} strokeWidth="1.4" />
    </>
  ),
  bigote: <path d="M12 11c1.5-3 5-3 6.3-.5.8 1.5 2.3 1.5 3.7.5-.5 4-3 6-6 6-2 0-3.3-1-4-2.500C11.3 16 10 17 8 17c-3 0-5.5-2-6-6 1.4 1 2.9 1 3.7-.5C7 8 10.5 8 12 11z" fill={BLANCO} />,
  barrilete: (
    <>
      <path d="M12 1l7 8-7 9-7-9z" fill={ROJO} />
      <path d="M12 1l7 8h-7zM12 9v9L5 9z" fill={ORO} />
      <path d="M12 18c-2 1.5 2 2.5 0 5" stroke={BLANCO} strokeWidth="1.3" fill="none" />
    </>
  ),
  pelota: (
    <>
      <circle cx="12" cy="12" r="9.5" fill={CELESTE} />
      <path d="M12 2.500a9.5 9.5 0 0 1 8.2 4.700L12 12zM20.2 16.800A9.5 9.5 0 0 1 12 21.500V12z" fill={BLANCO} />
      <path d="M2.5 12a9.5 9.5 0 0 1 1.3-4.800L12 12z" fill={ORO} />
      <circle cx="12" cy="12" r="2.2" fill={ROJO} />
    </>
  ),
  sombrero: (
    <>
      <ellipse cx="12" cy="16" rx="11" ry="3.2" fill="#8a6242" />
      <path d="M6 15.500C6 9 7.5 6 12 6s6 3 6 9.500c-3 1.3-9 1.3-12 0z" fill="#a87b55" />
      <path d="M6 13.500c3 1.3 9 1.3 12 0v2.200c-3 1.3-9 1.3-12 0z" fill={ROJO} />
    </>
  ),
  casco: (
    <>
      <path d="M4 15a8 8 0 0 1 16 0z" fill={ORO} />
      <rect x="10" y="5" width="4" height="8" rx="1.5" fill="#ffdc5c" />
      <rect x="2" y="14.5" width="20" height="3.5" rx="1.7" fill={ORO} />
    </>
  ),
  llave: (
    <path d="M17.5 2.500a5 5 0 0 0-5.3 7L3.5 18.200a2 2 0 0 0 2.8 2.800l8.7-8.700a5 5 0 0 0 6.5-6.300l-3 3-2.7-.8-.7-2.600z" fill="#c9ced8" />
  ),
} satisfies Record<string, ReactNode>;

export type Motivo = keyof typeof MOTIVOS;

export function DibujoMotivo({ motivo, className }: { motivo: Motivo; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} aria-hidden focusable="false">
      {MOTIVOS[motivo]}
    </svg>
  );
}
