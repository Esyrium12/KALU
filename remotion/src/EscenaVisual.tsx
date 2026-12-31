import React from "react";
import { Easing, interpolate } from "remotion";
import { COLORS, EscenaSpec } from "./catalogo";
import {
  CheckCruzIcon,
  CirculoAlerta,
  FlechaFuerza,
  PolvoParticulas,
} from "./efectos/Efectos2D";
import {
  EstanteCompletoSVG,
  LadrilloHuecoSVG,
  MechaWidiaSVG,
  ParedCorteSVG,
  PeraSopladoraSVG,
  TarugoSVG,
  TarugoUniversalSVG,
  TornilloSVG,
} from "./objetos/Piezas2D";

interface EscenaVisualProps {
  escena: EscenaSpec;
  sceneFrame: number;
  globalFrame: number;
  sceneDurationFrames: number;
  disparoRelFrame: number;
}

export const EscenaVisual: React.FC<EscenaVisualProps> = ({
  escena,
  sceneFrame,
  globalFrame,
  sceneDurationFrames,
  disparoRelFrame,
}) => {
  const n = escena.n;

  const camScale =
    n % 2 === 1
      ? interpolate(sceneFrame, [0, Math.min(54, sceneDurationFrames)], [1.04, 1.0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : interpolate(sceneFrame, [0, Math.min(54, sceneDurationFrames)], [1.0, 1.04], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });

  let transX = 0;
  let transScale = 1;
  let flashOpacity = 0;
  if (escena.transicion === "barrido") {
    transX = interpolate(sceneFrame, [0, 6], [110, 0], {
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

  // Escena 1: Composición 1 — Pared completa + estante inclinándose (>= 60% de pantalla)
  if (n === 1) {
    const pullOut = interpolate(sceneFrame, [2, 68], [0, 110], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });
    const tiltDeg = interpolate(sceneFrame, [4, 68], [0, 11], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });

    return (
      <div
        data-qa="dibujo"
        style={{
          position: "absolute",
          left: 100,
          top: 568,
          width: 880,
          height: 560,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <EstanteCompletoSVG tiltDeg={tiltDeg} pullOut={pullOut} />
        <FlechaFuerza x={390 + pullOut * 0.4} y={205} direction="right" frame={sceneFrame} />
        <CirculoAlerta x={385} y={285} r={72} frame={sceneFrame} />
      </div>
    );
  }

  // Escena 2: Composición 2 — Detalle del agujero a pantalla llena (entra más abajo hasta que se va el gancho)
  if (n === 2) {
    const hookClearOffset = globalFrame <= 98 ? 115 : 0;
    const drillIn = interpolate(sceneFrame, [0, 42], [170, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });
    const wobbleY = Math.sin(sceneFrame * 0.55) * 18;

    return (
      <div
        data-qa="dibujo"
        style={{
          position: "absolute",
          left: 60,
          top: 455 + hookClearOffset,
          width: 960,
          height: 580,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 10, top: 20 }}>
          <ParedCorteSVG holeHeight={145} holeIrregular width={600} height={620} />
        </div>
        <div style={{ position: "absolute", left: 220 + drillIn, top: 235 + wobbleY }}>
          <MechaWidiaSVG spinPhase={sceneFrame * 0.28} thick scale={1.42} />
        </div>
        <PolvoParticulas x={430} y={245} modo="acumulado" frame={sceneFrame} />
        <CirculoAlerta x={545} y={325} r={96} frame={sceneFrame} />
      </div>
    );
  }

  // Escena 3: Composición 3 — Corte + Lupa con zoom real 2.2x de ladrillo, polvo y tarugo
  if (n === 3) {
    const dustFill = interpolate(sceneFrame, [0, 50], [0.4, 1.0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });

    return (
      <div
        data-qa="dibujo"
        style={{
          position: "absolute",
          left: 90,
          top: 475,
          width: 900,
          height: 640,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 0, top: 30 }}>
          <ParedCorteSVG holeHeight={106} dustAmount={dustFill} width={500} height={520} />
        </div>
        <div style={{ position: "absolute", left: 165, top: 214 }}>
          <TarugoSVG expand={0} slipRatio={0.4} scale={1.04} />
        </div>
        <PolvoParticulas x={130} y={185} modo="acumulado" frame={sceneFrame} />

        {/* Lupa con vista ampliada 2.2x real dentro del lente */}
        <svg
          width="360"
          height="360"
          viewBox="0 0 360 360"
          style={{ position: "absolute", left: 500, top: 185, overflow: "visible" }}
        >
          <defs>
            <clipPath id="lupaClip">
              <circle cx="155" cy="155" r="136" />
            </clipPath>
          </defs>
          <circle cx="155" cy="155" r="140" fill="#101218" />
          <g clipPath="url(#lupaClip)">
            {/* Pared de ladrillo ampliada arriba y abajo */}
            <rect x="0" y="0" width="320" height="82" fill="#8C3B2B" />
            <rect x="0" y="228" width="320" height="100" fill="#8C3B2B" />
            {/* Capa gruesa de polvo naranja separando el tarugo */}
            <rect x="0" y="82" width="320" height="44" fill="#D9A066" />
            <rect x="0" y="186" width="320" height="42" fill="#D9A066" />
            {[25, 65, 110, 155, 200, 245, 285].map((gx, i) => (
              <circle
                key={gx}
                cx={gx + ((sceneFrame * 0.6 + i * 7) % 14)}
                cy={i % 2 === 0 ? 104 : 207}
                r={7 + (i % 3) * 2}
                fill="#F0BE86"
              />
            ))}
            {/* Cuerpo del tarugo ampliado flotando sobre el polvo */}
            <rect x="10" y="128" width="290" height="56" rx="10" fill="#8B93A1" />
            <polygon points="70,128 92,108 106,128" fill="#AEB6C4" />
            <polygon points="160,128 182,108 196,128" fill="#AEB6C4" />
            <polygon points="245,128 267,108 281,128" fill="#AEB6C4" />
          </g>
          <circle
            cx="155"
            cy="155"
            r="138"
            fill="none"
            stroke={COLORS.gold}
            strokeWidth="12"
          />
          <line
            x1="255"
            y1="255"
            x2="335"
            y2="335"
            stroke={COLORS.gold}
            strokeWidth="22"
            strokeLinecap="round"
          />
        </svg>
      </div>
    );
  }

  // Escena 4: Consecuencia — Carga vertical tirando hacia abajo + grieta + cruz
  if (n === 4) {
    const dropY = interpolate(sceneFrame, [10, 72], [0, 44], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const crack = interpolate(sceneFrame, [12, 68], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });

    return (
      <div
        data-qa="dibujo"
        style={{
          position: "absolute",
          left: 110,
          top: 485,
          width: 860,
          height: 640,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 10, top: 20 }}>
          <ParedCorteSVG
            holeHeight={112}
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
            top: 210 + dropY,
            transform: `rotate(${dropY * 0.25}deg)`,
          }}
        >
          <TarugoSVG expand={0} slipRatio={1} scale={1.08} />
          <div style={{ position: "absolute", left: 72, top: 18 }}>
            <TornilloSVG spinPhase={sceneFrame * 0.35} scale={1.08} />
          </div>
        </div>
        {/* Bloque de peso colgando */}
        <div
          style={{
            position: "absolute",
            left: 600,
            top: 340 + dropY,
            width: 140,
            height: 110,
            backgroundColor: "#48505E",
            border: `4px solid ${COLORS.red}`,
            borderRadius: 14,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontFamily: "MontserratKALU, sans-serif",
            fontWeight: 900,
            fontSize: 34,
            color: COLORS.white,
          }}
        >
          PESO
        </div>
        <FlechaFuerza x={775} y={395 + dropY * 0.5} direction="down" frame={sceneFrame} />
        <CheckCruzIcon tipo="cruz" x={760} y={175} relFrame={disparoRelFrame} />
      </div>
    );
  }

  // Escena 5: Composición 4 — Lado a lado 8 MM = 8 MM -> mecha centrada abre agujero -> entra tarugo justo
  if (n === 5) {
    // Fase A (0..38): mecha centrada abre el agujero desde x=490 hacia la izquierda
    // Fase B (38..95): mecha sale y tarugo entra justo al ras en el agujero recién abierto
    const drillAdvance = interpolate(sceneFrame, [0, 36, 52], [320, 0, 380], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const holeDepth = interpolate(sceneFrame, [4, 36], [10, 365], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const plugInsert = interpolate(sceneFrame, [44, 82], [310, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });

    return (
      <div
        data-qa="dibujo"
        style={{
          position: "absolute",
          left: 100,
          top: 475,
          width: 880,
          height: 640,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        {/* Pared maciza que se va perforando dinámicamente */}
        <svg width="520" height="540" viewBox="0 0 520 540" style={{ position: "absolute", left: 10, top: 70 }}>
          <rect x="0" y="20" width="440" height="500" rx="18" fill="#8C3B2B" />
          <rect x="430" y="20" width="60" height="500" rx="8" fill="#9AA0AA" />
          <rect
            x={490 - holeDepth}
            y="227"
            width={holeDepth}
            height="86"
            rx="8"
            fill="#101218"
          />
        </svg>

        {/* Mecha centrada en el mismo eje (y=340) abriendo el agujero */}
        {sceneFrame < 52 && (
          <div style={{ position: "absolute", left: 150 + drillAdvance, top: 275 }}>
            <MechaWidiaSVG spinPhase={sceneFrame * 0.28} thick={false} scale={1.08} />
          </div>
        )}

        {/* Tarugo entrando en ese mismo eje (y=340) al agujero recién perforado */}
        {sceneFrame >= 40 && (
          <div style={{ position: "absolute", left: 185 + plugInsert, top: 255 }}>
            <TarugoSVG expand={0} slipRatio={0} scale={1.06} />
          </div>
        )}

        {/* Comparativa de cota arriba a la derecha */}
        <div
          style={{
            position: "absolute",
            left: 550,
            top: 85,
            width: 300,
            backgroundColor: "#1B1F28",
            border: `3px solid ${COLORS.blue}`,
            borderRadius: 16,
            padding: "16px 20px",
            textAlign: "center",
          }}
        >
          <div
            style={{
              fontFamily: "MontserratKALU, sans-serif",
              fontWeight: 900,
              fontSize: 38,
              color: COLORS.white,
            }}
          >
            8 MM = 8 MM
          </div>
        </div>

        <CheckCruzIcon tipo="check" x={760} y={460} relFrame={disparoRelFrame} />
      </div>
    );
  }

  // Escena 6: Composición 2 — Detalle agujero + Pera sopladora expulsando polvo
  if (n === 6) {
    const squeeze = Math.max(0, Math.sin(sceneFrame * 0.28));
    const dustRemain = interpolate(sceneFrame, [0, 60], [0.95, 0.0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });

    return (
      <div
        data-qa="dibujo"
        style={{
          position: "absolute",
          left: 80,
          top: 485,
          width: 920,
          height: 640,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 0, top: 20 }}>
          <ParedCorteSVG holeHeight={92} dustAmount={dustRemain} width={540} height={560} />
        </div>
        <div style={{ position: "absolute", left: 445, top: 195 }}>
          <PeraSopladoraSVG squeeze={squeeze} scale={1.28} />
        </div>
        <PolvoParticulas x={360} y={190} modo="expulsado" frame={sceneFrame} />
        <CheckCruzIcon tipo="check" x={780} y={135} relFrame={disparoRelFrame} />
      </div>
    );
  }

  // Escena 7: Composición 5 — Ladrillo hueco con cámaras cerámicas y tarugo universal anudando
  if (n === 7) {
    const knot = interpolate(sceneFrame, [10, 64], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.out(Easing.cubic),
    });

    return (
      <div
        data-qa="dibujo"
        style={{
          position: "absolute",
          left: 90,
          top: 480,
          width: 900,
          height: 640,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 0, top: 20 }}>
          <LadrilloHuecoSVG width={560} height={540} />
        </div>
        <div style={{ position: "absolute", left: 225, top: 175 }}>
          <TarugoUniversalSVG knotProgress={knot} scale={1.12} />
        </div>
        <FlechaFuerza x={320} y={290} direction="expand" frame={sceneFrame} />
        <CheckCruzIcon tipo="check" x={765} y={175} relFrame={disparoRelFrame} />
      </div>
    );
  }

  // Escena 8: Secreto — Tornillo al fondo y aletas apretando directamente contra el ladrillo
  const screwIn = interpolate(sceneFrame, [0, 48], [130, -10], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  const expand = interpolate(sceneFrame, [10, 52], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

  return (
    <div
      data-qa="dibujo"
      style={{
        position: "absolute",
        left: 110,
        top: 485,
        width: 860,
        height: 640,
        transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
      }}
    >
      <div style={{ position: "absolute", left: 10, top: 20 }}>
        <ParedCorteSVG holeHeight={82} dustAmount={0} width={520} height={540} />
      </div>
      {/* Scale 1.24 asegura que con expand=1 las aletas toquen y muerdan el ladrillo sin aire */}
      <div style={{ position: "absolute", left: 155, top: 192 }}>
        <TarugoSVG expand={expand} slipRatio={0} scale={1.24} />
        <div style={{ position: "absolute", left: 45 + screwIn, top: 26 }}>
          <TornilloSVG spinPhase={sceneFrame * 0.25} scale={1.22} />
        </div>
      </div>
      <FlechaFuerza x={305} y={290} direction="expand" frame={sceneFrame} />
      <CheckCruzIcon tipo="check" x={760} y={165} relFrame={disparoRelFrame} />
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
