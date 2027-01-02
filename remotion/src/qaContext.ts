import React, { createContext, useContext } from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";

export const QaContext = createContext<{
  frame: number;
  durationInFrames: number;
} | null>(null);

export function useKaluFrame(): { frame: number; durationInFrames: number } {
  const qa = useContext(QaContext);
  if (qa !== null) {
    return qa;
  }
  // eslint-disable-next-line react-hooks/rules-of-hooks
  const frame = useCurrentFrame();
  // eslint-disable-next-line react-hooks/rules-of-hooks
  const { durationInFrames } = useVideoConfig();
  return { frame, durationInFrames };
}
