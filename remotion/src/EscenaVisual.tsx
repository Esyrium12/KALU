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

  // Escena 1: Pared completa terminando exacto en la línea de piso (574 + 576 = 1150), >= 24 px debajo del gancho
  if (n === 1) {
    const camScale1 = interpolate(sceneFrame, [0, Math.min(54, sceneDurationFrames)], [1.0, 1.03], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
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
          top: 574,
          width: 880,
          height: 576,
          transform: `scale(${camScale1 * transScale}) translateX(${transX}px)`,
          transformOrigin: "center bottom",
        }}
      >
        <EstanteCompletoSVG tiltDeg={tiltDeg} pullOut={pullOut} />
        <FlechaFuerza x={390 + pullOut * 0.4} y={195} direction="right" frame={sceneFrame} />
        <CirculoAlerta x={385} y={275} r={72} frame={sceneFrame} />
      </div>
    );
  }

  // Escena 2: Detalle lateral de mecha 10 mm bailando en boca sobredimensionada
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
          <ParedCorteSVG holeHeight={145} holeIrregular width={600} height={600} />
        </div>
        <div style={{ position: "absolute", left: 220 + drillIn, top: 225 + wobbleY }}>
          <MechaWidiaSVG spinPhase={sceneFrame * 0.28} thick scale={1.42} />
        </div>
        <PolvoParticulas x={430} y={235} modo="acumulado" frame={sceneFrame} />
        <CirculoAlerta x={545} y={315} r={96} frame={sceneFrame} />
      </div>
    );
  }

  // Escena 3: Agujero a pantalla llena con el polvo en primer plano (macro)
  if (n === 3) {
    const dustShift = (sceneFrame * 1.4) % 40;
    const slipX = Math.sin(sceneFrame * 0.22) * 12;

    return (
      <div
        data-qa="dibujo"
        style={{
          position: "absolute",
          left: 60,
          top: 465,
          width: 960,
          height: 620,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <svg width="960" height="620" viewBox="0 0 960 620">
          {/* Pared de ladrillo arriba y abajo ocupando todo el ancho */}
          <rect x="0" y="20" width="960" height="165" rx="16" fill="#8C3B2B" />
          <rect x="0" y="20" width="960" height="70" rx="16" fill="#9E4735" />
          <rect x="0" y="435" width="960" height="165" rx="16" fill="#783022" />
          {/* Fondo oscuro del interior del agujero */}
          <rect x="0" y="185" width="960" height="250" fill="#101218" />
          {/* Capa gruesa de polvo naranja separando arriba y abajo */}
          <rect x="0" y="185" width="960" height="62" fill="#C48B54" />
          <rect x="0" y="373" width="960" height="62" fill="#D9A066" />
          {Array.from({ length: 18 }, (_, i) => {
            const x = ((i * 62 + dustShift) % 940) + 10;
            const y = i % 2 === 0 ? 216 + (i % 3) * 8 : 398 - (i % 3) * 8;
            return <circle key={i} cx={x} cy={y} r={9 + (i % 4) * 3} fill="#F2C185" opacity="0.88" />;
          })}
        </svg>
        {/* Tarugo gigante en primer plano flotando sobre el polvo sin tocar el ladrillo */}
        <div style={{ position: "absolute", left: 190 + slipX, top: 195 }}>
          <TarugoSVG expand={0} slipRatio={0.45} scale={1.75} />
        </div>
      </div>
    );
  }

  // Escena 4: Corte transversal con bloque PESO tirando abajo + grieta + cruz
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
          height: 620,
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

  // Escena 5: Mecha y tarugo grandes uno sobre otro con cota de 8 MM que mide a los dos, y después entran en el mismo eje
  if (n === 5) {
    const showCompare = sceneFrame < 48;
    const drillAdvance = interpolate(sceneFrame, [48, 80, 92], [320, 0, 380], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const holeDepth = interpolate(sceneFrame, [50, 80], [10, 365], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const plugInsert = interpolate(sceneFrame, [84, 114], [310, 0], {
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
          top: 465,
          width: 900,
          height: 640,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        {showCompare ? (
          <>
            {/* Mecha grande arriba */}
            <div style={{ position: "absolute", left: 170, top: 105 }}>
              <MechaWidiaSVG spinPhase={sceneFrame * 0.15} thick={false} scale={1.45} />
            </div>
            {/* Tarugo grande debajo */}
            <div style={{ position: "absolute", left: 205, top: 315 }}>
              <TarugoSVG expand={0} slipRatio={0} scale={1.45} />
            </div>
            {/* Cota vertical de 8 MM midiendo a los dos */}
            <svg width="200" height="440" viewBox="0 0 200 440" style={{ position: "absolute", left: 685, top: 80 }}>
              <line x1="20" y1="80" x2="90" y2="80" stroke={COLORS.blue} strokeWidth="6" />
              <line x1="20" y1="340" x2="90" y2="340" stroke={COLORS.blue} strokeWidth="6" />
              <line x1="60" y1="80" x2="60" y2="340" stroke={COLORS.blue} strokeWidth="6" />
              <polygon points="60,72 48,96 72,96" fill={COLORS.blue} />
              <polygon points="60,348 48,324 72,324" fill={COLORS.blue} />
              <rect x="78" y="178" width="118" height="64" rx="12" fill="#0F2740" stroke={COLORS.blue} strokeWidth="4" />
              <text
                x="137"
                y="222"
                textAnchor="middle"
                fill={COLORS.white}
                fontSize="36"
                fontWeight="900"
                fontFamily="MontserratKALU, sans-serif"
              >
                8 MM
              </text>
            </svg>
          </>
        ) : (
          <>
            {/* Pared que se perfora en el centro (eje y = 340) */}
            <svg width="520" height="540" viewBox="0 0 520 540" style={{ position: "absolute", left: 20, top: 70 }}>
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
            {sceneFrame < 92 && (
              <div style={{ position: "absolute", left: 160 + drillAdvance, top: 275 }}>
                <MechaWidiaSVG spinPhase={sceneFrame * 0.28} thick={false} scale={1.08} />
              </div>
            )}
            {sceneFrame >= 82 && (
              <div style={{ position: "absolute", left: 195 + plugInsert, top: 255 }}>
                <TarugoSVG expand={0} slipRatio={0} scale={1.06} />
              </div>
            )}
            <CheckCruzIcon tipo="check" x={760} y={295} relFrame={disparoRelFrame} />
          </>
        )}
      </div>
    );
  }

  // Escena 6: Vista frontal del agujero (círculo de frente en la pared) mientras sale el polvo
  if (n === 6) {
    const squeeze = Math.max(0, Math.sin(sceneFrame * 0.28));
    const dustOut = interpolate(sceneFrame, [0, 60], [1, 0.1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });

    return (
      <div
        data-qa="dibujo"
        style={{
          position: "absolute",
          left: 80,
          top: 470,
          width: 920,
          height: 620,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        {/* Pared vista de frente con textura de ladrillo y agujero circular central */}
        <svg width="560" height="560" viewBox="0 0 560 560" style={{ position: "absolute", left: 20, top: 25 }}>
          <rect x="0" y="0" width="560" height="560" rx="24" fill="#9AA0AA" />
          <rect x="20" y="20" width="520" height="520" rx="18" fill="#8C3B2B" opacity="0.28" />
          {/* Boca circular del agujero visto de frente */}
          <circle cx="280" cy="280" r="108" fill="#646C7A" />
          <circle cx="280" cy="280" r="88" fill="#101218" />
          {/* Polvo residual dentro del círculo */}
          <circle cx="280" cy="306" r={54 * dustOut} fill="#D9A066" opacity={0.75 * dustOut} />
        </svg>

        {/* Pera sopladora apuntando desde la derecha a la boca frontal */}
        <div style={{ position: "absolute", left: 480, top: 210 }}>
          <PeraSopladoraSVG squeeze={squeeze} scale={1.28} />
        </div>
        <PolvoParticulas x={260} y={195} modo="expulsado" frame={sceneFrame} />
        <CheckCruzIcon tipo="check" x={790} y={135} relFrame={disparoRelFrame} />
      </div>
    );
  }

  // Escena 7: Ladrillo hueco con cámaras cerámicas + tarugo gris con aletas abiertas detrás del tabique
  if (n === 7) {
    const knot = interpolate(sceneFrame, [10, 60], [0, 1], {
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
          top: 470,
          width: 900,
          height: 620,
          transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
        }}
      >
        <div style={{ position: "absolute", left: 0, top: 20 }}>
          <LadrilloHuecoSVG width={560} height={540} />
        </div>
        <div style={{ position: "absolute", left: 215, top: 155 }}>
          <TarugoUniversalSVG knotProgress={knot} scale={1.12} />
        </div>
        <FlechaFuerza x={320} y={290} direction="expand" frame={sceneFrame} />
        <CheckCruzIcon tipo="check" x={765} y={175} relFrame={disparoRelFrame} />
      </div>
    );
  }

  // Escena 8: Corte transversal con tornillo al fondo y aletas apretando directo contra el ladrillo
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
        top: 475,
        width: 860,
        height: 620,
        transform: `scale(${camScale * transScale}) translateX(${transX}px)`,
      }}
    >
      <div style={{ position: "absolute", left: 10, top: 20 }}>
        <ParedCorteSVG holeHeight={82} dustAmount={0} width={520} height={540} />
      </div>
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
