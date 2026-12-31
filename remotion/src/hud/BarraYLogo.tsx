import React from "react";
import { Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, SAFE, VIDEO } from "../catalogo";

export const BarraProgreso: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const pct = Math.min(100, Math.max(0, (frame / Math.max(1, durationInFrames - 1)) * 100));

  return (
    <div
      data-qa="logo"
      style={{
        position: "absolute",
        left: 0,
        top: 0,
        width: VIDEO.width,
        height: 6,
        backgroundColor: COLORS.track,
        zIndex: 50,
      }}
    >
      <div
        style={{
          width: `${pct}%`,
          height: "100%",
          backgroundColor: COLORS.orange,
        }}
      />
    </div>
  );
};

export const LogoKalu: React.FC = () => {
  return (
    <div
      data-qa="logo"
      style={{
        position: "absolute",
        left: SAFE.xMax - 110,
        top: SAFE.yMin,
        width: 110,
        height: 110,
        borderRadius: 999,
        overflow: "hidden",
        border: `4px solid ${COLORS.orange}`,
        backgroundColor: "#222733",
        padding: 6,
        zIndex: 40,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <Img
        src={staticFile("logo_kalu.png")}
        style={{ width: "100%", height: "100%", objectFit: "cover" }}
      />
    </div>
  );
};
