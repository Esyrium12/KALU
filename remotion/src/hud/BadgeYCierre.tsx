import React from "react";
import { Easing, interpolate } from "remotion";
import { BadgeSpec, COLORS, SAFE } from "../catalogo";

interface BadgeDatoProps {
  badge?: BadgeSpec;
  sceneFrame: number;
  triggerFrame: number;
}

export const BadgeDato: React.FC<BadgeDatoProps> = ({
  badge,
  sceneFrame,
  triggerFrame,
}) => {
  if (!badge) return null;
  const rel = sceneFrame - triggerFrame;
  if (rel < 0) return null;

  const opacity = interpolate(rel, [0, 8], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const y = interpolate(rel, [0, 8], [20, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

  const bg =
    badge.color === "verde"
      ? COLORS.green
      : badge.color === "rojo"
      ? COLORS.red
      : "#0F2740";
  const border = badge.color === "azul" ? `4px solid ${COLORS.blue}` : "none";
  const color = COLORS.white;

  return (
    <div
      style={{
        position: "absolute",
        left: SAFE.xMin,
        top: 1175,
        width: SAFE.width,
        display: "flex",
        justifyContent: "center",
        opacity,
        transform: `translateY(${y}px)`,
        zIndex: 28,
      }}
    >
      <div
        style={{
          backgroundColor: bg,
          border,
          color,
          fontFamily: "MontserratKALU, sans-serif",
          fontWeight: 800,
          fontSize: 40,
          padding: "10px 26px",
          borderRadius: 12,
          textTransform: "uppercase",
          letterSpacing: 1,
          boxShadow: "0 8px 24px rgba(0,0,0,0.45)",
        }}
      >
        {badge.texto}
      </div>
    </div>
  );
};

interface TarjetaCierreProps {
  etiqueta: string;
  titulo: string;
  pregunta: string;
  a: string;
  b: string;
  platform: "instagram" | "youtube";
  sceneFrame: number;
}

export const TarjetaCierre: React.FC<TarjetaCierreProps> = ({
  pregunta,
  a,
  b,
  platform,
  sceneFrame,
}) => {
  const opacity = interpolate(sceneFrame, [0, 8], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const y = interpolate(sceneFrame, [0, 8], [20, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

  const ctaLine =
    platform === "instagram"
      ? "SEGUINOS · WHATSAPP 3751-345909"
      : "DALE LIKE · COMPARTÍ · SUSCRIBITE";

  return (
    <div
      style={{
        position: "absolute",
        left: SAFE.xMin,
        top: 430,
        width: SAFE.width,
        display: "flex",
        justifyContent: "center",
        opacity,
        transform: `translateY(${y}px)`,
        zIndex: 32,
      }}
    >
      <div
        style={{
          width: 780,
          backgroundColor: "#1B1F28",
          border: `4px solid ${COLORS.orange}`,
          borderRadius: 24,
          padding: "42px 36px",
          textAlign: "center",
          boxShadow: "0 20px 50px rgba(0,0,0,0.7)",
        }}
      >
        <div
          style={{
            fontFamily: "MontserratKALU, sans-serif",
            fontWeight: 900,
            fontSize: 52,
            lineHeight: 1.15,
            color: COLORS.white,
            marginBottom: 34,
          }}
        >
          {pregunta}
        </div>

        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: 20,
            marginBottom: 34,
          }}
        >
          <div
            style={{
              minHeight: 76,
              backgroundColor: COLORS.orange,
              color: COLORS.darkText,
              borderRadius: 14,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontFamily: "MontserratKALU, sans-serif",
              fontWeight: 900,
              fontSize: 40,
              padding: "14px 24px",
            }}
          >
            A · {a.toUpperCase()}
          </div>
          <div
            style={{
              minHeight: 76,
              backgroundColor: COLORS.gold,
              color: COLORS.darkText,
              borderRadius: 14,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontFamily: "MontserratKALU, sans-serif",
              fontWeight: 900,
              fontSize: 40,
              padding: "14px 24px",
            }}
          >
            B · {b.toUpperCase()}
          </div>
        </div>

        <div
          style={{
            fontFamily: "MontserratKALU, sans-serif",
            fontWeight: 800,
            fontSize: 32,
            color: COLORS.gold,
            marginBottom: 10,
          }}
        >
          {ctaLine}
        </div>
        <div
          style={{
            fontFamily: "MontserratKALU, sans-serif",
            fontWeight: 900,
            fontSize: 42,
            color: COLORS.white,
          }}
        >
          {platform === "instagram" ? "¡¡TE ESPERAMOS!! · KALU" : "LO TENÉS EN KALU"}
        </div>
      </div>
    </div>
  );
};
