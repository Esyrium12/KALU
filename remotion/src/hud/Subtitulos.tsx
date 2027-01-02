import React from "react";
import { interpolate } from "remotion";
import { COLORS, PalabraTiempo, SAFE } from "../catalogo";
import { useKaluFrame } from "../qaContext";

interface SubtitulosProps {
  palabras: PalabraTiempo[];
  resaltar: string[];
  ocultar: boolean;
  qaFrame?: number;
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

const NUMBERS = new Set(["cuatro", "cinco", "seis", "ocho", "diez", "coma"]);
const UNITS = new Set(["mm", "milimetros", "cm", "kg", "grados"]);

function isNumBeforeUnit(norm: string, nextNorm: string): boolean {
  return (NUMBERS.has(norm) || /^\d+([.,]\d+)?$/.test(norm)) && UNITS.has(nextNorm);
}

/**
 * Agrupa palabras de UNA escena en bloques de 1–3 palabras:
 * - Corta siempre en signos de puntuación (, : . ; ? !).
 * - Nunca termina un bloque en artículo/preposición/conjunción/"no".
 * - Nunca separa un número de su unidad.
 */
function buildSmartChunks(palabras: PalabraTiempo[]): PalabraTiempo[][] {
  const chunks: PalabraTiempo[][] = [];
  let i = 0;

  while (i < palabras.length) {
    const cur: PalabraTiempo[] = [];
    while (i < palabras.length && cur.length < 3) {
      const w = palabras[i];
      cur.push(w);
      i++;
      if (/[.,:;?!]$/.test(w.word.trim())) {
        break;
      }
      if (cur.length === 2 && i < palabras.length) {
        const norm = normalizeWord(w.word);
        const nextNorm = normalizeWord(palabras[i].word);
        if (!HANGING_WORDS.has(norm) && !isNumBeforeUnit(norm, nextNorm)) {
          break;
        }
      }
    }

    // Si quedó de 3 palabras y la última es inseparable de la siguiente, retroceder antes de ella
    if (cur.length === 3 && i < palabras.length && !/[.,:;?!]$/.test(cur[2].word.trim())) {
      const lastNorm = normalizeWord(cur[2].word);
      const nextNorm = normalizeWord(palabras[i].word);
      if (HANGING_WORDS.has(lastNorm) || isNumBeforeUnit(lastNorm, nextNorm)) {
        cur.pop();
        i--;
        while (cur.length > 1 && HANGING_WORDS.has(normalizeWord(cur[cur.length - 1].word))) {
          cur.pop();
          i--;
        }
      }
    }

    chunks.push(cur);
  }
  return chunks;
}

export const Subtitulos: React.FC<SubtitulosProps> = ({
  palabras,
  resaltar,
  ocultar,
}) => {
  const { frame } = useKaluFrame();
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
