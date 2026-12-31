// Identidad compartida de KALU: logo, nombre, QR y tipografías.
import { createRequire } from 'module';
import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import path from 'path';
const require = createRequire(import.meta.url);
const QR = require('qrcode');
export const { chromium } = require('playwright');

export const DIR = path.dirname(fileURLToPath(import.meta.url));
const BRAND = path.join(DIR, '..', 'brand');
export const cfg = JSON.parse(readFileSync(path.join(BRAND, 'brand_config.json')));
const URL_WEB = 'https://ferreteriakalu.com.ar';
export const WEB = 'ferreteriakalu.com.ar';
export const OR = cfg.colors.orange;
const b64 = (f) => readFileSync(path.join(BRAND, f)).toString('base64');

export const logo = `<img class="logo" src="data:image/png;base64,${b64('logo_kalu.png')}">`;
export const qr = (await QR.toString(URL_WEB, { type: 'svg', errorCorrectionLevel: 'M', margin: 0 })).replace('<svg ', '<svg class="qr" ');
export const wa = `<svg class="wa" viewBox="0 0 24 24"><path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413Z"/></svg>`;

// Tornillos y tuercas de fondo del nombre
const screw = (x, y, r, s = 1) => `<g transform="translate(${x} ${y}) rotate(${r}) scale(${s})">
  <rect x="-62" y="-150" width="124" height="70" rx="14"/><path d="M-36-80V92L0 128 36 92V-80"/>
  ${[-52, -18, 16, 50, 84].map((v) => `<path d="M-48 ${v + 12}L48 ${v - 12}"/>`).join('')}</g>`;
const nut = (x, y, r) => `<g transform="translate(${x} ${y}) rotate(${r})"><path d="M-104 0L-52-90H52L104 0 52 90H-52Z"/><circle r="46"/></g>`;
const head = (x, y) => `<g transform="translate(${x} ${y})"><circle r="92"/><path d="M0-56Q8-8 56 0 8 8 0 56-8 8-56 0-8-8 0-56Z"/></g>`;
const bolts = `<g fill="none" stroke="#c9ccd1" stroke-width="13" stroke-linejoin="round" stroke-linecap="round">
  ${head(232, 150)}${screw(478, 100, -42)}${screw(735, 110, 6)}${nut(955, 105, 8)}${screw(1230, 150, 40)}
  ${screw(600, 400, 215)}${nut(862, 385, 0)}${screw(1035, 420, 186)}${screw(1330, 560, 140)}${head(1532, 450)}</g>`;
// Nombre: medidas calcadas del calendario original
export const name = `<svg class="name" viewBox="60 -70 1750 1125">${bolts}
  <g font-family="Spartan" font-weight="700" lengthAdjust="spacingAndGlyphs">
  <g font-size="280"><text x="61.2" y="383" fill="#7d8488" textLength="1714" transform="translate(12 0)">FERRETERÍA</text><text x="61.2" y="371" textLength="1714">FERRETERÍA</text></g>
  <g font-size="590.3"><text x="69.6" y="1036" textLength="1702" transform="translate(26 0)">KALU</text><text x="69.6" y="1010" fill="${OR}" textLength="1702">KALU</text></g></g></svg>`;

export const base = `
@font-face{font-family:Spartan;font-weight:700;src:url(data:font/woff2;base64,${b64('fonts/LeagueSpartan-Bold.woff2')})}
${[['Medium', 500], ['SemiBold', 600], ['Bold', 700], ['ExtraBold', 800]].map(([n, w]) => `@font-face{font-family:Montserrat;font-weight:${w};src:url(data:font/ttf;base64,${b64(`fonts/Montserrat-${n}.ttf`)})}`).join('\n')}
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:Montserrat;font-weight:600;color:#000;background:#fff}
svg,img{display:block}.wa{fill:currentColor}
.sheet{position:relative;overflow:hidden}
.tag{font-family:Spartan;font-weight:700}`;

