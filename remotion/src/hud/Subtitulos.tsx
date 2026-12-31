import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { COLORS, PalabraTiempo, SAFE } from "../catalogo";

interface SubtitulosProps {
  palabras: PalabraTiempo[];
  resaltar: string[];
  ocultar: boolean;
}

function normalizeWord(w: string): string {
  return w
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[¿?¡!.,:;]/g, "");
}

const HANGING_WORDS = new Set([
  "el",
  "la",
  "los",
  "las",
  "un",
  "una",
  "y",
  "o",
  "de",
  "del",
  "en",
  "a",
  "con",
  "por",
  "para",
  "que",
  "se",
  "te",
  "no",
  "si",
]);

const UNITS = new Set(["mm", "milimetros", "cm", "kg", "grados"]);

/**
 * Agrupa las palabras de UNA sola escena en bloques de 1–3 palabras:
 * - Corta siempre en signos de puntuación.
 * - No separa "no" del verbo siguiente.
 * - No separa un número de su unidad.
 * - No deja palabras sueltas ("el", "y", "de", etc.) al final de un bloque.
 */
function buildSmartChunks(palabras: PalabraTiempo[]): PalabraTiempo[][] {
  const chunks: PalabraTiempo[][] = [];
  let cur: PalabraTiempo[] = [];

  for (let i = 0; i < palabras.length; i++) {
    const w = palabras[i];
    const norm = normalizeWord(w.word);
    const hasPunct = /[.,:;?!]$/.test(w.word.trim());
    const next = palabras[i + 1];
    const nextNorm = next ? normalizeWord(next.word) : "";

    cur.push(w);

    // ¿Conviene cerrar el bloque acá?
    const isLast = i === palabras.length - 1;
    if (isLast || hasPunct) {
      chunks.push(cur);
      cur = [];
      continue;
    }

    if (cur.length >= 3) {
      chunks.push(cur);
      cur = [];
      continue;
    }

    // Si estamos en 2 palabras, cerrar salvo que la última sea inseparable de la siguiente
    if (cur.length === 2) {
      const keepWithNext =
        HANGING_WORDS.has(norm) ||
        (/^\d+([.,]\d+)?$/.test(norm) && UNITS.has(nextNorm)) ||
        (["ocho", "seis", "cinco", "diez"].includes(norm) && UNITS.has(nextNorm));
      if (!keepWithNext) {
        chunks.push(cur);
        cur = [];
      }
    }
  }
  if (cur.length > 0) chunks.push(cur);
  return chunks;
}

export const Subtitulos: React.FC<SubtitulosProps> = ({
  palabras,
  resaltar,
  ocultar,
}) => {
  const frame = useCurrentFrame();
  if (ocultar || palabras.length === 0) return null;

  const chunks = buildSmartChunks(palabras);

  const activeChunk = chunks.find((grp, idx) => {
    const startF = grp[0].startFrame;
    const nextStart = chunks[idx + 1]?.[0]?.startFrame ?? grp[grp.length - 1].endFrame + 6;
    const endF = Math.min(grp[grp.length - 1].endFrame + 4, nextStart - 1);
    return frame >= startF && frame <= Math.max(startF, endF);
  });

  if (!activeChunk) return null;

  const highlightSet = new Set(
    resaltar.flatMap((r) => r.split(/\s+/).map(normalizeWord)).filter(Boolean)
  );

  return (
    <div
      data-qa="subtitulo"
      style={{
        position: "absolute",
        left: SAFE.xMin,
        top: 1295,
        width: SAFE.width,
        minHeight: 170,
        display: "flex",
        flexWrap: "wrap",
        justifyContent: "center",
        alignItems: "center",
        gap: "12px 16px",
        zIndex: 35,
      }}
    >
      {activeChunk.map((w, idx) => {
        const isActive = frame >= w.startFrame && frame <= w.endFrame + 2;
        const isHighlight = highlightSet.has(normalizeWord(w.word));
        const popScale = isActive
          ? interpolate(frame, [w.startFrame, w.startFrame + 3], [1.0, 1.08], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            })
          : 1.0;

        return (
          <span
            key={`${w.startFrame}-${idx}`}
            style={{
              display: "inline-block",
              fontFamily: "MontserratKALU, sans-serif",
              fontWeight: 900,
              fontSize: 76,
              lineHeight: 1.06,
              textTransform: "uppercase",
              color: isHighlight ? COLORS.darkText : COLORS.white,
              backgroundColor: isHighlight ? COLORS.orange : "rgba(16,18,24,0.78)",
              padding: isHighlight ? "6px 16px" : "4px 10px",
              borderRadius: 8,
              transform: `scale(${popScale})`,
              textShadow: isHighlight ? "none" : "0 4px 14px rgba(0,0,0,0.85)",
            }}
          >
            {w.word}
          </span>
        );
      })}
    </div>
  );
};
