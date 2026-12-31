import React from "react";
import { Easing, interpolate } from "remotion";
import { COLORS, EscenaSpec, SAFE } from "./catalogo";
import {
  CheckCruzIcon,
  CirculoAlerta,
  FlechaFuerza,
  PolvoParticulas,
} from "./efectos/Efectos2D";
import {
  MechaWidiaSVG,
  ParedCorteSVG,
  PeraSopladoraSVG,
  TarugoSVG,
  TornilloSVG,
} from "./objetos/Piezas2D";

interface EscenaVisualProps {
  escena: EscenaSpec;
  sceneFrame: number;
  sceneDurationFrames: number;
  disparoRelFrame: number;
}

export const EscenaVisual: React.FC<EscenaVisualProps> = ({
  escena,
  sceneFrame,
  sceneDurationFrames,
  disparoRelFrame,
}) => {
  const n = escena.n;

  // Zoom de cámara continuo (1.00 <-> 1.06 en ~54 cuadros)
  const camScale =
    n % 2 === 1
      ? interpolate(sceneFrame, [0, Math.min(54, sceneDurationFrames)], [1.05, 1.0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : interpolate(sceneFrame, [0, Math.min(54, sceneDurationFrames)], [1.0, 1.05], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });

  // Transición de entrada según catálogo (en cuadros a 30 fps)
  let transX = 0;
  let transScale = 1;
  let flashOpacity = 0;
  if (escena.transicion === "barrido") {
    transX = interpolate(sceneFrame, [0, 6], [120, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });
  } else if (escena.transicion === "zoom") {
    transScale = interpolate(sceneFrame, [0, 8], [0.92, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });
  } else if (escena.transicion === "destello") {
    flashOpacity = interpolate(sceneFrame, [0, 4], [0.35, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
  }

  // Escena 1 (0–3 s): Protagonista >= 60% del ancho (>= 648 px) y movimiento físico < 0.5 s
  if (n === 1) {
    const pullOut = interpolate(sceneFrame, [2, 68], [0, 165], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });
    const droopDeg = interpolate(sceneFrame, [10, 68], [0, 11], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });

    return (
      <div
        style={{
          position: "absolute",
          left: 80,
          top: 605,
          width: 920,
          height: 580,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
          transformOrigin: "center center",
        }}
      >
        <div style={{ position: "absolute", left: 20, top: 20 }}>
          <ParedCorteSVG holeHeight={116} holeIrregular width={540} height={540} />
        </div>

        {/* Tarugo + Tornillo deslizándose hacia afuera desde t=0.07s */}
        <div
          style={{
            position: "absolute",
            left: 250 + pullOut,
            top: 225,
            transform: `rotate(${droopDeg}deg)`,
            transformOrigin: "left center",
          }}
        >
          <TarugoSVG expand={0} slipRatio={0.85} scale={1.15} />
          <div style={{ position: "absolute", left: 75, top: 20 }}>
            <TornilloSVG spinPhase={sceneFrame * 0.04} scale={1.15} />
          </div>
        </div>

        <FlechaFuerza x={690 + pullOut * 0.4} y={185} direction="right" frame={sceneFrame} />
        <CirculoAlerta x={485} y={310} r={78} frame={sceneFrame} />
      </div>
    );
  }

  // Escena 2: Mecha 10 mm perforando con juego lateral en agujero grande
  if (n === 2) {
    const drillIn = interpolate(sceneFrame, [0, 42], [190, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });
    const wobbleY = Math.sin(sceneFrame * 0.55) * 14;

    return (
      <div
        style={{
          position: "absolute",
          left: 110,
          top: 500,
          width: 860,
          height: 620,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 10, top: 30 }}>
          <ParedCorteSVG holeHeight={126} holeIrregular width={520} height={540} />
        </div>
        <div
          style={{
            position: "absolute",
            left: 165 + drillIn,
            top: 235 + wobbleY,
          }}
        >
          <MechaWidiaSVG spinPhase={sceneFrame * 0.28} thick scale={1.18} />
        </div>
        <PolvoParticulas x={350} y={240} modo="acumulado" frame={sceneFrame} />
        <CirculoAlerta x={465} y={300} r={82} frame={sceneFrame} />
      </div>
    );
  }

  // Escena 3: Física — Polvo acumulado formando capa separadora + lupa
  if (n === 3) {
    const dustFill = interpolate(sceneFrame, [0, 50], [0.3, 1.0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });

    return (
      <div
        style={{
          position: "absolute",
          left: 110,
          top: 500,
          width: 860,
          height: 620,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 10, top: 30 }}>
          <ParedCorteSVG holeHeight={104} dustAmount={dustFill} width={520} height={540} />
        </div>
        <div style={{ position: "absolute", left: 185, top: 222 }}>
          <TarugoSVG expand={0} slipRatio={0.4} scale={1.08} />
        </div>
        <PolvoParticulas x={150} y={195} modo="acumulado" frame={sceneFrame} />

        {/* Lupa de microscopía sobre la capa de polvo */}
        <svg
          width="210"
          height="210"
          viewBox="0 0 210 210"
          style={{ position: "absolute", left: 320, top: 230 }}
        >
          <circle
            cx="90"
            cy="90"
            r="72"
            fill="rgba(217, 160, 102, 0.14)"
            stroke={COLORS.gold}
            strokeWidth="8"
          />
          <line
            x1="142"
            y1="142"
            x2="195"
            y2="195"
            stroke={COLORS.gold}
            strokeWidth="14"
            strokeLinecap="round"
          />
        </svg>
      </div>
    );
  }

  // Escena 4: Consecuencia — Gira en falso, grieta y cede hacia abajo
  if (n === 4) {
    const dropY = interpolate(sceneFrame, [12, 75], [0, 38], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const crack = interpolate(sceneFrame, [15, 70], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });

    return (
      <div
        style={{
          position: "absolute",
          left: 110,
          top: 500,
          width: 860,
          height: 620,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 10, top: 30 }}>
          <ParedCorteSVG
            holeHeight={110}
            dustAmount={0.95}
            crackProgress={crack}
            width={520}
            height={540}
          />
        </div>
        <div
          style={{
            position: "absolute",
            left: 220,
            top: 220 + dropY,
            transform: `rotate(${dropY * 0.25}deg)`,
          }}
        >
          <TarugoSVG expand={0} slipRatio={1} scale={1.08} />
          <div style={{ position: "absolute", left: 72, top: 18 }}>
            <TornilloSVG spinPhase={sceneFrame * 0.35} scale={1.08} />
          </div>
        </div>
        <FlechaFuerza x={690} y={365} direction="down" frame={sceneFrame} />
        <CheckCruzIcon tipo="cruz" x={760} y={190} relFrame={disparoRelFrame} />
      </div>
    );
  }

  // Escena 5: Solución 1 — Tarugo 8 mm + Mecha 8 mm alineados sin juego
  if (n === 5) {
    const insertX = interpolate(sceneFrame, [0, 48], [130, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });

    return (
      <div
        style={{
          position: "absolute",
          left: 110,
          top: 500,
          width: 860,
          height: 620,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 10, top: 30 }}>
          <ParedCorteSVG holeHeight={86} width={520} height={540} />
        </div>
        <div style={{ position: "absolute", left: 180 + insertX, top: 195 }}>
          <MechaWidiaSVG spinPhase={sceneFrame * 0.25} thick={false} scale={1.12} />
        </div>
        <div style={{ position: "absolute", left: 535, top: 360 }}>
          <TarugoSVG expand={0} slipRatio={0} scale={0.95} />
        </div>
        <CheckCruzIcon tipo="check" x={760} y={175} relFrame={disparoRelFrame} />
      </div>
    );
  }

  // Escena 6: Solución 2 — Pera sopladora expulsando el polvo del orificio
  if (n === 6) {
    const squeeze = Math.max(0, Math.sin(sceneFrame * 0.25));
    const dustRemain = interpolate(sceneFrame, [0, 60], [0.95, 0.0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });

    return (
      <div
        style={{
          position: "absolute",
          left: 110,
          top: 500,
          width: 860,
          height: 620,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 10, top: 30 }}>
          <ParedCorteSVG holeHeight={88} dustAmount={dustRemain} width={520} height={540} />
        </div>
        <div style={{ position: "absolute", left: 450, top: 205 }}>
          <PeraSopladoraSVG squeeze={squeeze} scale={1.15} />
        </div>
        <PolvoParticulas x={350} y={195} modo="expulsado" frame={sceneFrame} />
        <CheckCruzIcon tipo="check" x={760} y={155} relFrame={disparoRelFrame} />
      </div>
    );
  }

  // Escena 7: Ladrillo hueco — Perforación suave sin percutor para no romper tabiques
  if (n === 7) {
    const drillIn = interpolate(sceneFrame, [0, 50], [160, 10], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });

    return (
      <div
        style={{
          position: "absolute",
          left: 110,
          top: 500,
          width: 860,
          height: 620,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 10, top: 30 }}>
          <ParedCorteSVG holeHeight={86} width={520} height={540} />
          {/* Cámaras huecas del ladrillo cerámico */}
          <rect x="65" y="75" width="120" height="75" rx="10" fill="#181B22" opacity="0.85" />
          <rect x="235" y="75" width="120" height="75" rx="10" fill="#181B22" opacity="0.85" />
          <rect x="65" y="395" width="120" height="75" rx="10" fill="#181B22" opacity="0.85" />
          <rect x="235" y="395" width="120" height="75" rx="10" fill="#181B22" opacity="0.85" />
        </div>
        <div style={{ position: "absolute", left: 175 + drillIn, top: 242 }}>
          <MechaWidiaSVG spinPhase={sceneFrame * 0.22} thick={false} scale={1.12} />
        </div>
        <CheckCruzIcon tipo="check" x={760} y={175} relFrame={disparoRelFrame} />
      </div>
    );
  }

  // Escena 8: Secreto — Tornillo entra, expande aletas del tarugo y muerde firme
  const screwIn = interpolate(sceneFrame, [0, 48], [130, -10], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const expand = interpolate(sceneFrame, [12, 55], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

  return (
    <div
      style={{
        position: "absolute",
        left: 110,
        top: 500,
        width: 860,
        height: 620,
        transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
      }}
    >
      <div style={{ position: "absolute", left: 10, top: 30 }}>
        <ParedCorteSVG holeHeight={88} dustAmount={0} width={520} height={540} />
      </div>
      <div style={{ position: "absolute", left: 175, top: 215 }}>
        <TarugoSVG expand={expand} slipRatio={0} scale={1.1} />
        <div style={{ position: "absolute", left: 40 + screwIn, top: 22 }}>
          <TornilloSVG spinPhase={sceneFrame * 0.25} scale={1.1} />
        </div>
      </div>
      <FlechaFuerza x={295} y={300} direction="expand" frame={sceneFrame} />
      <CheckCruzIcon tipo="check" x={760} y={175} relFrame={disparoRelFrame} />
      {flashOpacity > 0 && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            backgroundColor: COLORS.white,
            opacity: flashOpacity,
            pointerEvents: "none",
          }}
        />
      )}
    </div>
  );
};
