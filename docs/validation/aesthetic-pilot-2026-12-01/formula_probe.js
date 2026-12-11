// Pixel hypotheses of docs/validation/aesthetic-axis-formulas-2026-12-01.md, in the browser.
// window.__FP(A) -> {id, v: {hypothesis: value}, boxes: [[f', t, kappa, inkShare] per text box]}
// A = {id, url, crop: [x,y,w,h] | null, canvas: [W,H] | null, texts: [[x,y,w,h] in canvas units] }
// Run in a page served from the image's origin so the canvas is not tainted.
window.__FP = async function (A) {
  const img = new Image(); img.src = A.url; await img.decode();
  const cr = A.crop || [0, 0, img.naturalWidth, img.naturalHeight];
  const S = 400 / Math.max(cr[2], cr[3]), w = Math.round(cr[2] * S), h = Math.round(cr[3] * S), N = w * h;
  const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
  const cx = cv.getContext('2d'); cx.imageSmoothingQuality = 'high'; cx.drawImage(img, cr[0], cr[1], cr[2], cr[3], 0, 0, w, h);
  const d = cx.getImageData(0, 0, w, h).data;
  // --- Lab ---
  const lin = v => { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  const LUT = new Float64Array(256); for (let i = 0; i < 256; i++) LUT[i] = lin(i);
  const fl = t => t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116;
  const lab = (r, g, b) => { const R = LUT[r], G = LUT[g], B = LUT[b];
    const X = (0.4124 * R + 0.3576 * G + 0.1805 * B) / 0.95047, Y = 0.2126 * R + 0.7152 * G + 0.0722 * B, Z = (0.0193 * R + 0.1192 * G + 0.9505 * B) / 1.08883;
    const fx = fl(X), fy = fl(Y), fz = fl(Z); return [116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)]; };
  const L = new Float64Array(N), Aa = new Float64Array(N), Bb = new Float64Array(N);
  for (let p = 0; p < N; p++) { const q = lab(d[4 * p], d[4 * p + 1], d[4 * p + 2]); L[p] = q[0]; Aa[p] = q[1]; Bb[p] = q[2]; }
  const dE = (p, l, a, b) => Math.hypot(L[p] - l, Aa[p] - a, Bb[p] - b);
  // --- ground (band 2-4%, 4-bit bins merged within 48 per channel) ---
  const m0 = Math.min(w, h), i0 = Math.round(0.02 * m0), i1 = Math.max(Math.round(0.04 * m0), i0 + 1);
  const key = p => ((d[4 * p] >> 4) << 8) | ((d[4 * p + 1] >> 4) << 4) | (d[4 * p + 2] >> 4);
  const cen = k => [((k >> 8) & 15) * 16 + 8, ((k >> 4) & 15) * 16 + 8, (k & 15) * 16 + 8]; // bin centre (4-bit bins are 16 wide; 17 overflowed 255 on the top bin)
  const band = {}; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const e = Math.min(x, y, w - 1 - x, h - 1 - y); if (e >= i0 && e < i1) { const k = key(y * w + x); band[k] = (band[k] || 0) + 1; } }
  const cl = []; for (const [k, v] of Object.entries(band).map(([k, v]) => [+k, v]).sort((a, b) => b[1] - a[1])) { const c = cen(k); const t = cl.find(q => Math.max(...q.c.map((u, j) => Math.abs(u - c[j]))) <= 48); if (t) { t.n += v; t.k.add(k); } else cl.push({c, n: v, k: new Set([k])}); }
  cl.sort((a, b) => b.n - a.n); let gl = 0, ga = 0, gb = 0, gn = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const e = Math.min(x, y, w - 1 - x, h - 1 - y); const p = y * w + x; if (e >= i0 && e < i1 && cl[0].k.has(key(p))) { gl += L[p]; ga += Aa[p]; gb += Bb[p]; gn++; } }
  gl /= gn; ga /= gn; gb /= gn;
  // --- ink, mass ---
  const M = new Uint8Array(N), m = new Float64Array(N); let ink = 0, ms = 0, mx = 0, my = 0;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const p = y * w + x, e = dE(p, gl, ga, gb); M[p] = e > 10 ? 1 : 0; ink += M[p];
    m[p] = Math.min(1, e / 50) * (1 + 0.5 * (1 - L[p] / 100)); ms += m[p]; mx += m[p] * (x + 0.5); my += m[p] * (y + 0.5); }
  const v = {};
  v.D_a = ink / N;
  // edges on L*
  let edges = 0; for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) { const p = y * w + x;
    const gx = L[p - w + 1] + 2 * L[p + 1] + L[p + w + 1] - L[p - w - 1] - 2 * L[p - 1] - L[p + w - 1];
    const gy = L[p + w - 1] + 2 * L[p + w] + L[p + w + 1] - L[p - w - 1] - 2 * L[p - w] - L[p - w + 1];
    if (Math.hypot(gx, gy) / 8 > 8) edges++; }
  v.D_b = edges / N;
  // --- symmetry ---
  let it = 0, un = 0; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const a = M[y * w + x], b = M[y * w + w - 1 - x]; it += a && b; un += a || b; }
  const E = v.D_a / (2 - v.D_a); v.S_a = v.D_a < 1 && un ? ((it / un) - E) / (1 - E) : 0;
  const corrFlip = X => { let s1 = 0, s2 = 0, s11 = 0, s22 = 0, s12 = 0; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const a = X[y * w + x], b = X[y * w + w - 1 - x]; s1 += a; s2 += b; s11 += a * a; s22 += b * b; s12 += a * b; }
    const va = s11 / N - (s1 / N) ** 2, vb = s22 / N - (s2 / N) ** 2; return {r: va > 1e-9 && vb > 1e-9 ? (s12 / N - s1 * s2 / N / N) / Math.sqrt(va * vb) : 0, v: va}; };
  const cs = [corrFlip(L), corrFlip(Aa), corrFlip(Bb)], tv = cs.reduce((s, c) => s + c.v, 0);
  v.S_b = tv ? cs.reduce((s, c) => s + c.r * c.v, 0) / tv : 0;
  // --- balance ---
  const cX = mx / ms, cY = my / ms;
  v.B_a = Math.hypot(cX - w / 2, cY - h / 2) / Math.hypot(w / 2, h / 2);
  v.B_c = Math.abs(cX - w / 2) / (w / 2);
  v.B_d = (cY - h / 2) / (h / 2);
  const apb = []; const pair = (f1, f2) => { let a1 = 0, a2 = 0; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const p = y * w + x, u = (x + 0.5) / w, t = (y + 0.5) / h; if (f1(u, t)) a1 += m[p]; else if (f2(u, t)) a2 += m[p]; } return a1 + a2 ? Math.abs(a1 - a2) / (a1 + a2) : 0; };
  apb.push(pair((u) => u < .5, (u) => u >= .5), pair((u, t) => t < .5, (u, t) => t >= .5), pair((u, t) => u + t < 1, (u, t) => u + t >= 1), pair((u, t) => u - t < 0, (u, t) => u - t >= 0));
  apb.push(pair((u) => Math.abs(u - .5) < .25, (u) => Math.abs(u - .5) >= .25), pair((u, t) => Math.abs(t - .5) < .25, (u, t) => Math.abs(t - .5) >= .25),
    pair((u, t) => Math.abs(u + t - 1) < 0.2929 * 2 / 2 * 1, (u, t) => Math.abs(u + t - 1) >= 0.2929), pair((u, t) => Math.abs(u - t) < 0.2929, (u, t) => Math.abs(u - t) >= 0.2929));
  v.B_b = apb.reduce((a, b) => a + b, 0) / 8;
  // --- colour ---
  let sat = 0, srg = 0, syb = 0, srg2 = 0, syb2 = 0, sC = 0; const P = [];
  const hb36 = new Array(36).fill(0), hb12 = new Array(12).fill(0); let nc = 0;
  for (let p = 0; p < N; p++) { const r = d[4 * p], g = d[4 * p + 1], b = d[4 * p + 2], mxc = Math.max(r, g, b), mnc = Math.min(r, g, b); sat += mxc ? (mxc - mnc) / mxc : 0;
    const rg = r - g, yb = (r + g) / 2 - b; srg += rg; syb += yb; srg2 += rg * rg; syb2 += yb * yb;
    const C = Math.hypot(Aa[p], Bb[p]); sC += C;
    if (C > 15) { nc++; let hu = Math.atan2(Bb[p], Aa[p]) * 180 / Math.PI; if (hu < 0) hu += 360; hb36[Math.floor(hu / 10) % 36]++; hb12[Math.floor(hu / 30) % 12]++; } }
  v.K_a = sat / N;
  const mrg = srg / N, myb = syb / N; v.K_b = (Math.sqrt(Math.max(0, srg2 / N - mrg * mrg + syb2 / N - myb * myb)) + 0.3 * Math.hypot(mrg, myb)) / 255;
  v.K_c = sC / N / 100;
  if (nc >= 0.02 * N) { let H = 0; for (const c of hb36) if (c) { const q = c / nc; H -= q * Math.log(q); } v.U_a = H / Math.log(36); } else v.U_a = 0;
  { const occ = hb12.map(c => c >= 0.01 * nc && nc > 0); if (!occ.some(Boolean)) v.U_c = 0; else { let best = 0, run = 0; for (let i = 0; i < 24; i++) { if (!occ[i % 12]) { run++; best = Math.max(best, run); } else run = 0; } best = Math.min(best, 12); v.U_c = (12 - best) / 12; } }
  { const bins = {}; for (let p = 0; p < N; p++) { const k = key(p); bins[k] = (bins[k] || 0) + 1; }
    const it2 = Object.entries(bins).map(([k, n]) => { const c = cen(+k); return {l: lab(c[0], c[1], c[2]), n}; }).sort((a, b) => b.n - a.n); const grp = [];
    for (const q of it2) { const t = grp.find(g => Math.hypot(g.l[0] - q.l[0], g.l[1] - q.l[1], g.l[2] - q.l[2]) < 15); if (t) t.n += q.n; else grp.push({l: q.l, n: q.n}); }
    const Kd = grp.filter(g => g.n >= 0.02 * N).length; v.U_b = Math.min(1, Math.max(0, (Kd - 1) / 9)); }
  // --- contrast ---
  let sL = 0, sL2 = 0; for (let p = 0; p < N; p++) { sL += L[p]; sL2 += L[p] * L[p]; }
  v.L_a = Math.sqrt(Math.max(0, sL2 / N - (sL / N) ** 2)) / 50;
  const Ls = Float64Array.from(L).sort(); v.L_b = (Ls[Math.floor(0.95 * (N - 1))] - Ls[Math.floor(0.05 * (N - 1))]) / 100;
  v.G_b = sL / N / 100; v.G_a = gl / 100;
  { const I1 = new Float64Array((w + 1) * (h + 1)), I2 = new Float64Array((w + 1) * (h + 1));
    for (let y = 0; y < h; y++) { let r1 = 0, r2 = 0; for (let x = 0; x < w; x++) { const p = y * w + x; r1 += L[p]; r2 += L[p] * L[p]; I1[(y + 1) * (w + 1) + x + 1] = I1[y * (w + 1) + x + 1] + r1; I2[(y + 1) * (w + 1) + x + 1] = I2[y * (w + 1) + x + 1] + r2; } }
    const box = (I, x0, y0, x1, y1) => I[y1 * (w + 1) + x1] - I[y0 * (w + 1) + x1] - I[y1 * (w + 1) + x0] + I[y0 * (w + 1) + x0];
    const sc = [4, 8, 16, 32], ws = sc.map(s => s / 60); let Lc = 0;
    sc.forEach((s, j) => { let acc = 0, n = 0; for (let y = 0; y + s <= h; y += Math.max(1, s / 4)) for (let x = 0; x + s <= w; x += Math.max(1, s / 4)) { const a = s * s, m1 = box(I1, x, y, x + s, y + s) / a, m2 = box(I2, x, y, x + s, y + s) / a; const sd = Math.sqrt(Math.max(0, m2 - m1 * m1)); acc += sd ** 4; n++; } Lc += ws[j] * Math.pow(acc / n, 1 / 4); });
    v.L_c = Lc / 50; }
  // --- interior, tone, components ---
  let inner = 0, smooth = 0; for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) { const p = y * w + x; if (!M[p]) continue; let all = 1;
    for (let dy = -1; dy <= 1 && all; dy++) for (let dx = -1; dx <= 1; dx++) if (!M[p + dy * w + dx]) { all = 0; break; } if (!all) continue; inner++;
    let a = 0, aa = 0; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const q = L[p + dy * w + dx]; a += q; aa += q * q; } const sd = Math.sqrt(Math.max(0, aa / 9 - (a / 9) ** 2)); if (sd > 0.4 && sd < 6) smooth++; }
  v.F_b = ink ? inner / ink : 0; v.P_a = inner ? smooth / inner : 0;
  { let small = 0, nz = 0; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const p = y * w + x; for (const q of [x + 1 < w ? p + 1 : -1, y + 1 < h ? p + w : -1]) { if (q < 0) continue;
      if (d[4 * p] === d[4 * q] && d[4 * p + 1] === d[4 * q + 1] && d[4 * p + 2] === d[4 * q + 2]) continue; nz++; if (dE(p, L[q], Aa[q], Bb[q]) < 5) small++; } }
    v.P_b = nz ? small / nz : 0;
    const u5 = new Set(); for (let p = 0; p < N; p++) u5.add(((d[4 * p] >> 3) << 10) | ((d[4 * p + 1] >> 3) << 5) | (d[4 * p + 2] >> 3)); v.P_c = Math.log(u5.size) / Math.log(N); }
  { const s2 = 4, wc = Math.floor(w / s2), hc = Math.floor(h / s2), mk = new Uint8Array(wc * hc);
    for (let y = 0; y < hc; y++) for (let x = 0; x < wc; x++) { let a = 0; for (let dy = 0; dy < s2; dy++) for (let dx = 0; dx < s2; dx++) a += M[(y * s2 + dy) * w + x * s2 + dx]; mk[y * wc + x] = a >= 8 ? 1 : 0; }
    const lb = new Int32Array(wc * hc); let comps = 0, big = 0, tot = 0; const st = [];
    for (let p0 = 0; p0 < wc * hc; p0++) { if (!mk[p0] || lb[p0]) continue; comps++; let sz = 0; st.push(p0); lb[p0] = comps;
      while (st.length) { const p = st.pop(); sz++; const yy = Math.floor(p / wc), xx = p % wc; for (const [dy, dx] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const y2 = yy + dy, x2 = xx + dx; if (y2 < 0 || x2 < 0 || y2 >= hc || x2 >= wc) continue; const q = y2 * wc + x2; if (mk[q] && !lb[q]) { lb[q] = comps; st.push(q); } } }
      tot += sz; big = Math.max(big, sz); }
    v.F_c = tot ? big / tot : 0; v.components = comps; }
  // --- Gabor orientation energy at 200px ---
  { const w2 = Math.round(w / 2), h2 = Math.round(h / 2), L2 = new Float64Array(w2 * h2);
    for (let y = 0; y < h2; y++) for (let x = 0; x < w2; x++) { let a = 0, n = 0; for (let dy = 0; dy < 2; dy++) for (let dx = 0; dx < 2; dx++) { const yy = 2 * y + dy, xx = 2 * x + dx; if (yy < h && xx < w) { a += L[yy * w + xx]; n++; } } L2[y * w2 + x] = a / n; }
    const R = 6, lam = 4, sig = 2, K = 24, best = new Float64Array(w2 * h2), bk = new Int8Array(w2 * h2), En = [];
    for (let k = 0; k < K; k++) { const th = k * Math.PI / K, kc = [], ks = []; let mc = 0;
      for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++) { const xr = x * Math.cos(th) + y * Math.sin(th), g = Math.exp(-(x * x + y * y) / (2 * sig * sig)); kc.push(g * Math.cos(2 * Math.PI * xr / lam)); ks.push(g * Math.sin(2 * Math.PI * xr / lam)); mc += kc[kc.length - 1]; }
      mc /= kc.length; for (let i = 0; i < kc.length; i++) kc[i] -= mc;
      const Ek = new Float32Array(w2 * h2);
      for (let y = R; y < h2 - R; y++) for (let x = R; x < w2 - R; x++) { let re = 0, im = 0, i = 0; for (let dy = -R; dy <= R; dy++) { const row = (y + dy) * w2 + x; for (let dx = -R; dx <= R; dx++, i++) { const q = L2[row + dx]; re += kc[i] * q; im += ks[i] * q; } }
        const e = Math.hypot(re, im); Ek[y * w2 + x] = e; if (e > best[y * w2 + x]) { best[y * w2 + x] = e; bk[y * w2 + x] = k; } }
      En.push(Ek); }
    const idx = Array.from(best.keys()).filter(i => best[i] > 0).sort((a, b) => best[b] - best[a]).slice(0, 2500);
    const hk = new Array(K).fill(0); let ht = 0; for (const i of idx) { hk[bk[i]] += best[i]; ht += best[i]; }
    let H = 0; for (const c of hk) if (c) { const q = c / ht; H -= q * Math.log2(q); } v.C_b = ht ? H / Math.log2(K) : 0;
    v.O_a = ht ? (hk[0] + hk[12]) / ht : 0;
    let an = 0, nr = 0; for (let ry = 0; ry < 8; ry++) for (let rx = 0; rx < 8; rx++) { const vec = new Array(K).fill(0); let s = 0;
      for (let y = Math.floor(ry * h2 / 8); y < Math.floor((ry + 1) * h2 / 8); y++) for (let x = Math.floor(rx * w2 / 8); x < Math.floor((rx + 1) * w2 / 8); x++) for (let k = 0; k < K; k++) { vec[k] += En[k][y * w2 + x]; s += En[k][y * w2 + x]; }
      if (s <= 1e-6) continue; const mu = 1 / K; an += Math.sqrt(vec.reduce((a, c) => a + (c / s - mu) ** 2, 0) / K); nr++; }
    v.O_c = nr ? an / nr * K : 0; }
  // --- Fourier orientation peaks (256x256) ---
  { const n = 256, re = new Float64Array(n * n), im = new Float64Array(n * n), sc2 = Math.min(n / w, n / h), ox = (n - w * sc2) / 2, oy = (n - h * sc2) / 2; let mean = sL / N;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const sx = Math.floor((x - ox) / sc2), sy = Math.floor((y - oy) / sc2); re[y * n + x] = (sx >= 0 && sy >= 0 && sx < w && sy < h) ? L[sy * w + sx] - mean : 0; }
    const fft1 = (r, i, off, stride) => { const a = new Float64Array(n), b = new Float64Array(n); for (let k = 0; k < n; k++) { a[k] = r[off + k * stride]; b[k] = i[off + k * stride]; }
      for (let i2 = 1, j = 0; i2 < n; i2++) { let bit = n >> 1; for (; j & bit; bit >>= 1) j ^= bit; j ^= bit; if (i2 < j) { [a[i2], a[j]] = [a[j], a[i2]]; [b[i2], b[j]] = [b[j], b[i2]]; } }
      for (let len = 2; len <= n; len <<= 1) { const ang = -2 * Math.PI / len, wr = Math.cos(ang), wi = Math.sin(ang); for (let s = 0; s < n; s += len) { let cr2 = 1, ci = 0; for (let k = 0; k < len / 2; k++) { const ur = a[s + k], ui = b[s + k], vr = a[s + k + len / 2] * cr2 - b[s + k + len / 2] * ci, vi = a[s + k + len / 2] * ci + b[s + k + len / 2] * cr2; a[s + k] = ur + vr; b[s + k] = ui + vi; a[s + k + len / 2] = ur - vr; b[s + k + len / 2] = ui - vi; const t = cr2 * wr - ci * wi; ci = cr2 * wi + ci * wr; cr2 = t; } } }
      for (let k = 0; k < n; k++) { r[off + k * stride] = a[k]; i[off + k * stride] = b[k]; } };
    for (let y = 0; y < n; y++) fft1(re, im, y * n, 1); for (let x = 0; x < n; x++) fft1(re, im, x, n);
    const Sθ = new Float64Array(180);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const fx = x < n / 2 ? x : x - n, fy = y < n / 2 ? y : y - n, r = Math.hypot(fx, fy); if (r < 2 || r > 64) continue; let a = Math.atan2(fy, fx) * 180 / Math.PI; if (a < 0) a += 180; Sθ[Math.floor(a) % 180] += Math.log(1 + Math.hypot(re[y * n + x], im[y * n + x])); }
    const mxS = Math.max(...Sθ), mnS = Math.min(...Sθ), thr = 0.1 * (mxS - mnS); let npk = 0;
    for (let i = 0; i < 180; i++) { const c = Sθ[i]; if (!(c > Sθ[(i + 179) % 180] && c >= Sθ[(i + 1) % 180])) continue;
      let lmin = c, rmin = c; for (let j = 1; j < 90; j++) { lmin = Math.min(lmin, Sθ[(i - j + 180) % 180]); if (Sθ[(i - j + 180) % 180] > c) break; }
      for (let j = 1; j < 90; j++) { rmin = Math.min(rmin, Sθ[(i + j) % 180]); if (Sθ[(i + j) % 180] > c) break; }
      if (c - Math.max(lmin, rmin) > thr) npk++; }
    v.C_c = 1 - Math.min(1, npk / 8); v.fourier_peaks = npk; }
  // --- per text box (full resolution of the crop) ---
  const boxes = [];
  if (A.texts && A.texts.length) { const CW = A.canvas[0], sx = cr[2] / CW;
    for (const [bx, by, bw, bh] of A.texts) { const x0 = Math.max(0, Math.round(bx * sx)), y0 = Math.max(0, Math.round(by * sx)), x1 = Math.min(cr[2], Math.round((bx + bw) * sx)), y1 = Math.min(cr[3], Math.round((by + bh) * sx));
      const W2 = x1 - x0, H2 = y1 - y0; if (W2 < 4 || H2 < 4) { boxes.push(null); continue; }
      const c2 = document.createElement('canvas'); c2.width = W2; c2.height = H2; c2.getContext('2d').drawImage(img, cr[0] + x0, cr[1] + y0, W2, H2, 0, 0, W2, H2);
      const e = c2.getContext('2d').getImageData(0, 0, W2, H2).data, n2 = W2 * H2, cnt = {}; for (let p = 0; p < n2; p++) { const k = ((e[4 * p] >> 4) << 8) | ((e[4 * p + 1] >> 4) << 4) | (e[4 * p + 2] >> 4); cnt[k] = (cnt[k] || 0) + 1; }
      const bgk = +Object.entries(cnt).sort((a, b) => b[1] - a[1])[0][0], bgc = cen(bgk), bl = lab(bgc[0], bgc[1], bgc[2]);
      const mk = new Uint8Array(n2); let ni = 0, il = 0, ia = 0, ib = 0;
      for (let p = 0; p < n2; p++) { const q = lab(e[4 * p], e[4 * p + 1], e[4 * p + 2]); if (Math.hypot(q[0] - bl[0], q[1] - bl[1], q[2] - bl[2]) > 10) { mk[p] = 1; ni++; il += q[0]; ia += q[1]; ib += q[2]; } }
      if (!ni) { boxes.push([0, 0, 0, 0]); continue; }
      const rowInk = []; for (let y = 0; y < H2; y++) { let s = 0; for (let x = 0; x < W2; x++) s += mk[y * W2 + x]; rowInk.push(s >= Math.max(1, 0.02 * W2)); }
      const runsV = []; let r = 0; for (const b of rowInk) { if (b) r++; else if (r) { runsV.push(r); r = 0; } } if (r) runsV.push(r);
      const med = a => { if (!a.length) return 0; const s = a.slice().sort((p, q) => p - q); return s[s.length >> 1]; };
      const fp = med(runsV); const hr = []; for (let y = 0; y < H2; y++) { let n = 0; for (let x = 0; x < W2; x++) { if (mk[y * W2 + x]) n++; else if (n) { hr.push(n); n = 0; } } if (n) hr.push(n); }
      boxes.push([+(fp / sx).toFixed(2), fp ? +(med(hr) / fp).toFixed(4) : 0, +(Math.hypot(il / ni - bl[0], ia / ni - bl[1], ib / ni - bl[2]) / 100).toFixed(4), +(ni / n2).toFixed(4)]); } }
  for (const k in v) v[k] = +(+v[k]).toFixed(4);
  return {id: A.id, v, boxes};
};
'formula probe loaded'
