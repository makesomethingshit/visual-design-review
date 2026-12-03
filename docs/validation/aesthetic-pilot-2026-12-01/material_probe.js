// Material measures (colour, texture, stroke) from a poster image, in the browser.
// Same definitions as measure_render.pixel_material; see aesthetic-coordinates.md.
// L: [{id, url, crop: [x,y,w,h] | null, ground: "#rrggbb", texts: [[x,y,w,h,font_px], ...]}]
// Text boxes are in crop pixel coordinates (the layout.json of the spec).
// Run in a page served from the image's origin so the canvas is not tainted.
const L = [];
const HUE_SAT = 0.25, HUE_VAL = 0.2, HUE_SHARE = 0.02, TOL = 24, EDGE = 48, INK = 48, MIN_PX = 16;
const hex = s => [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16));
const median = a => { if (!a.length) return null; const b = Float64Array.from(a).sort(); const m = b.length >> 1; return b.length % 2 ? b[m] : (b[m - 1] + b[m]) / 2; };
function runs(mask, w, h, horizontal) {
  const out = [];
  const [outer, inner] = horizontal ? [h, w] : [w, h];
  for (let o = 0; o < outer; o++) { let n = 0;
    for (let i = 0; i < inner; i++) { const p = horizontal ? o * w + i : i * w + o;
      if (mask[p]) n++; else if (n) { out.push(n); n = 0; } }
    if (n) out.push(n); }
  return out;
}
async function M(A) {
  const img = new Image(); img.src = A.url; await img.decode();
  const cr = A.crop || [0, 0, img.naturalWidth, img.naturalHeight], W = cr[2], H = cr[3];
  const cf = document.createElement('canvas'); cf.width = W; cf.height = H;
  const xf = cf.getContext('2d'); xf.drawImage(img, cr[0], cr[1], W, H, 0, 0, W, H);
  const full = xf.getImageData(0, 0, W, H).data;
  const s = 400 / Math.max(W, H), w = Math.round(W * s), h = Math.round(H * s);
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(cf, 0, 0, w, h);
  const d = x.getImageData(0, 0, w, h).data, N = w * h, G = hex(A.ground);
  const text = new Uint8Array(N);
  for (const [tx, ty, tw, th] of A.texts)
    for (let y = Math.max(0, Math.floor(ty * s)); y < Math.min(h, Math.ceil((ty + th) * s)); y++)
      for (let q = Math.max(0, Math.floor(tx * s)); q < Math.min(w, Math.ceil((tx + tw) * s)); q++) text[y * w + q] = 1;
  // colour over all pixels
  const Y = new Float64Array(N); let sy = 0, syy = 0, mrg = 0, myb = 0, vrg = 0, vyb = 0, sat = 0; const hb = new Array(12).fill(0);
  for (let p = 0; p < N; p++) { const r = d[p * 4], g = d[p * 4 + 1], b = d[p * 4 + 2];
    const yv = 0.299 * r + 0.587 * g + 0.114 * b; Y[p] = yv; sy += yv; syy += yv * yv;
    const rg = r - g, yb = 0.5 * (r + g) - b; mrg += rg; myb += yb; vrg += rg * rg; vyb += yb * yb;
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b), sv = mx ? (mx - mn) / mx : 0; sat += sv;
    if (sv >= HUE_SAT && mx / 255 >= HUE_VAL) { let hu;
      if (mx === r) hu = ((g - b) / (mx - mn) + 6) % 6; else if (mx === g) hu = (b - r) / (mx - mn) + 2; else hu = (r - g) / (mx - mn) + 4;
      hb[Math.floor(hu * 2) % 12]++; } }
  mrg /= N; myb /= N; vrg = vrg / N - mrg * mrg; vyb = vyb / N - myb * myb;
  const colorfulness = (Math.sqrt(vrg + vyb) + 0.3 * Math.sqrt(mrg * mrg + myb * myb)) / 255;
  const lum_contrast = Math.sqrt(syy / N - (sy / N) ** 2) / 255;
  const hues = hb.filter(v => v / N >= HUE_SHARE).length;
  // texture and edges outside text boxes
  const loc = [], fig = []; let edges = 0, nt = 0;
  for (let y = 1; y < h - 1; y++) for (let q = 1; q < w - 1; q++) { const p = y * w + q; if (text[p]) continue; nt++;
    const gx = Y[p - w + 1] + 2 * Y[p + 1] + Y[p + w + 1] - Y[p - w - 1] - 2 * Y[p - 1] - Y[p + w - 1];
    const gy = Y[p + w - 1] + 2 * Y[p + w] + Y[p + w + 1] - Y[p - w - 1] - 2 * Y[p - w] - Y[p - w + 1];
    if (Math.hypot(gx, gy) / 4 > EDGE) edges++;
    // texture only inside figures: the pixel and all 8 neighbours differ from the ground
    let inner = true; for (let dy = -1; dy <= 1 && inner; dy++) for (let dx = -1; dx <= 1; dx++) { const i = (p + dy * w + dx) * 4;
      if (Math.max(Math.abs(d[i] - G[0]), Math.abs(d[i + 1] - G[1]), Math.abs(d[i + 2] - G[2])) <= TOL) { inner = false; break; } }
    if (!inner) continue;
    let a = 0, aa = 0; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const v = Y[p + dy * w + dx]; a += v; aa += v * v; }
    loc.push(Math.sqrt(Math.max(0, aa / 9 - (a / 9) ** 2)) / 255); }
  const texture = loc.length / N >= 0.01 ? median(loc) : 0, edge_density = nt ? edges / nt : 0;
  // stroke: per text box at full resolution
  let sw = 0, sc = 0, sa = 0, nb = 0;
  for (const [tx, ty, tw, th, fpx] of A.texts) { if (fpx < MIN_PX) continue;
    const x0 = Math.max(0, Math.round(tx)), y0 = Math.max(0, Math.round(ty)), x1 = Math.min(W, Math.round(tx + tw)), y1 = Math.min(H, Math.round(ty + th));
    const bw = x1 - x0, bh = y1 - y0; if (bw < 4 || bh < 4) continue;
    const bins = {}; for (let y = y0; y < y1; y++) for (let q = x0; q < x1; q++) { const i = (y * W + q) * 4, k = ((full[i] >> 4) << 8) | ((full[i + 1] >> 4) << 4) | (full[i + 2] >> 4); bins[k] = (bins[k] || 0) + 1; }
    const k = +Object.entries(bins).sort((a, b) => b[1] - a[1])[0][0], bg = [((k >> 8) & 15) * 16 + 8, ((k >> 4) & 15) * 16 + 8, (k & 15) * 16 + 8];
    const mask = new Uint8Array(bw * bh);
    for (let y = y0; y < y1; y++) for (let q = x0; q < x1; q++) { const i = (y * W + q) * 4;
      mask[(y - y0) * bw + q - x0] = Math.max(Math.abs(full[i] - bg[0]), Math.abs(full[i + 1] - bg[1]), Math.abs(full[i + 2] - bg[2])) > INK ? 1 : 0; }
    const stem = median(runs(mask, bw, bh, true)), bar = median(runs(mask, bw, bh, false));
    if (!stem || !bar) continue;
    const area = bw * bh; sw += area * stem / fpx; sc += area * Math.min(1, Math.max(0, 1 - bar / stem)); sa += area; nb++; }
  const r4 = v => v === null ? null : +v.toFixed(4);
  return {id: A.id, colorfulness: r4(colorfulness), saturation: r4(sat / N), hues, lum_contrast: r4(lum_contrast),
          texture: r4(texture), edge_density: r4(edge_density),
          stroke_weight: sa ? r4(sw / sa) : null, stroke_contrast: sa ? r4(sc / sa) : null, stroke_boxes: nb};
}
const out = []; for (const A of L) out.push(await M(A)); JSON.stringify(out)
