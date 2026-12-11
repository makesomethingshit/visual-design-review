"""Held-out confirmation (gyeol doc §8): measure 69 new posters with every module, score with frozen formulas."""
import json, math, os, sys, subprocess, warnings
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import Pool
import numpy as np
from PIL import Image
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SETN = os.environ.get("SET", "heldout"); ND = SETN == "newdesigner"
RAW = {"newdesigner": "/home/claude/momadata/raw_nd", "pool_b1": "/home/claude/momadata/raw_pool"}.get(SETN, "/home/claude/momadata/raw_ho" if SETN == "heldout" else f"/home/claude/momadata/raw_{SETN}")
HO = json.load(open({"newdesigner": "newdesigner_sample.json", "pool_b1": "pool_b1_sample.json"}.get(SETN, "heldout_sample.json" if SETN == "heldout" else f"{SETN}_sample.json")))


def download():
    os.makedirs(RAW, exist_ok=True)
    jobs = [(x["id"], x["img"]) for v in HO.values() for x in v if not os.path.exists(f"{RAW}/{x['id']}.jpg")]
    def dl(j):
        i, u = j
        return subprocess.run(["curl", "-sL", "--max-time", "60", "-o", f"{RAW}/{i}.jpg", "-w", "%{http_code}", u], capture_output=True, text=True).stdout
    print("downloads", list(ThreadPoolExecutor(6).map(dl, jobs)).count("200"), "of", len(jobs))


ENG = None
DET = None


def one(pid):
    global ENG, DET
    import materials, lettering, text_run, relation, figurative, typeface, gyeol_run
    if ENG is None:
        from rapidocr_onnxruntime import RapidOCR
        ENG = RapidOCR()
    im = Image.open(f"{RAW}/{pid}.jpg").convert("RGB")
    v = materials.measure(im)
    rgb, lab = lettering._lab(im, lettering.N_T)
    v.update(X_alpha=lettering.spectral_slope(lab[..., 0]), X_flat=lettering.flat_share(rgb))
    t, boxes = text_run.measure(ENG, im)
    v.update(t)
    v.update({k: x for k, x in relation.measure(ENG, im, text_run.measure).items() if k.startswith("R_")})
    import deep_run
    z, emb = deep_run.one(im)
    if SETN in ("posters2026", "posters2026b"): v["_emb"] = [round(float(e), 5) for e in emb]
    v.update(Z_person=z["Z_person"], Z_obj=z["Z_obj"], Z_photo=z["Z_photo"])
    _, _, kk = gyeol_run.feats(im); v.update(kk)
    # typeface: boxes at 1400px from the same OCR pass
    from skimage.color import rgb2lab
    s = 1400 / max(im.size); r = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    L = rgb2lab(np.asarray(r, float) / 255)[..., 0]
    acc = {}
    for b in boxes:
        m = typeface.box_mask(L, b["p"])
        if m is None: continue
        y = typeface.measure_box(m)
        if y is None: continue
        for k, x in y.items():
            if x is None: continue
            acc.setdefault(k, [0, 0]); acc[k][0] += m.size * x; acc[k][1] += m.size
    for k in ["Y_contrast", "Y_weight", "Y_irreg", "Y_terminal", "Y_cond"]:
        v[k] = acc[k][0] / acc[k][1] if k in acc else None
    return pid, v


if __name__ == "__main__":
    download()
    ids = [x["id"] for v in HO.values() for x in v]
    with Pool(int(os.environ.get("POOL", 2))) as p:
        R = dict(p.map(one, ids, chunksize=3))
    json.dump(R, open({"newdesigner": "newdesigner_measures.json", "pool_b1": "pool_b1_measures.json"}.get(SETN, "heldout_measures.json" if SETN == "heldout" else f"{SETN}_measures.json"), "w"), indent=0)
    print("measured", len(R))
