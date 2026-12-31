import React from "react";
import { Easing, interpolate } from "remotion";
import { COLORS } from "../catalogo";

export const CirculoAlerta: React.FC<{
  x: number;
  y: number;
  r?: number;
  frame: number;
}> = ({ x, y, r = 68, frame }) => {
  const pulse = 1 + 0.08 * Math.sin(frame * 0.35);
  return (
    <svg
      width={r * 3}
      height={r * 3}
      viewBox={`${-r * 1.5} ${-r * 1.5} ${r * 3} ${r * 3}`}
      style={{
        position: "absolute",
        left: x - r * 1.5,
        top: y - r * 1.5,
        transform: `scale(${pulse})`,
        pointerEvents: "none",
      }}
    >
      <circle
        cx="0"
        cy="0"
        r={r}
        fill="rgba(229, 57, 53, 0.14)"
        stroke={COLORS.red}
        strokeWidth="8"
        strokeDasharray="18 10"
      />
    </svg>
  );
};

export const FlechaFuerza: React.FC<{
  x: number;
  y: number;
  direction: "right" | "down" | "expand";
  frame: number;
}> = ({ x, y, direction, frame }) => {
  const shift = (frame % 18) * 1.4;
  if (direction === "expand") {
    return (
      <svg
        width="160"
        height="220"
        viewBox="0 0 160 220"
        style={{ position: "absolute", left: x - 80, top: y - 110, pointerEvents: "none" }}
      >
        <path
          d={`M 80 75 L 80 ${25 - shift * 0.5} M 60 ${45 - shift * 0.5} L 80 ${20 - shift * 0.5} L 100 ${45 - shift * 0.5}`}
          stroke={COLORS.green}
          strokeWidth="10"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
        <path
          d={`M 80 145 L 80 ${195 + shift * 0.5} M 60 ${175 + shift * 0.5} L 80 ${200 + shift * 0.5} L 100 ${175 + shift * 0.5}`}
          stroke={COLORS.green}
          strokeWidth="10"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      </svg>
    );
  }

  const rot = direction === "down" ? 90 : 0;
  return (
    <svg
      width="160"
      height="90"
      viewBox="0 0 160 90"
      style={{
        position: "absolute",
        left: x - 80,
        top: y - 45,
        transform: `rotate(${rot}deg) translateX(${shift}px)`,
        pointerEvents: "none",
      }}
    >
      <path
        d="M 15 45 L 125 45 M 98 20 L 132 45 L 98 70"
        stroke={COLORS.red}
        strokeWidth="12"
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
      />
    </svg>
  );
};

export const PolvoParticulas: React.FC<{
  x: number;
  y: number;
  modo: "acumulado" | "expulsado";
  frame: number;
}> = ({ x, y, modo, frame }) => {
  const dots = Array.from({ length: 16 }, (_, i) => i);
  return (
    <svg
      width="420"
      height="220"
      viewBox="0 0 420 220"
      style={{ position: "absolute", left: x, top: y, pointerEvents: "none" }}
    >
      {dots.map((i) => {
        if (modo === "expulsado") {
          const prog = ((frame * 2.4 + i * 7) % 45) / 45;
          const cx = 60 + prog * 310;
          const cy = 110 + Math.sin(i * 1.9 + prog * 5) * (18 + prog * 35);
          const r = 4 + (i % 4) * 2.2;
          return (
            <circle
              key={i}
              cx={cx}
              cy={cy}
              r={r}
              fill={i % 2 === 0 ? "#E2AA70" : "#B8C0CC"}
              opacity={1 - prog * 0.85}
            />
          );
        }
        const fall = ((frame * 1.3 + i * 11) % 30) / 30;
        const cx = 40 + ((i * 23) % 280);
        const cy = 50 + fall * 110;
        return (
          <circle
            key={i}
            cx={cx}
            cy={cy}
            r={4 + (i % 3) * 2}
            fill="#D9A066"
            opacity={0.75}
          />
        );
      })}
    </svg>
  );
};

export const CheckCruzIcon: React.FC<{
  tipo: "check" | "cruz";
  x: number;
  y: number;
  relFrame: number;
}> = ({ tipo, x, y, relFrame }) => {
  if (relFrame < 0) return null;
  const scale = interpolate(relFrame, [0, 7], [0.2, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.back(1.8)),
  });
  return (
    <svg
      width="110"
      height="110"
      viewBox="0 0 110 110"
      style={{
        position: "absolute",
        left: x - 55,
        top: y - 55,
        transform: `scale(${scale})`,
        pointerEvents: "none",
      }}
    >
      <circle
        cx="55"
        cy="55"
        r="50"
        fill={tipo === "check" ? COLORS.green : COLORS.red}
      />
      {tipo === "check" ? (
        <path
          d="M 32 56 L 48 72 L 80 38"
          stroke={COLORS.white}
          strokeWidth="10"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
        />
      ) : (
        <path
          d="M 36 36 L 74 74 M 74 36 L 36 74"
          stroke={COLORS.white}
          strokeWidth="10"
          strokeLinecap="round"
          fill="none"
        />
      )}
    </svg>
  );
};
