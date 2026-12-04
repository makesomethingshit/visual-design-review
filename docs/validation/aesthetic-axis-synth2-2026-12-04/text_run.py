"""Text measures from RapidOCR boxes (formulas doc §27)."""
import json, math, os, sys
import numpy as np
from PIL import Image
from scipy.stats import rankdata, kruskal
from skimage.color import rgb2lab
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from groups_run import load
from groups_test import knn_rate

N_T = 1400


def measure(eng, img):
    img = img.convert("RGB"); s = N_T / max(img.size)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
    W, H = img.size
    res, _ = eng(np.asarray(img))
    boxes = []
    for box, txt, sc in (res or []):
        if float(sc) < 0.5:
            continue
        p = np.array(box, float)
        e1, e2 = p[1] - p[0], p[3] - p[0]
        l1, l2 = np.hypot(*e1), np.hypot(*e2)
        long, short = (e1, l2) if l1 >= l2 else (e2, l1)
        ang = math.degrees(math.atan2(long[1], long[0])) % 180
        boxes.append(dict(p=p.tolist(), h=float(short), a=float(l1 * l2), ang=ang, x0=float(p[:, 0].min()), y0=float(p[:, 1].min()), x1=float(p[:, 0].max()), y1=float(p[:, 1].max()), txt=txt))
    L = rgb2lab(np.asarray(img, float) / 255)[..., 0]
    v = {"T_n": len(boxes)}
    v["T_area"] = sum(b["a"] for b in boxes) / (W * H)
    if boxes:
        a = np.array([b["a"] for b in boxes])
        ax = np.array([min(b["ang"], 180 - b["ang"]) < 3 or abs(b["ang"] - 90) < 3 for b in boxes], float)
        v["T_lin"] = float((a * ax).sum() / a.sum())
        hz = [b for b in boxes if min(b["ang"], 180 - b["ang"]) < 3]
        v["T_flush"] = float(np.mean([any(abs(b["x0"] - o["x0"]) < 0.01 * W for o in hz if o is not b) for b in hz])) if len(hz) >= 3 else None
        hs = np.array([b["h"] for b in boxes])
        v["T_scale"] = float(hs.max() / np.median(hs)) if len(hs) >= 2 else None
        busy = []
        for b in boxes:
            m = 0.3 * b["h"]
            X0, Y0, X1, Y1 = int(max(0, b["x0"] - m)), int(max(0, b["y0"] - m)), int(min(W, b["x1"] + m)), int(min(H, b["y1"] + m))
            ring = np.ones((Y1 - Y0, X1 - X0), bool)
            ring[int(b["y0"]) - Y0:int(b["y1"]) - Y0, int(b["x0"]) - X0:int(b["x1"]) - X0] = False
            vals = L[Y0:Y1, X0:X1][ring]
            if vals.size: busy.append(vals.std() / 50)
        v["T_busy"] = float(np.median(busy)) if busy else None
    else:
        v.update(T_lin=None, T_flush=None, T_scale=None, T_busy=None)
    return v, boxes


if __name__ == "__main__":
    from rapidocr_onnxruntime import RapidOCR
    eng = RapidOCR()
    G = json.load(open("groups_results.json")); keys, lab = G["keys"], G["labels"]
    R, BX = {}, {}
    for k in keys:
        R[k], BX[k] = measure(eng, load(k))
    json.dump(R, open("text_materials.json", "w"), indent=0)
    json.dump({k: [dict(p=b["p"], txt=b["txt"]) for b in v] for k, v in BX.items()}, open("text_boxes.json", "w"), ensure_ascii=False)
    idx = [i for i, k in enumerate(keys) if k in lab]
    y = np.array([lab[keys[i]] for i in idx]); groups = sorted(set(y))
    T = ["T_n", "T_area", "T_lin", "T_flush", "T_scale", "T_busy"]
    rk = {}
    out = {}
    for m in T:
        x = np.array([np.nan if R[k][m] is None else (math.log1p(R[k][m]) if m == "T_n" else R[k][m]) for k in keys], float)
        x[np.isnan(x)] = np.nanmedian(x)
        r = (rankdata(x) - 1) / (len(x) - 1); rk[m] = r
        h = kruskal(*[r[idx][y == g] for g in groups])
        nnull = sum(R[keys[i]][m] is None for i in idx)
        out[m] = dict(H=round(float(h.statistic), 1), p=float(h.pvalue), null_in_88=nnull,
                      means={g: round(float(np.mean(r[idx][y == g])), 2) for g in groups})
        print(f"{m:8s} H={out[m]['H']:5.1f} p={out[m]['p']:.1e} null={nnull}", out[m]["means"])
    I = json.load(open("imgtype_materials.json"))
    ri = {m: (rankdata([I[k][m] for k in keys]) - 1) / (len(keys) - 1) for m in ["X_alpha", "X_flat"]}
    Xc = np.column_stack([np.array(G["composite"][a]) for a in G["composite"]])
    Xall = np.column_stack([Xc, ri["X_alpha"], ri["X_flat"]] + [rk[m] for m in T])[idx]
    rng = np.random.default_rng(20261204)
    obs = knn_rate(Xall, y); null = np.array([knn_rate(Xall, rng.permutation(y)) for _ in range(1000)])
    print("all (6+2+6) knn", round(obs, 3), "null", round(float(null.mean()), 3), "p", float((null >= obs).mean()), "(previous 0.202)")
    Xt = np.column_stack([rk[m] for m in T])[idx]
    obs_t = knn_rate(Xt, y); print("text-only knn", round(obs_t, 3))
    out["knn_all"] = dict(knn=obs, null=float(null.mean()), p=float((null >= obs).mean())); out["knn_text_only"] = obs_t
    json.dump(out, open("text_results.json", "w"), indent=1, ensure_ascii=False)
