// Run in the browser on the poster image itself (image URL opened directly, so
// the pixels are same-origin). tb = text boxes as [x0, y0, x1, y1] fractions of
// the image. Returns the paper colour, u8 fill and the merged colour count used
// in the pilot. Paper = mean of the outer 3px ring lighter than luminance 200;
// posters 01-09 used the most frequent light colour instead, which agreed with
// the ring except for 10 (yellow field), re-measured with the ring.
async function pixelProbe(tb, configuredPaper = null) {
  const img = document.images[0]; await img.decode();
  const s = 400 / Math.max(img.naturalWidth, img.naturalHeight);
  const w = Math.round(img.naturalWidth * s), h = Math.round(img.naturalHeight * s);
  const c = document.createElement("canvas"); c.width = w; c.height = h;
  const x = c.getContext("2d"); x.imageSmoothingQuality = "high"; x.drawImage(img, 0, 0, w, h);
  const d = x.getImageData(0, 0, w, h).data, N = w * h;
  let r = 0, g = 0, b = 0, n = 0;
  for (let y = 0; y < h; y++) for (let xx = 0; xx < w; xx++) {
    if (xx > 2 && xx < w - 3 && y > 2 && y < h - 3) continue;
    const i = (y * w + xx) * 4;
    if (0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2] > 200) { r += d[i]; g += d[i + 1]; b += d[i + 2]; n++; }
  }
  const bins = {};
  for (let i = 0; i < d.length; i += 4) { const k = ((d[i] >> 4) << 8) | ((d[i + 1] >> 4) << 4) | (d[i + 2] >> 4); bins[k] = (bins[k] || 0) + 1; }
  const items = Object.entries(bins).map(([k, v]) => [[((+k >> 8) & 15) * 16 + 8, ((+k >> 4) & 15) * 16 + 8, (+k & 15) * 16 + 8], v]).sort((a, b) => b[1] - a[1]);
  const cl = [];
  for (const [cc, v] of items) { const t = cl.find(q => Math.max(...q.c.map((y, j) => Math.abs(y - cc[j]))) <= 48); if (t) t.n += v; else cl.push({ c: cc, n: v }); }
  const paper = Array.isArray(configuredPaper) ? configuredPaper.map(Math.round)
    : (typeof configuredPaper === "string" && /^#[0-9a-f]{6}$/i.test(configuredPaper)
      ? [1, 3, 5].map(i => parseInt(configuredPaper.slice(i, i + 2), 16))
      : n ? [r / n, g / n, b / n].map(Math.round) : null);
  if (!paper) return { paper: null, u8_fill: null, colours: cl.filter(q => q.n / N >= 0.005).length };
  let out = 0, fill = 0;
  for (let p = 0; p < N; p++) {
    const px = (p % w + 0.5) / w, py = (Math.floor(p / w) + 0.5) / h;
    if (tb.some(q => px >= q[0] && px < q[2] && py >= q[1] && py < q[3])) continue;
    out++; const i = p * 4;
    if (Math.max(Math.abs(d[i] - paper[0]), Math.abs(d[i + 1] - paper[1]), Math.abs(d[i + 2] - paper[2])) > 24) fill++;
  }
  return { paper, u8_fill: fill / out, colours: cl.filter(q => q.n / N >= 0.005).length };
}
