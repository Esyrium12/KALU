import React from "react";
import { Easing, interpolate } from "remotion";
import { COLORS, SAFE } from "../catalogo";
import { useKaluFrame } from "../qaContext";

interface HeaderEscenaProps {
  etiqueta: string;
  titulo: string;
  sceneFrame: number;
}

export const HeaderEscena: React.FC<HeaderEscenaProps> = ({
  etiqueta,
  titulo,
  sceneFrame,
}) => {
  // Entrada: desliza 20 px y aparece en 8 cuadros
  const opacity = interpolate(sceneFrame, [0, 8], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const translateY = interpolate(sceneFrame, [0, 8], [20, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

  // Ajuste de tamaño entre 56 y 64 px para garantizar 1 sola línea dentro de 660 px (dejando lugar al logo de 110 px)
  const titleSize = titulo.length > 15 ? 54 : 62;

  return (
    <div
      data-qa="header"
      style={{
        position: "absolute",
        left: SAFE.xMin,
        top: SAFE.yMin,
        width: SAFE.width - 130,
        opacity,
        transform: `translateY(${translateY}px)`,
        zIndex: 30,
      }}
    >
      <div
        style={{
          display: "inline-block",
          backgroundColor: COLORS.orange,
          color: COLORS.darkText,
          fontFamily: "MontserratKALU, sans-serif",
          fontWeight: 700,
          fontSize: 36,
          lineHeight: 1.1,
          padding: "8px 18px",
          borderRadius: 8,
          textTransform: "uppercase",
          letterSpacing: 1,
          marginBottom: 12,
        }}
      >
        {etiqueta}
      </div>

      <div
        style={{
          color: COLORS.white,
          fontFamily: "MontserratKALU, sans-serif",
          fontWeight: 900,
          fontSize: titleSize,
          lineHeight: 1.05,
          textTransform: "uppercase",
          whiteSpace: "nowrap",
          textShadow: "0 4px 18px rgba(0,0,0,0.65)",
        }}
      >
        {titulo}
      </div>
    </div>
  );
};

interface GanchoProps {
  texto: string;
  qaFrame?: number;
}

export const GanchoOverlay: React.FC<GanchoProps> = ({ texto }) => {
  const { frame } = useKaluFrame();
  // Visible desde cuadro 0 hasta pasados los 3.0 s (frame 98 = 3.27 s)
  if (frame > 98) return null;

  const fadeOut =
    frame >= 90
      ? interpolate(frame, [90, 98], [1, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 1;

  // Forzar máximo 2 líneas limpias
  const words = texto.trim().split(/\s+/);
  const mid = Math.ceil(words.length / 2);
  const line1 = words.slice(0, mid).join(" ");
  const line2 = words.slice(mid).join(" ");

  return (
    <div
      data-qa="gancho"
      style={{
        position: "absolute",
        left: SAFE.xMin,
        top: SAFE.yMin + 114,
        width: SAFE.width,
        opacity: fadeOut,
        zIndex: 35,
        display: "flex",
        justifyContent: "center",
      }}
    >
      <div
        style={{
          backgroundColor: "rgba(16, 18, 24, 0.94)",
          border: `4px solid ${COLORS.gold}`,
          borderRadius: 16,
          padding: "8px 14px",
          textAlign: "center",
          fontFamily: "MontserratKALU, sans-serif",
          fontWeight: 900,
          fontSize: 90,
          lineHeight: 1.03,
          letterSpacing: -1.5,
          color: COLORS.white,
          textTransform: "uppercase",
          width: SAFE.width,
          boxShadow: "0 12px 32px rgba(0,0,0,0.7)",
        }}
      >
        <div style={{ whiteSpace: "nowrap" }}>{line1}</div>
        {line2 && <div style={{ whiteSpace: "nowrap", color: COLORS.gold }}>{line2}</div>}
      </div>
    </div>
  );
};
