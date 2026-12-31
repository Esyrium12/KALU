import React from "react";
import { Composition } from "remotion";
import { EpisodioProps, VIDEO } from "./catalogo";
import { Episodio } from "./Episodio";
import defaultEpisodio from "../../episodios/FER-0001/episodio.json";
import defaultTiempos from "../../episodios/FER-0001/tiempos_instagram.json";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="Episodio"
        component={Episodio as unknown as React.FC<Record<string, unknown>>}
        width={VIDEO.width}
        height={VIDEO.height}
        fps={VIDEO.fps}
        durationInFrames={defaultTiempos.totalFrames || 990}
        calculateMetadata={({ props }) => {
          const p = props as unknown as EpisodioProps;
          return {
            durationInFrames: p?.tiempos?.totalFrames || defaultTiempos.totalFrames || 990,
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
