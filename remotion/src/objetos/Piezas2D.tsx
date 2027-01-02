import React from "react";
import { COLORS } from "../catalogo";

interface ParedCorteProps {
  holeHeight?: number;
  holeIrregular?: boolean;
  dustAmount?: number; // 0..1
  crackProgress?: number; // 0..1
  width?: number;
  height?: number;
}

/**
 * Corte transversal de pared de ladrillo + revoque (2D plano, 3 tonos, sin contorno negro grueso).
 * El orificio horizontal entra desde la derecha hacia la izquierda.
 */
export const ParedCorteSVG: React.FC<ParedCorteProps> = ({
  holeHeight = 90,
  holeIrregular = false,
  dustAmount = 0,
  crackProgress = 0,
  width = 520,
  height = 540,
}) => {
  const holeTop = 270 - holeHeight / 2;
  const holeBottom = 270 + holeHeight / 2;

  return (
    <svg width={width} height={height} viewBox="0 0 520 540">
      {/* Ladrillo base (3 tonos terracota limpios) */}
      <rect x="0" y="20" width="440" height="500" rx="18" fill="#8C3B2B" />
      <rect x="0" y="20" width="440" height="150" rx="18" fill="#9E4735" />
      <rect x="0" y="370" width="440" height="150" rx="18" fill="#783022" />

      {/* Juntas de mortero sutiles */}
      <rect x="0" y="168" width="440" height="12" fill="#686F7A" opacity="0.45" />
      <rect x="0" y="360" width="440" height="12" fill="#686F7A" opacity="0.45" />

      {/* Revoque exterior derecho */}
      <rect x="430" y="20" width="60" height="500" rx="8" fill="#9AA0AA" />
      <rect x="470" y="20" width="20" height="500" rx="4" fill="#B6BCC6" />

      {/* Cavidad / Orificio */}
      {holeIrregular ? (
        <path
          d={`M 490 ${holeTop - 16} L 340 ${holeTop - 6} L 120 ${holeTop + 4} L 105 270 L 120 ${holeBottom - 4} L 340 ${holeBottom + 12} L 490 ${holeBottom + 20} Z`}
          fill="#101218"
        />
      ) : (
        <path
          d={`M 490 ${holeTop} L 125 ${holeTop} L 105 270 L 125 ${holeBottom} L 490 ${holeBottom} Z`}
          fill="#101218"
        />
      )}

      {/* Capa de polvo acumulada dentro del orificio */}
      {dustAmount > 0 && (
        <g opacity={Math.min(1, dustAmount)}>
          <path
            d={`M 488 ${holeBottom - 2} L 126 ${holeBottom - 2} L 116 270 L 126 ${holeBottom - 18 * dustAmount} L 488 ${holeBottom - 16 * dustAmount} Z`}
            fill="#D9A066"
          />
          <path
            d={`M 488 ${holeTop + 2} L 135 ${holeTop + 2} L 135 ${holeTop + 12 * dustAmount} L 488 ${holeTop + 10 * dustAmount} Z`}
            fill="#C48B54"
          />
        </g>
      )}

      {/* Grieta en el borde cuando falla */}
      {crackProgress > 0 && (
        <path
          d={`M 465 ${holeBottom} L 445 ${holeBottom + 36 * crackProgress} L 470 ${holeBottom + 66 * crackProgress} L 440 ${holeBottom + 95 * crackProgress}`}
          stroke={COLORS.red}
          strokeWidth="6"
          strokeLinecap="round"
          fill="none"
          opacity={Math.min(1, crackProgress * 1.2)}
        />
      )}
    </svg>
  );
};

interface TarugoSVGProps {
  expand?: number; // 0..1
  slipRatio?: number; // 0..1 visual warning tint
  scale?: number;
}

/** Tarugo de nylon 2D plano (3 tonos gris/naranja KALU) con aletas que se expanden. */
export const TarugoSVG: React.FC<TarugoSVGProps> = ({
  expand = 0,
  slipRatio = 0,
  scale = 1,
}) => {
  const spread = expand * 22;
  const bodyColor = slipRatio > 0.5 ? "#D9534F" : "#8B93A1";
  const lightColor = slipRatio > 0.5 ? "#F07874" : "#AEB6C4";
  const darkColor = slipRatio > 0.5 ? "#A93835" : "#646C7A";

  return (
    <svg
      width={320 * scale}
      height={160 * scale}
      viewBox="0 0 320 160"
      style={{ overflow: "visible" }}
    >
      {/* Aleta superior que abre hacia arriba */}
      <path
        d={`M 270 54 L 30 ${54 - spread} L 20 ${68 - spread} L 270 74 Z`}
        fill={lightColor}
      />
      {/* Aleta inferior que abre hacia abajo */}
      <path
        d={`M 270 106 L 30 ${106 + spread} L 20 ${92 + spread} L 270 86 Z`}
        fill={darkColor}
      />
      {/* Cuerpo central con dientes de agarre */}
      <rect x="45" y="64" width="230" height="32" rx="6" fill={bodyColor} />
      {[80, 125, 170, 215].map((x) => (
        <polygon
          key={x}
          points={`${x},64 ${x + 14},50 ${x + 22},64`}
          fill={lightColor}
        />
      ))}
      {[80, 125, 170, 215].map((x) => (
        <polygon
          key={`b-${x}`}
          points={`${x},96 ${x + 14},110 ${x + 22},96`}
          fill={darkColor}
        />
      ))}
      {/* Tope/collar del tarugo */}
      <rect x="272" y="42" width="22" height="76" rx="6" fill={COLORS.orange} />
    </svg>
  );
};

interface TornilloSVGProps {
  spinPhase?: number;
  scale?: number;
}

/** Tornillo de acero 2D plano con rosca animable por fase. */
export const TornilloSVG: React.FC<TornilloSVGProps> = ({
  spinPhase = 0,
  scale = 1,
}) => {
  const threadShift = (spinPhase % 1) * 18;
  return (
    <svg
      width={340 * scale}
      height={120 * scale}
      viewBox="0 0 340 120"
      style={{ overflow: "visible" }}
    >
      {/* Vástago */}
      <polygon points="20,60 55,44 290,44 290,76 55,76" fill="#B8C0CC" />
      <polygon points="20,60 55,44 290,44 290,56 55,56" fill="#DCE2EC" />
      {/* Hilos de rosca */}
      {Array.from({ length: 11 }, (_, i) => {
        const x = 58 + i * 19 + threadShift;
        if (x > 265) return null;
        return (
          <line
            key={i}
            x1={x}
            y1="40"
            x2={x - 8}
            y2="80"
            stroke="#596270"
            strokeWidth="6"
            strokeLinecap="round"
          />
        );
      })}
      {/* Cabeza del tornillo */}
      <polygon points="290,26 322,20 322,100 290,94" fill="#9AA3B2" />
      <rect x="316" y="20" width="12" height="80" rx="4" fill="#DCE2EC" />
    </svg>
  );
};

interface MechaSVGProps {
  spinPhase?: number;
  thick?: boolean;
  scale?: number;
}

/** Mecha de widia 2D plana con espiral que gira. */
export const MechaWidiaSVG: React.FC<MechaSVGProps> = ({
  spinPhase = 0,
  thick = false,
  scale = 1,
}) => {
  const h = thick ? 56 : 42;
  const top = 60 - h / 2;
  const shift = (spinPhase % 1) * 28;
  return (
    <svg
      width={360 * scale}
      height={120 * scale}
      viewBox="0 0 360 120"
      style={{ overflow: "visible" }}
    >
      {/* Cuerpo cilíndrico */}
      <rect x="44" y={top} width="290" height={h} rx="6" fill="#858E9C" />
      <rect x="44" y={top} width="290" height={h * 0.35} rx="4" fill="#B5BDC9" />
      {/* Punta de carburo (widia) */}
      <polygon
        points={`14,60 48,${top - 4} 48,${top + h + 4}`}
        fill={COLORS.gold}
      />
      {/* Canal helicoidal */}
      {Array.from({ length: 8 }, (_, i) => {
        const x = 60 + i * 32 + shift;
        if (x > 315) return null;
        return (
          <line
            key={i}
            x1={x}
            y1={top + 2}
            x2={x - 18}
            y2={top + h - 2}
            stroke="#3B424D"
            strokeWidth="9"
            strokeLinecap="round"
          />
        );
      })}
    </svg>
  );
};

interface PeraSopladoraSVGProps {
  squeeze?: number; // 0..1
  scale?: number;
}

/** Pera sopladora 2D plana (naranja KALU + boquilla metálica). */
export const PeraSopladoraSVG: React.FC<PeraSopladoraSVGProps> = ({
  squeeze = 0,
  scale = 1,
}) => {
  const squashY = 1 - squeeze * 0.24;
  return (
    <svg
      width={320 * scale}
      height={180 * scale}
      viewBox="0 0 320 180"
      style={{ overflow: "visible" }}
    >
      {/* Boquilla fina */}
      <rect x="18" y="82" width="110" height="16" rx="6" fill="#B5BDC9" />
      <rect x="18" y="82" width="110" height="6" rx="3" fill="#E3E8F0" />
      {/* Bulbo flexible */}
      <g transform={`translate(215, 90) scale(1, ${squashY}) translate(-215, -90)`}>
        <ellipse cx="215" cy="90" rx="86" ry="62" fill={COLORS.orange} />
        <ellipse cx="205" cy="70" rx="54" ry="26" fill="#FF8533" opacity="0.65" />
      </g>
    </svg>
  );
};

/** Pared completa con estante de madera que termina justo en la línea de piso (Escena 1). */
export const EstanteCompletoSVG: React.FC<{
  tiltDeg: number;
  pullOut: number;
}> = ({ tiltDeg, pullOut }) => {
  return (
    <svg width="880" height="576" viewBox="0 0 880 576" style={{ overflow: "visible" }}>
      {/* Pared completa a la izquierda terminando exacto en y=576 (y=1150 global) */}
      <rect x="0" y="0" width="360" height="576" rx="14" fill="#8C3B2B" />
      <rect x="0" y="0" width="360" height="185" rx="14" fill="#9E4735" />
      <rect x="0" y="390" width="360" height="186" rx="10" fill="#783022" />
      <rect x="0" y="185" width="360" height="12" fill="#686F7A" opacity="0.45" />
      <rect x="0" y="382" width="360" height="12" fill="#686F7A" opacity="0.45" />
      {/* Revoque */}
      <rect x="344" y="0" width="46" height="576" rx="6" fill="#9AA0AA" />
      {/* Orificio donde sale el tarugo */}
      <rect x="170" y="245" width="220" height="64" rx="10" fill="#101218" />

      {/* Estante + ménsula + caja inclinándose */}
      <g transform={`translate(390, 280) rotate(${tiltDeg})`}>
        <polygon points="0,0 190,0 190,26 28,26 28,150 0,150" fill="#646C7A" />
        <rect x="0" y="-34" width="430" height="36" rx="8" fill="#C98A4B" />
        <rect x="0" y="-34" width="430" height="12" rx="6" fill="#DEA366" />
        <rect x="115" y="-134" width="180" height="100" rx="12" fill={COLORS.orange} />
        <rect x="165" y="-154" width="80" height="20" rx="6" fill="#9AA3B2" />
      </g>

      {/* Tarugo + tornillo deslizándose fuera del revoque */}
      <g transform={`translate(${215 + pullOut}, 225) rotate(${tiltDeg * 0.7})`}>
        <TarugoSVG expand={0} slipRatio={0.9} scale={0.78} />
        <g transform="translate(55, 16)">
          <TornilloSVG spinPhase={0} scale={0.78} />
        </g>
      </g>
    </svg>
  );
};

/** Ladrillo hueco cerámico con 4 cámaras de aire y tabiques delgados (Escena 7). */
export const LadrilloHuecoSVG: React.FC<{ width?: number; height?: number }> = ({
  width = 560,
  height = 540,
}) => {
  return (
    <svg width={width} height={height} viewBox="0 0 560 540">
      {/* Cuerpo cerámico naranja-terracota */}
      <rect x="0" y="20" width="490" height="500" rx="18" fill="#C85A32" />
      {/* Revoque derecho */}
      <rect x="465" y="20" width="52" height="500" rx="8" fill="#9AA0AA" />
      {/* 4 cámaras huecas oscuras separadas por tabiques cerámicos */}
      <rect x="35" y="55" width="175" height="185" rx="14" fill="#101218" />
      <rect x="255" y="55" width="175" height="185" rx="14" fill="#101218" />
      <rect x="35" y="295" width="175" height="185" rx="14" fill="#101218" />
      <rect x="255" y="295" width="175" height="185" rx="14" fill="#101218" />
      {/* Perforación central atravesando el tabique derecho hacia la cámara */}
      <rect x="255" y="242" width="265" height="54" fill="#101218" />
    </svg>
  );
};

/** Tarugo universal gris con aletas articuladas que se abren y traban detrás del tabique (Escena 7). */
export const TarugoUniversalSVG: React.FC<{ knotProgress: number; scale?: number }> = ({
  knotProgress,
  scale = 1,
}) => {
  const wingOpen = knotProgress * 64;
  return (
    <svg
      width={340 * scale}
      height={240 * scale}
      viewBox="0 0 340 240"
      style={{ overflow: "visible" }}
    >
      {/* Cuello gris que atraviesa el tabique */}
      <rect x="195" y="100" width="115" height="40" rx="6" fill="#8B93A1" />
      <rect x="195" y="100" width="115" height="14" rx="4" fill="#AEB6C4" />
      {/* Aleta superior gris plegada apretando contra la cara interna del tabique */}
      <polygon
        points={`195,100 ${195 - 32},${100 - wingOpen} ${155},${100 - wingOpen} 155,108`}
        fill="#AEB6C4"
      />
      {/* Aleta inferior gris plegada apretando contra la cara interna del tabique */}
      <polygon
        points={`195,140 ${195 - 32},${140 + wingOpen} ${155},${140 + wingOpen} 155,132`}
        fill="#646C7A"
      />
      {/* Punta central que tracciona las aletas */}
      <polygon points="75,120 155,104 155,136" fill="#8B93A1" />
      {/* Tornillo central */}
      <rect x="85" y="114" width="225" height="12" rx="4" fill="#DCE2EC" />
      {/* Tope exterior naranja KALU */}
      <rect x="302" y="86" width="22" height="68" rx="6" fill={COLORS.orange} />
    </svg>
  );
};
