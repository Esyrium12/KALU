import React from "react";
import { AbsoluteFill } from "remotion";
import { COLORS, SAFE, VIDEO } from "../catalogo";
import { useKaluFrame } from "../qaContext";

const DUST_PARTICLES = Array.from({ length: 24 }, (_, i) => ({
  id: i,
  x: ((i * 173) % 920) + 80,
  y: ((i * 293) % 1500) + 180,
  r: 2 + (i % 4),
  speedY: 0.4 + (i % 5) * 0.18,
  speedX: ((i % 3) - 1) * 0.18,
}));

export const FondoPiso: React.FC = () => {
  const { frame } = useKaluFrame();

  return (
    <AbsoluteFill
      style={{
        background: `linear-gradient(180deg, ${COLORS.bgTop} 0%, ${COLORS.bgBottom} 100%)`,
      }}
    >
      {/* Zona inferior levemente más clara debajo de la línea de piso */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: SAFE.floorY,
          width: VIDEO.width,
          height: VIDEO.height - SAFE.floorY,
          background:
            "linear-gradient(180deg, rgba(255,255,255,0.035) 0%, rgba(16,18,24,0.0) 100%)",
        }}
      />

      {/* Partículas de polvo sutiles al 10% */}
      <svg
        width={VIDEO.width}
        height={VIDEO.height}
        style={{ position: "absolute", inset: 0, opacity: 0.1 }}
      >
        {DUST_PARTICLES.map((p) => {
          const cx = (p.x + frame * p.speedX + VIDEO.width) % VIDEO.width;
          const cy = (p.y - frame * p.speedY + VIDEO.height) % VIDEO.height;
          return <circle key={p.id} cx={cx} cy={cy} r={p.r} fill={COLORS.white} />;
        })}
      </svg>

      {/* Línea de piso 3 px a y = 1150 */}
      <div
        style={{
          position: "absolute",
          left: 0,
          top: SAFE.floorY,
          width: VIDEO.width,
          height: 3,
          backgroundColor: COLORS.floor,
          opacity: 0.55,
        }}
      />
    </AbsoluteFill>
  );
};
