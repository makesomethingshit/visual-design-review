"""§15 synthetic L1 for treatment detectors: 60 base posters x (none, each treatment)."""
import json, sys, warnings
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage as ndi
from sklearn.metrics import roc_auc_score
warnings.filterwarnings("ignore")
import handles_synth as HS, treatments as TR
W, H = HS.W, HS.H
KINDS = ["none", "grain", "grad", "dot", "chrome", "pixel", "duo", "ink", "stretch"]
DET = {"grain": "TR_grain", "grad": "TR_grad", "dot": "TR_dot", "chrome": "TR_chrome", "pixel": "TR_pixel", "duo": "TR_duo", "ink": "TR_ink", "stretch": "TR_stretch"}


def fractal(rng, h, w):
    n = np.zeros((h, w))
    for s in (32, 16, 8, 4, 2, 1):  # 1/f-like texture without interpolation-grid artefacts
        n += ndi.gaussian_filter(rng.standard_normal((h, w)), s) * s ** 1.5
    return (n - n.min()) / (np.ptp(n) + 1e-9)


def make(seed, kind):
    rng = np.random.default_rng(seed); lo = HS.layout(seed)
    if kind == "ink":  # three spot inks with multiply overlaps
        inks = [np.array(HS.lch(r.uniform(45, 75), r.uniform(50, 75), r.uniform(0, 360))) for r in [rng] * 3]
        im = Image.new("RGB", (W, H), (245, 243, 236)); A = np.asarray(im, float) / 255
        cx, cy = W * rng.uniform(0.35, 0.6), H * rng.uniform(0.3, 0.45)
        for k in range(3):  # three overlapping ink shapes so overprint colours appear
            r_ = rng.uniform(170, 260); ox, oy = cx + rng.uniform(-150, 150), cy + rng.uniform(-150, 150)
            m = Image.new("L", (W, H), 0); dd = ImageDraw.Draw(m); (dd.rectangle if k % 2 else dd.ellipse)([ox - r_, oy - r_, ox + r_, oy + r_], fill=255)
            mm = np.asarray(m) > 0; A[mm] *= inks[k % 3] / 255
        im = Image.fromarray((A * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        fh = ImageFont.truetype(HS.BOLD, lo["hs"]); fi = ImageFont.truetype(HS.REG, 30); y = H - 140 - len(lo["info"]) * 46 - lo["hs"] * 1.3
        d.text((60, y), lo["head"].upper(), font=fh, fill=(20, 20, 20)); y += lo["hs"] * 1.4
        for line in lo["info"]: d.text((60, y), line.upper(), font=fi, fill=(20, 20, 20)); y += 46
        return im
    im = HS.draw(lo)
    if kind == "none": return im
    A = np.asarray(im, float)
    x0, y0 = int(rng.uniform(80, W * 0.4)), int(rng.uniform(80, H * 0.4)); w_, h_ = int(W * 0.45), int(H * 0.35)
    if kind == "grain":
        A = A + rng.normal(0, 14, A.shape[:2])[..., None]
    elif kind == "grad":
        yy, xx = np.mgrid[0:h_, 0:w_]; c1, c2 = np.array(HS.lch(70, 60, rng.uniform(0, 360))), np.array(HS.lch(60, 60, rng.uniform(0, 360)))
        t = ndi.gaussian_filter(fractal(rng, h_, w_), 20); t = (t - t.min()) / (np.ptp(t) + 1e-9)
        A[y0:y0 + h_, x0:x0 + w_] = c1 * (1 - t[..., None]) + c2 * t[..., None]
    elif kind == "dot":
        sub = Image.fromarray(A[y0:y0 + h_, x0:x0 + w_].astype(np.uint8)); dd = ImageDraw.Draw(sub)
        for yy in range(0, h_, 10):
            for xx in range(0, w_, 10):
                r = 1 + 3.5 * (xx / w_); dd.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(20, 20, 20))
        A[y0:y0 + h_, x0:x0 + w_] = np.asarray(sub, float)
    elif kind == "chrome":
        yy, xx = np.mgrid[0:h_, 0:w_]; cy, cx, R = h_ / 2, w_ / 2, min(h_, w_) / 2.2
        d = np.hypot(yy - cy, xx - cx) / R; ang = np.arctan2(yy - cy, xx - cx)
        v = 0.5 + 0.5 * np.sin(6 * d + 2 * ang) ** 3; v = np.where(d < 1, v, np.nan)
        reg = A[y0:y0 + h_, x0:x0 + w_]; mm = ~np.isnan(v)
        reg[mm] = (40 + 210 * v[mm])[:, None] * np.array([1, 1, 1.03]); A[y0:y0 + h_, x0:x0 + w_] = reg
    elif kind == "pixel":
        small = (rng.random((h_ // 24, w_ // 24)) > 0.55)
        big = np.kron(small, np.ones((24, 24), bool))[:h_, :w_]; reg = A[y0:y0 + big.shape[0], x0:x0 + big.shape[1]]
        reg[big] = np.array(HS.lch(40, 60, rng.uniform(0, 360))); A[y0:y0 + big.shape[0], x0:x0 + big.shape[1]] = reg
    elif kind == "duo":
        t = fractal(rng, h_, w_); c1, c2 = np.array(HS.lch(25, 40, rng.uniform(0, 360))), np.array(HS.lch(88, 35, rng.uniform(0, 360)))
        A[y0:y0 + h_, x0:x0 + w_] = c1 * (1 - t[..., None]) + c2 * t[..., None]
    elif kind == "stretch":
        im2 = HS.draw(dict(lo, info=[]), case="upper"); d = ImageDraw.Draw(im2)
        f = ImageFont.truetype(HS.BOLD, 90); txt = lo["head"].upper(); tw = int(f.getlength(txt)) + 20
        tile = Image.new("RGBA", (tw, 120), (0, 0, 0, 0)); ImageDraw.Draw(tile).text((10, 5), txt, font=f, fill=(20, 20, 20, 255))
        tile = tile.resize((max(40, int(tw * 0.42)), 260))
        im2.paste(tile, (60, 200), tile); return im2
    if kind == "duo":  # also put a full-colour continuous-tone region into 'none' comparison handled by base? (base has none)
        pass
    return Image.fromarray(np.clip(A, 0, 255).astype(np.uint8))


ENG = None


def one(args):
    global ENG
    seed, kind = args; im = make(seed, kind); v = TR.all_but_stretch(im)
    if ENG is None:
        from rapidocr_onnxruntime import RapidOCR
        ENG = RapidOCR()
    import text_run
    _, boxes = text_run.measure(ENG, im); v["TR_stretch"] = TR.stretch(boxes)
    return dict(seed=seed, kind=kind, **v)


if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 55000
    rows = Pool(4).map(one, [(SEED + i, k) for i in range(N) for k in KINDS], chunksize=4)
    json.dump(rows, open(f"treat_synth_rows_{SEED}.json", "w"))
    out = {}
    for k, det in DET.items():
        pos = [r[det] for r in rows if r["kind"] == k]; neg = [r[det] for r in rows if r["kind"] == "none"]
        y = [1] * len(pos) + [0] * len(neg); s = pos + neg; ok = [i for i, v in enumerate(s) if v is not None]
        auc = roc_auc_score([y[i] for i in ok], [s[i] for i in ok])
        cross = {}
        for k2 in KINDS[1:]:
            if k2 == k: continue
            p2 = [r[det] for r in rows if r["kind"] == k2 and r[det] is not None]; n2 = [v for v in neg if v is not None]
            cross[k2] = round(roc_auc_score([1] * len(p2) + [0] * len(n2), p2 + n2), 2)
        out[k] = dict(auc=round(auc, 3), worst_cross=max(cross.items(), key=lambda kv: kv[1]), passed=auc >= 0.9 and max(cross.values()) <= 0.65, cross=cross)
        print(k, out[k]["auc"], "worst cross", out[k]["worst_cross"], "PASS" if out[k]["passed"] else "fail")
    json.dump(out, open(f"treat_synth_results_{SEED}.json", "w"), indent=1)
    c = Image.new("RGB", (9 * 120, 175), "white")
    for j, k in enumerate(KINDS):
        im = make(55000, k); im.thumbnail((115, 170)); c.paste(im, (j * 120, 0))
    c.save("samples/treatments.png")
