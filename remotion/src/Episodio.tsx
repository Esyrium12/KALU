import React from "react";
import { AbsoluteFill } from "remotion";
import { EpisodioProps } from "./catalogo";
import { EscenaVisual } from "./EscenaVisual";
import { BadgeDato, TarjetaCierre } from "./hud/BadgeYCierre";
import { BarraProgreso, LogoKalu } from "./hud/BarraYLogo";
import { FondoPiso } from "./hud/FondoPiso";
import { Fonts } from "./hud/Fonts";
import { GanchoOverlay, HeaderEscena } from "./hud/HeaderYGancho";
import { Subtitulos } from "./hud/Subtitulos";
import { useKaluFrame } from "./qaContext";

export const Episodio: React.FC<EpisodioProps & { noText?: boolean }> = ({
  episodio,
  tiempos,
  platform,
  noText,
}) => {
  const { frame } = useKaluFrame();

  const cierreT = tiempos.cierre;
  const inCierre = frame >= cierreT.startFrame;
  const inGancho = frame <= 98;

  const activeIndex = tiempos.escenas.findIndex(
    (e) => frame >= e.startFrame && frame < e.endFrame
  );
  const escIdx =
    activeIndex >= 0
      ? activeIndex
      : Math.max(0, tiempos.escenas.length - 1);

  const escTiempo = tiempos.escenas[escIdx];
  const escSpec = episodio.escenas[escIdx];
  const sceneFrame = inCierre
    ? Math.max(0, frame - cierreT.startFrame)
    : Math.max(0, frame - escTiempo.startFrame);
  const sceneDurationFrames = Math.max(1, escTiempo.endFrame - escTiempo.startFrame);
  const disparoRelFrame = frame - escTiempo.disparoFrame;

  return (
    <AbsoluteFill style={{ overflow: "hidden" }}>
      <Fonts />
      <FondoPiso />
      <BarraProgreso />
      <LogoKalu />

      {!noText && !inGancho && (
        <HeaderEscena
          etiqueta={inCierre ? episodio.cierre.etiqueta : escSpec.etiqueta}
          titulo={inCierre ? episodio.cierre.titulo : escSpec.titulo}
          sceneFrame={sceneFrame}
        />
      )}

      {!inCierre ? (
        <>
          <EscenaVisual
            escena={escSpec}
            sceneFrame={sceneFrame}
            globalFrame={frame}
            sceneDurationFrames={sceneDurationFrames}
            disparoRelFrame={disparoRelFrame}
          />
          {!noText && (
            <BadgeDato
              badge={escSpec.badge}
              sceneFrame={sceneFrame}
              triggerFrame={Math.min(18, Math.max(6, escTiempo.disparoFrame - escTiempo.startFrame))}
            />
          )}
        </>
      ) : (
        <TarjetaCierre
          etiqueta={episodio.cierre.etiqueta}
          titulo={episodio.cierre.titulo}
          pregunta={episodio.cierre.pregunta}
          a={episodio.cierre.a}
          b={episodio.cierre.b}
          platform={platform}
          sceneFrame={sceneFrame}
        />
      )}

      {!noText && <GanchoOverlay texto={episodio.gancho_texto} />}

      <Subtitulos
        palabras={escTiempo.palabras}
        resaltar={escSpec.resaltar}
        ocultar={Boolean(noText) || inCierre}
      />
    </AbsoluteFill>
  );
};
