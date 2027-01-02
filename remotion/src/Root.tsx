import React, { useEffect, useState } from "react";
import { Composition } from "remotion";
import { EpisodioProps, VIDEO } from "./catalogo";
import { Episodio } from "./Episodio";
import { QaContext } from "./qaContext";
import defaultEpisodio from "../../episodios/FER-0001/episodio.json";
import defaultTiempos from "../../episodios/FER-0001/tiempos_instagram.json";

const QaRunner: React.FC = () => {
  const [state, setState] = useState<{
    frame: number;
    props: EpisodioProps;
  }>({
    frame: 0,
    props: {
      episodio: defaultEpisodio as unknown as EpisodioProps["episodio"],
      tiempos: defaultTiempos as unknown as EpisodioProps["tiempos"],
      platform: "instagram",
    },
  });

  useEffect(() => {
    (window as unknown as Record<string, unknown>).__qaSetState = (
      frame: number,
      props?: EpisodioProps
    ) => {
      setState((prev) => ({
        frame,
        props: props || prev.props,
      }));
    };
  }, []);

  return (
    <QaContext.Provider
      value={{
        frame: state.frame,
        durationInFrames: state.props.tiempos.totalFrames || 913,
      }}
    >
      <div style={{ width: VIDEO.width, height: VIDEO.height, position: "relative" }}>
        <Episodio {...state.props} />
      </div>
    </QaContext.Provider>
  );
};

export const RemotionRoot: React.FC = () => {
  const isQa =
    typeof window !== "undefined" &&
    new URLSearchParams(window.location.search).get("qa") === "1";

  if (isQa) {
    return <QaRunner />;
  }

  return (
    <>
      <Composition
        id="Episodio"
        component={Episodio as unknown as React.FC<Record<string, unknown>>}
        width={VIDEO.width}
        height={VIDEO.height}
        fps={VIDEO.fps}
        durationInFrames={defaultTiempos.totalFrames || 913}
        calculateMetadata={({ props }) => {
          const p = props as unknown as EpisodioProps;
          return {
            durationInFrames: p?.tiempos?.totalFrames || defaultTiempos.totalFrames || 913,
            fps: VIDEO.fps,
            width: VIDEO.width,
            height: VIDEO.height,
          };
        }}
        defaultProps={{
          episodio: defaultEpisodio,
          tiempos: defaultTiempos,
          platform: "instagram",
        }}
      />
    </>
  );
};
