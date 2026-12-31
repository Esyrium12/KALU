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

export const Subtitulos: React.FC<SubtitulosProps> = ({
  palabras,
  resaltar,
  ocultar,
}) => {
  const frame = useCurrentFrame();
  if (ocultar || palabras.length === 0) return null;

  // Agrupar en bloques de máx 3 palabras
  const chunks: PalabraTiempo[][] = [];
  for (let i = 0; i < palabras.length; i += 3) {
    chunks.push(palabras.slice(i, i + 3));
  }

  const activeChunk = chunks.find((grp) => {
    const startF = grp[0].startFrame;
    const endF = grp[grp.length - 1].endFrame + 4;
    return frame >= startF && frame <= endF;
  });

  if (!activeChunk) return null;

  const highlightSet = new Set(
    resaltar.flatMap((r) => r.split(/\s+/).map(normalizeWord)).filter(Boolean)
  );

  return (
    <div
      style={{
        position: "absolute",
        left: SAFE.xMin,
        top: 1290,
        width: SAFE.width,
        minHeight: 160,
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
              backgroundColor: isHighlight ? COLORS.orange : "rgba(16,18,24,0.72)",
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
