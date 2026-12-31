// Sticker de tapa para anotador: 14,7 x 21,5 cm, uno por hoja A4, con 3 mm de sangrado y marcas de corte.
// Uso: npm i --no-save qrcode playwright && node impresos/anotador.mjs
import path from 'path';
import { readFileSync } from 'fs';
import { DIR, cfg, WEB, OR, logo, qr, wa, name, base, chromium } from './marca.mjs';

const IC = JSON.parse(readFileSync(path.join(DIR, '..', 'saludos', 'iconos.json')));
const W = 147, H = 215, S = 3, X = (210 - W) / 2, Y = (297 - H) / 2, GOLD = '#FFC629';
const TEMAS = {
  naranja: { fondo: OR, dibujo: ['#000', '#fff'], op: [0.9, 0.95], regla: GOLD },
  oscuro: { fondo: '#14171e', dibujo: [OR, GOLD], op: [1, 1], regla: OR },
};
const KEYS = ['hammer', 'nut', 'wrench', 'lightbulb', 'screwdriver', 'saw-blade', 'pliers', 'screw-flat-top', 'pipe-wrench', 'hard-hat', 'tape-measure'];

function fondo(t) {
  let o = '', n = 0;
  for (let r = 0; r < 14; r++) for (let c = 0; c < 9; c++, n++) {
    const x = -2 + c * 18 + (r % 2 ? 9 : 0), y = 3 + r * 17, s = 11.5, k = KEYS[(c * 3 + r * 5) % KEYS.length];
    o += `<g transform="translate(${x} ${y}) rotate(${[-18, 12, 0, 24][(c + r) % 4]}) scale(${s / 24}) translate(-12 -12)"><path d="${IC[k]}" fill="${t.dibujo[(c + r) % 2]}" opacity="${t.op[(c + r) % 2]}"/></g>`;
  }
  return `<svg style="position:absolute;left:0;top:0;width:${W + 2 * S}mm;height:${H + 2 * S}mm" viewBox="${-S} ${-S} ${W + 2 * S} ${H + 2 * S}">${o}</svg>`;
}
// Regla a escala real de 20 cm sobre el borde derecho
function regla(t) {
  let o = `<rect x="0" y="0" width="${14 + S}" height="${H + 2 * S}" fill="${t.regla}"/><rect x="0" y="0" width="1" height="${H + 2 * S}" fill="#000"/>`;
  for (let i = 0; i <= 200; i++) {
    const y = S + 7.5 + i, l = i % 10 === 0 ? 6.5 : i % 5 === 0 ? 4.5 : 2.8;
    o += `<path d="M${14 - l} ${y}H${14 + S}" stroke="#000" stroke-width="${i % 10 ? 0.2 : 0.35}"/>`;
    if (i % 10 === 0) o += `<text x="4.4" y="${y + 1.25}" font-family="Montserrat" font-weight="800" font-size="3.5" text-anchor="middle">${i / 10}</text>`;
  }
  return `<svg style="position:absolute;right:0;top:0;width:${14 + S}mm;height:${H + 2 * S}mm" viewBox="0 0 ${14 + S} ${H + 2 * S}">${o}</svg>`;
}
const tornillo = (p, a) => `<svg class="tor" style="${p}" viewBox="-10 -10 20 20"><circle r="9" fill="#c3c8ce" stroke="#000" stroke-width="1.6"/><path transform="rotate(${a})" d="M-5.5 0H5.5M0-5.5V5.5" stroke="#000" stroke-width="2.4" stroke-linecap="round"/></svg>`;

const tuerca = '<svg viewBox="0 0 200 200"><path fill="#fff" stroke="#000" stroke-width="7" fill-rule="evenodd" d="M52 8H148Q154 8 157 13L195 94Q198 100 195 106L157 187Q154 192 148 192H52Q46 192 43 187L5 106Q2 100 5 94L43 13Q46 8 52 8ZM100 52a48 48 0 1 0 0 96a48 48 0 1 0 0-96Z"/></svg>';

const css = `@page{size:210mm 297mm;margin:0}
.sheet{width:210mm;height:297mm}.sheet>*,.st>*,.placa>*{position:absolute}
.st{left:${X - S}mm;top:${Y - S}mm;width:${W + 2 * S}mm;height:${H + 2 * S}mm;overflow:hidden}
.placa{left:${S + 12}mm;top:${S + 14}mm;width:109mm;height:187mm;background:#fff;border:1.4mm solid #000;border-radius:6mm;overflow:hidden}
.tor{width:7mm}
.placa .logo{left:29.6mm;top:4.5mm;width:47mm}
.placa .name{left:17.6mm;top:52mm;width:71mm}
.placa .tag{left:0;right:0;top:99.3mm;text-align:center;font-size:4.8mm}
.ano{left:0;right:0;top:107mm;height:45mm;padding:3.8mm 3mm 0 0;background:${OR};border-top:1.4mm solid #000;display:flex;justify-content:center;align-items:flex-start;gap:.02em;font-family:Spartan;font-weight:700;font-size:31.5mm;line-height:1}
.ano span{height:.84em;line-height:.93em}.ano svg{width:.9em;height:.9em;margin-top:-.03em}
.lema{left:0;right:0;top:141.3mm;height:10mm;line-height:10mm;text-align:center;font-family:Spartan;font-weight:700;font-size:6.2mm;white-space:nowrap}
.pie{left:0;right:0;top:152mm;bottom:0;background:#000;color:#fff}
.pie>*{position:absolute}
.qb{left:12mm;top:3mm;width:26mm;padding:2.8mm;background:#fff;border-radius:1.5mm}
.info{left:42mm;top:3mm;height:26mm;display:flex;flex-direction:column;justify-content:space-between;white-space:nowrap}
.info div{display:flex;align-items:center;gap:1.8mm;font-weight:800;font-size:6.2mm}.info .wa{width:7mm}
.info p{font-weight:600;font-size:3.2mm;line-height:1.25}.info b{font-weight:800;font-size:4.1mm;color:${OR}}
.m{background:#000}`;
function hoja(t) {
  let m = '';
  for (const x of [X, X + W]) for (const y of [Y - 13, Y + H + 5]) m += `<i class="m" style="left:${x - 0.1}mm;top:${y}mm;width:.2mm;height:8mm"></i>`;
  for (const y of [Y, Y + H]) for (const x of [X - 13, X + W + 5]) m += `<i class="m" style="top:${y - 0.1}mm;left:${x}mm;height:.2mm;width:8mm"></i>`;
  return `<style>${base}${css}</style><div class="sheet">${m}<div class="st" style="background:${t.fondo}">${fondo(t)}${regla(t)}
  <div class="placa">${logo}${name}<div class="tag">Tu lugar de encuentro</div><div class="ano"><span>2</span>${tuerca}<span>27</span></div><div class="lema">Medí, anotá y construí</div>
  <div class="pie"><div class="qb">${qr}</div><div class="info"><div>${wa}${cfg.whatsapp}</div><p>Escaneá y visitá<br>nuestra página</p><b>${WEB}</b></div></div>
  ${tornillo('left:3mm;top:3mm', 20)}${tornillo('right:3mm;top:3mm', 65)}${tornillo('left:3mm;bottom:3mm', 40)}${tornillo('right:3mm;bottom:3mm', 5)}</div></div></div>`;
}
const browser = await chromium.launch();
const page = await browser.newPage();
for (const [k, t] of Object.entries(TEMAS)) {
  await page.setContent(`<!doctype html><html lang="es"><meta charset="utf-8">${hoja(t)}`);
  await page.evaluate(() => document.fonts.ready);
  await page.pdf({ path: path.join(DIR, `sticker_anotador_${k}.pdf`), preferCSSPageSize: true, printBackground: true });
}
await browser.close();
