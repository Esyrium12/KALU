// Genera los impresos de Ferretería KALU (stickers 10x5 cm en A4 y calendario 2027).
// Uso: npm i --no-save qrcode playwright && node impresos/generar.mjs
import path from 'path';
import { DIR, cfg, WEB, OR, logo, qr, wa, name, base, chromium } from './marca.mjs';

/* ---------- Stickers ---------- */
const sticker = `
.card{position:absolute;overflow:hidden;background:#fff}
.card>*{position:absolute}
.cut{position:absolute;background:#9a9a9a}
.tel{display:flex;align-items:center;font-weight:800;white-space:nowrap}
.cta{font-weight:800;text-align:center;line-height:1.15}
.web{font-weight:700;text-align:center;white-space:nowrap}
/* A */
.A .logo{left:3.5mm;top:5mm;width:30mm}
.A .name{left:35.5mm;top:4mm;width:34mm}
.A .tag{left:35.5mm;width:34mm;top:27.6mm;text-align:center;font-size:2.5mm}
.A .tel{left:35.5mm;width:34mm;top:32mm;justify-content:center;gap:1.2mm;font-size:4.2mm}.A .wa{width:5mm}
.A .qr{left:72.5mm;top:4mm;width:23mm}
.A .cta{left:70.5mm;width:27mm;top:28.6mm;font-size:2.65mm}
.A .web{left:0;right:0;bottom:0;height:9mm;line-height:9mm;background:${OR};font-size:4mm;font-weight:800;border-top:1mm solid #000}
/* B */
.B .panel{right:0;top:0;bottom:0;width:36mm;background:${OR};border-left:1.2mm solid #000}
.B .logo{left:3mm;top:3.5mm;width:26mm}
.B .name{left:29.5mm;top:4.5mm;width:32.5mm}
.B .tag{left:29.5mm;width:32.5mm;top:27.2mm;text-align:center;font-size:2.4mm}
.B .tel{left:4mm;width:56mm;height:10mm;top:35.5mm;background:#000;color:#fff;border-radius:5mm;justify-content:center;gap:2mm;font-size:5.6mm}.B .wa{width:6.2mm}
.B .qb{right:4mm;top:3.6mm;width:26.8mm;padding:2.9mm;background:#fff;border-radius:1.5mm}.B .qr{width:21mm}
.B .cta{right:0;width:34.8mm;top:32.2mm;font-size:3mm}
.B .web{right:0;width:34.8mm;top:42.6mm;font-size:2.6mm}
/* C */
.C .logo{left:12mm;top:3.5mm;width:26mm}
.C .name{left:7mm;top:29.5mm;width:36mm}
.C .tag{left:0;right:0;top:54.2mm;text-align:center;font-size:2.5mm}
.C .tel{left:0;right:0;top:59mm;height:8.5mm;background:#000;color:#fff;justify-content:center;gap:1.6mm;font-size:5mm}.C .wa{width:5.6mm}
.C .low{left:0;right:0;top:67.5mm;bottom:0;background:${OR}}
.C .qb{left:3mm;top:69.8mm;width:24.8mm;padding:2.4mm;background:#fff;border-radius:1.5mm}.C .qr{width:20mm}
.C .cta{left:29.5mm;width:18mm;top:74.6mm;font-size:3mm;line-height:1.25;text-align:left}
.C .web{left:0;right:0;top:95.2mm;font-size:3.1mm;font-weight:800;line-height:1}
`;
const tel = `<div class="tel">${wa}<span>${cfg.whatsapp}</span></div>`;
const tag = `<div class="tag">Tu lugar de encuentro</div>`;
const cards = {
  A: `${logo}${name}${tag}${tel}${qr}<div class="cta">Escaneá y visitá<br>nuestra página</div><div class="web">${WEB}</div>`,
  B: `<div class="panel"></div>${logo}${name}${tag}${tel}<div class="qb">${qr}</div><div class="cta">Escaneá y visitá<br>nuestra página</div><div class="web">${WEB}</div>`,
  C: `${logo}${name}${tag}${tel}<div class="low"></div><div class="qb">${qr}</div><div class="cta">Escaneá<br>y visitá<br>nuestra<br>página</div><div class="web">${WEB}</div>`,
};
function hoja(k, W, H, w, h, cols, rows) {
  const x0 = (W - cols * w) / 2, y0 = (H - rows * h) / 2;
  let o = '';
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++)
    o += `<div class="card ${k}" style="left:${x0 + c * w}mm;top:${y0 + r * h}mm;width:${w}mm;height:${h}mm">${cards[k]}</div>`;
  for (let c = 0; c <= cols; c++) o += `<i class="cut" style="left:${x0 + c * w - 0.05}mm;top:0;width:.1mm;height:${H}mm"></i>`;
  for (let r = 0; r <= rows; r++) o += `<i class="cut" style="top:${y0 + r * h - 0.05}mm;left:0;height:.1mm;width:${W}mm"></i>`;
  return `<style>${base}${sticker}@page{size:${W}mm ${H}mm;margin:0}</style><div class="sheet" style="width:${W}mm;height:${H}mm">${o}</div>`;
}

/* ---------- Calendario ---------- */
const MES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
const FER = { // mismas fechas marcadas en el calendario original
  1: { 1: 'Año Nuevo' }, 2: { 8: 'Carnaval', 9: 'Carnaval' }, 3: { 24: 'Día de la Memoria', 26: 'Viernes Santo' },
  4: { 2: 'Día de Malvinas' }, 5: { 1: 'Día del Trabajador', 25: 'Revolución de Mayo' },
  6: { 20: 'Día de la Bandera', 21: 'Gral. Güemes' }, 7: { 9: 'Día de la Independencia' }, 8: { 16: 'Gral. San Martín' },
  10: { 11: 'Diversidad Cultural' }, 11: { 20: 'Soberanía Nacional' }, 12: { 8: 'Inmaculada Concepción', 25: 'Navidad' },
};
const Y = 2027;
function semana(d) { const t = new Date(d); t.setUTCDate(t.getUTCDate() + 4 - (t.getUTCDay() || 7)); return Math.ceil(((t - Date.UTC(t.getUTCFullYear(), 0, 1)) / 864e5 + 1) / 7); }
function mes(m) {
  const f = FER[m] || {}, n = new Date(Date.UTC(Y, m, 0)).getUTCDate();
  const off = (new Date(Date.UTC(Y, m - 1, 1)).getUTCDay() + 6) % 7;
  let g = ['Sem', 'L', 'M', 'M', 'J', 'V', 'S', 'D'].map((x, i) => `<b class="${i ? '' : 's'}">${x}</b>`).join('');
  for (let r = 0; r < 6; r++) {
    const ini = r * 7 - off + 1, hay = ini <= n;
    g += `<span class="s">${hay ? semana(Date.UTC(Y, m - 1, Math.max(1, ini))) : ''}</span>`;
    for (let c = 0; c < 7; c++) { const d = ini + c; g += `<span class="${c === 6 ? 'd' : ''}">${d < 1 || d > n ? '' : f[d] ? `<em>${d}</em>` : d}</span>`; }
  }
  const e = Object.entries(f);
  const txt = m === 2 ? '<b>8 y 9</b> Carnaval' : e.map(([d, t]) => `<b>${d}</b> ${t}`).join(' · ');
  return `<section><h2>${MES[m - 1]}</h2><div class="g">${g}</div><p>${txt}</p></section>`;
}
const cal = `
@page{size:210mm 297mm;margin:0}
.sheet{width:210mm;height:297mm;padding:2mm}
.zoom{width:196mm;zoom:1.051} /* 206 mm de ancho: margen de 2 mm */
header{position:relative;height:75mm;border:1mm solid #000;margin-bottom:1.4mm;overflow:hidden}
header>*{position:absolute}
header .logo{left:2mm;top:2mm;width:59mm}
header .name{left:63mm;top:2.5mm;width:80mm}
header .tag{left:63mm;width:80mm;top:55.5mm;text-align:center;font-size:4.4mm}
.lado{right:0;top:0;width:47mm;height:63mm;background:${OR};border-left:1mm solid #000;text-align:center}
.ano{font-family:Spartan;font-weight:700;font-size:13.5mm;line-height:1;padding-top:3mm;height:17.6mm}
.qb{width:32mm;margin:0 auto;padding:3mm;background:#fff;border-radius:1.5mm}.qr{width:26mm}
.lado p{font-weight:800;font-size:3.35mm;line-height:1.2;margin-top:1.4mm}
.barra{left:0;right:0;bottom:0;height:10.5mm;background:#000;color:#fff;display:flex;align-items:center;justify-content:space-between;padding:0 4mm;font-weight:800;font-size:5.6mm}
.barra span{display:flex;align-items:center;gap:2mm}.barra .wa{width:6.6mm}.barra .f{font-weight:600;font-size:3.35mm}.barra .w{font-size:4.1mm}
main{display:grid;grid-template-columns:repeat(3,1fr);grid-template-rows:repeat(4,1fr);gap:1.4mm;height:202.2mm}
section{border:.6mm solid #000;display:flex;flex-direction:column;overflow:hidden}
h2{background:${OR};font-weight:800;font-size:4.3mm;height:6.4mm;line-height:6.4mm;text-align:center;text-transform:uppercase;letter-spacing:.2mm;flex:none}
.g{flex:1;display:grid;grid-template-columns:8mm repeat(7,1fr);grid-template-rows:4.8mm repeat(6,1fr);text-align:center;align-items:stretch}
.g>*{display:flex;align-items:center;justify-content:center;font-size:3.9mm;font-weight:600}
.g>b{font-size:2.6mm;font-weight:800}.g>.s{background:#eef0f2;color:#5c6168;font-size:2.7mm;font-weight:500}
.g>.d{color:#d24c00;font-weight:700}
em{font-style:normal;font-weight:800;font-size:3.5mm;letter-spacing:-.1mm;background:${OR};color:#000;width:5.3mm;height:5.3mm;border-radius:50%;display:flex;align-items:center;justify-content:center}
section p{flex:none;height:4.6mm;line-height:4.4mm;font-size:2.3mm;text-align:center;white-space:nowrap}section p b{font-weight:800}
`;
const calendario = `<style>${base}${cal}</style><div class="sheet"><div class="zoom"><header>${logo}${name}${tag}
<div class="lado"><div class="ano">${Y}</div><div class="qb">${qr}</div><p>Escaneá y visitá<br>nuestra página</p></div>
<div class="barra"><span>${wa}${cfg.whatsapp}</span><span class="f">“CADA DÍA ES UNA NUEVA OPORTUNIDAD”</span><span class="w">${WEB}</span></div></header>
<main>${MES.map((_, i) => mes(i + 1)).join('')}</main></div></div>`;

const browser = await chromium.launch();
const page = await browser.newPage();
for (const [f, h] of Object.entries({
  'stickers_A_clasico': hoja('A', 210, 297, 100, 50, 2, 5),
  'stickers_B_panel_naranja': hoja('B', 210, 297, 100, 50, 2, 5),
  'stickers_C_vertical': hoja('C', 297, 210, 50, 100, 5, 2),
  'calendario_2027': calendario,
})) {
  await page.setContent(`<!doctype html><html lang="es"><meta charset="utf-8">${h}`);
  await page.evaluate(() => document.fonts.ready);
  await page.pdf({ path: path.join(DIR, `${f}.pdf`), preferCSSPageSize: true, printBackground: true });
}
await browser.close();
