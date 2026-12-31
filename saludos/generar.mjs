// Placas de saludo de fin de año para WhatsApp (4:5) y estados/historias (9:16).
// Uso: npm i --no-save qrcode playwright && node saludos/generar.mjs
// Íconos: Material Design Icons (Pictogrammers, licencia libre).
import path from 'path';
import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { cfg, WEB, OR, logo, wa, name, base, chromium } from '../impresos/marca.mjs';

const DIR = path.dirname(fileURLToPath(import.meta.url));
const IC = JSON.parse(readFileSync(path.join(DIR, 'iconos.json')));
const GOLD = '#FFC629', W = 1080;
let seed = 7;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const icon = (k, x, y, size, rot, fill) => `<g transform="translate(${x} ${y}) rotate(${rot}) scale(${size / 24}) translate(-12 -12)"><path d="${IC[k]}" fill="${fill}"/></g>`;
// Ángulo propio de cada ícono, para que apunte hacia afuera
const DIRI = { hammer: 45, wrench: -45, screwdriver: 45, 'pipe-wrench': 45, pliers: 0, nut: 0, 'saw-blade': 0, 'screw-flat-top': 0, 'screw-machine-flat-top': 0 };

// Fuego artificial hecho de herramientas
function fuego(cx, cy, R, n, icons, cols) {
  let o = `<circle cx="${cx}" cy="${cy}" r="${R * 1.25}" fill="url(#halo)"/>`;
  for (let i = 0; i < n; i++) {
    const a = (i / n) * 360 - 90, r = a * Math.PI / 180, lar = i % 2 ? 0.72 : 1, c = cols[i % cols.length];
    const p = (d) => [cx + Math.cos(r) * R * d * lar, cy + Math.sin(r) * R * d * lar];
    const [x1, y1] = p(0.2), [x2, y2] = p(0.78), [x, y] = p(1);
    o += `<path d="M${x1} ${y1}L${x2} ${y2}" stroke="${c}" stroke-width="${R * 0.022}" stroke-linecap="round" stroke-dasharray="${R * 0.16} ${R * 0.07}"/>`;
    const k = icons[i % icons.length];
    o += icon(k, x, y, R * (i % 2 ? 0.2 : 0.3), a + 90 - (DIRI[k] || 0), c);
  }
  return o + icon('nut', cx, cy, R * 0.26, 0, '#fff');
}
function noche(H, top) {
  let o = '';
  for (let i = 0; i < 110; i++) o += `<circle cx="${rnd() * W}" cy="${rnd() * H}" r="${1 + rnd() * 2.6}" fill="${[GOLD, '#fff', OR][i % 3]}" opacity="${0.25 + rnd() * 0.6}"/>`;
  const f = top - 20;
  const alto = H > 1500;
  o += fuego(560, f * 0.53, alto ? 320 : f * 0.42, 16, ['hammer', 'nut', 'wrench', 'screw-flat-top', 'screwdriver', 'nut', 'pipe-wrench', 'screw-flat-top'], [OR, GOLD]);
  o += fuego(alto ? 150 : 165, f * (alto ? 0.19 : 0.36), 115, 12, ['wrench', 'nut'], [GOLD, '#fff']);
  o += fuego(935, f * (alto ? 0.86 : 0.72), 115, 12, ['screwdriver', 'nut'], ['#fff', OR]);
  return `<svg class="bg" viewBox="0 0 ${W} ${H}"><defs><radialGradient id="halo"><stop stop-color="${OR}" stop-opacity=".38"/><stop offset="1" stop-color="${OR}" stop-opacity="0"/></radialGradient></defs>${o}</svg>`;
}
// Guirnalda con lamparitas y herramientas colgadas
function guirnalda(H, top) {
  const sag = (y0, dip, x) => y0 + dip * (1 - ((x - W / 2) / (W / 2 + 40)) ** 2);
  let o = '';
  for (let i = 0; i < 26; i++) { const k = ['nut', 'screw-flat-top', 'saw-blade'][i % 3]; o += icon(k, rnd() * W, rnd() * H, 40 + rnd() * 50, rnd() * 360, 'rgba(0,0,0,.07)'); }
  const wire = (y0, dip) => `<path fill="none" stroke="#000" stroke-width="7" d="M${Array.from({ length: 41 }, (_, i) => { const x = -40 + i * 29; return `${x} ${sag(y0, dip, x)}`; }).join('L')}"/>`;
  o += wire(top * 0.04, top * 0.17);
  [70, 225, 385, 540, 695, 855, 1010].forEach((x, i) => {
    const y = sag(top * 0.04, top * 0.17, x), s = 118;
    o += `<circle cx="${x}" cy="${y + 72}" r="92" fill="url(#luz)"/>` + icon('lightbulb', x, y + 50, s, 180, i % 2 ? '#fff' : GOLD)
      + `<rect x="${x - 19}" y="${y - 10}" width="38" height="24" rx="5" fill="#000"/>`;
  });
  const y0 = top * 0.36;
  o += wire(y0, top * 0.12);
  ['hammer', 'nut', 'wrench', 'hard-hat', 'pliers', 'saw-blade', 'screwdriver'].forEach((k, i) => {
    const x = 90 + i * 150, y = sag(y0, top * 0.12, x), l = i % 2 ? 40 : H > 1500 ? 150 : 85, s = H > 1500 ? 165 : 135;
    o += `<path d="M${x} ${y}V${y + l + 35}" stroke="#000" stroke-width="5"/>` + icon(k, x, y + l + s / 2, s, { hammer: -45, wrench: 45, screwdriver: 135, pliers: 45 }[k] || 0, i % 2 ? '#fff' : '#000');
  });
  return `<svg class="bg" viewBox="0 0 ${W} ${H}"><defs><radialGradient id="luz"><stop stop-color="#fff" stop-opacity=".75"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>${o}</svg>`;
}
const tuerca = (c) => `<svg class="cero" viewBox="0 0 200 200"><path fill="${c}" fill-rule="evenodd" d="M52 6H148Q154 6 157 11L197 94Q200 100 197 106L157 189Q154 194 148 194H52Q46 194 43 189L3 106Q0 100 3 94L43 11Q46 6 52 6ZM100 52a48 48 0 1 0 0 96a48 48 0 1 0 0-96Z"/></svg>`;

const css = `
.p{position:relative;width:${W}px;overflow:hidden;display:flex;flex-direction:column}
.bg{position:absolute;inset:0;width:100%;height:100%}
.t{position:relative;text-align:center;padding:0 40px;flex:1}
h1{font-family:Spartan;font-weight:700;line-height:1;letter-spacing:-1px;white-space:nowrap}
.y{font-family:Spartan;font-weight:700;display:flex;justify-content:center;align-items:center;line-height:1;gap:.02em}
.y span{height:.84em;line-height:.93em}.cero{width:.9em;height:.9em;margin-top:.03em}
.f{white-space:nowrap;font-weight:600;line-height:1.32}.f b{font-weight:800}
.pie{position:relative;height:236px;background:#fff;border-top:10px solid #000;display:flex;align-items:center;justify-content:space-between;padding:0 56px 0 44px}
.id{display:flex;align-items:center;gap:22px}.pie .logo{width:196px}.pie .name{width:288px}
.c{text-align:right;font-weight:800;color:#000}.c div{display:flex;align-items:center;justify-content:flex-end;gap:12px;font-size:46px}.c .wa{width:52px}.c p{font-size:30px;font-weight:700;margin-top:10px}
.noche{background:radial-gradient(circle at 50% 28%,#2a2f3b,#101218 62%);color:#fff}.noche .y{color:${OR}}.noche .f b{color:${GOLD}}.noche .pie{border-color:${OR}}
.guir{background:${OR};color:#000}.guir .y{color:#fff}`;
const placa = (est, H, top, [h1, f]) => {
  const g = H > 1500 ? 1.12 : 1;
  return `<style>${base}${css}</style><div class="p ${est}" style="height:${H}px">${est === 'noche' ? noche(H, top) : guirnalda(H, top)}
  <div class="t" style="padding-top:${top}px"><h1 style="font-size:${H > 1500 ? 80 : 78}px">${h1}</h1>
  <div class="y" style="font-size:${268 * g}px;margin:${24 * g}px 0 ${36 * g}px"><span>2</span>${tuerca(est === 'noche' ? GOLD : '#000')}<span>27</span></div>
  <p class="f" style="font-size:38px">${f}</p></div>
  <div class="pie" ${H > 1500 ? 'style="margin-bottom:0;height:300px;padding-bottom:60px"' : ''}><div class="id">${logo}${name}</div><div class="c"><div>${wa}${cfg.whatsapp}</div><p>${WEB}</p></div></div></div>`;
};
const TXT = {
  clientes: ['¡Feliz fin e inicio de año!', '<b>Gracias por construir el 2026 con nosotros.</b><br>Que en el 2027 no te falten herramientas<br>para armar todo lo que soñás.'],
  proveedores: ['¡Feliz fin e inicio de año!', '<b>Gracias por ser una pieza clave de nuestro 2026.</b><br>Que el 2027 nos encuentre trabajando juntos,<br>firmes como tuerca y tornillo.'],
};
const browser = await chromium.launch();
const page = await browser.newPage({ deviceScaleFactor: 2 });
for (const [q, est] of [['clientes', 'noche'], ['proveedores', 'guir']])
  for (const [fmt, H, top] of [['chat', 1350, 510], ['estado', 1920, 890]]) {
    await page.setViewportSize({ width: W, height: H });
    await page.setContent(`<!doctype html><html lang="es"><meta charset="utf-8">${placa(est, H, top, TXT[q])}`);
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: path.join(DIR, `${q}_${fmt}.png`) });
  }
await browser.close();
