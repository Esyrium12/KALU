export interface ObjetoSpec {
  id: string;
  estado: string;
}

export interface EfectoSpec {
  id: string;
  [key: string]: unknown;
}

export interface BadgeSpec {
  texto: string;
  color: "verde" | "rojo" | "azul";
  fuente?: number;
}

export interface EscenaSpec {
  n: number;
  etiqueta: string;
  titulo: string;
  texto: string;
  resaltar: string[];
  layout: "centro" | "vs" | "corte" | "lupa" | "antes_despues" | "lista";
  objetos: ObjetoSpec[];
  efectos: EfectoSpec[];
  badge?: BadgeSpec;
  disparo: string;
  transicion?: "corte" | "barrido" | "zoom" | "destello";
  fuente?: number;
}

export interface EpisodioData {
  id: string;
  formato: string;
  categoria: string;
  titulo_video: string;
  gancho_texto: string;
  revision_humana: boolean;
  escenas: EscenaSpec[];
  cierre: {
    etiqueta: string;
    titulo: string;
    pregunta: string;
    a: string;
    b: string;
    texto_ig: string;
    texto_yt: string;
  };
}

export interface PalabraTiempo {
  word: string;
  startSec: number;
  endSec: number;
  startFrame: number;
  endFrame: number;
}

export interface EscenaTiempo {
  n: number | string;
  startSec: number;
  endSec: number;
  startFrame: number;
  endFrame: number;
  speechStartSec: number;
  speechEndSec: number;
  disparoFrame: number;
  palabras: PalabraTiempo[];
}

export interface TiemposData {
  episodioId: string;
  platform: "instagram" | "youtube";
  fps: number;
  totalDurationSec: number;
  totalFrames: number;
  escenas: EscenaTiempo[];
  cierre: EscenaTiempo;
}

export interface EpisodioProps {
  episodio: EpisodioData;
  tiempos: TiemposData;
  platform: "instagram" | "youtube";
}

export const VIDEO = {
  width: 1080,
  height: 1920,
  fps: 30,
} as const;

export const SAFE = {
  xMin: 140,
  xMax: 940,
  width: 800,
  yMin: 230,
  yMax: 1520,
  height: 1290,
  floorY: 1150,
} as const;

export const COLORS = {
  bgTop: "#181B22",
  bgBottom: "#101218",
  orange: "#FF6100",
  orangeLogo: "#FD6303",
  gold: "#F5C518",
  goldMuted: "#D5AF22",
  darkText: "#101218",
  white: "#FFFFFF",
  offwhite: "#F5F6F8",
  floor: "#8A8F98",
  track: "#2A2E36",
  green: "#1FA34A",
  red: "#E53935",
  blue: "#3FA9F5",
} as const;
