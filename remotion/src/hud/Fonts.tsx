import React from "react";
import { staticFile } from "remotion";

export const Fonts: React.FC = () => {
  return (
    <style>{`
      @font-face {
        font-family: 'MontserratKALU';
        src: url('${staticFile("fonts/Montserrat-Medium.ttf")}') format('truetype');
        font-weight: 500;
        font-style: normal;
      }
      @font-face {
        font-family: 'MontserratKALU';
        src: url('${staticFile("fonts/Montserrat-SemiBold.ttf")}') format('truetype');
        font-weight: 600;
        font-style: normal;
      }
      @font-face {
        font-family: 'MontserratKALU';
        src: url('${staticFile("fonts/Montserrat-Bold.ttf")}') format('truetype');
        font-weight: 700;
        font-style: normal;
      }
      @font-face {
        font-family: 'MontserratKALU';
        src: url('${staticFile("fonts/Montserrat-ExtraBold.ttf")}') format('truetype');
        font-weight: 800;
        font-style: normal;
      }
      @font-face {
        font-family: 'MontserratKALU';
        src: url('${staticFile("fonts/Montserrat-Black.ttf")}') format('truetype');
        font-weight: 900;
        font-style: normal;
      }
      * {
        box-sizing: border-box;
      }
    `}</style>
  );
};
