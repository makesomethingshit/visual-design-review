"""L1 measurement reliability (formulas doc §22)."""
import io, json, os, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image
from scipy.stats import spearmanr
sys.path.insert(0, os.path.dirname(__file__))
import hyp

RAW = next((a for a in sys.argv[1:] if not a.startswith("--")), "/home/claude/judge/raw")
URLS = json.load(open("/home/claude/judge/all_urls.json"))
NAMES = ["C_e", "C_e0", "F_b", "M_e", "C_b", "P_a"]
OUT = ""
if "--module" in sys.argv:
    NAMES, OUT = ["M_i", "M_j"], "_module"
    sys.argv.remove("--module")


def perturb(im, kind):
    if kind == "orig":
        return im
    if kind in ("r512", "r300"):
        n = int(kind[1:]); s = n / max(im.size)
        return im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    if kind == "jpg60":
        b = io.BytesIO(); im.save(b, "JPEG", quality=60); b.seek(0); return Image.open(b).convert("RGB")
    if kind == "crop1":
        dx, dy = round(im.width * 0.01), round(im.height * 0.01)
        return im.crop((dx, dy, im.width - dx, im.height - dy))


def one(key):
    url, crop = URLS[key]
    im = Image.open(os.path.join(RAW, key.replace(":", "_"))).convert("RGB")
    if crop:
        im = im.crop((crop[0], crop[1], crop[0] + crop[2], crop[1] + crop[3]))
    return key, {k: hyp.measure(perturb(im, k), NAMES) for k in ["orig", "r512", "r300", "jpg60", "crop1"]}


if __name__ == "__main__":
    with Pool(2) as p:
        R = dict(p.map(one, sorted(URLS)))
    json.dump(R, open(f"l1_rows{OUT}.json", "w"), indent=0)
    out = {}
    for h in NAMES:
        out[h] = {}
        for k in ["r512", "r300", "jpg60", "crop1"]:
            pr = [(R[i]["orig"][h], R[i][k][h]) for i in R if R[i]["orig"][h] is not None and R[i][k][h] is not None]
            a, b = np.array(pr).T
            out[h][k] = dict(n=len(pr), rho=round(float(spearmanr(a, b).statistic), 3), mad=round(float(np.median(np.abs(a - b))), 4))
        out[h]["passed"] = all(out[h][k]["rho"] >= 0.9 for k in ["r512", "jpg60", "crop1"])
    json.dump(out, open(f"l1_results{OUT}.json", "w"), indent=1)
    for h, v in out.items():
        print(h, "PASS" if v["passed"] else "fail", {k: (x["rho"], x["mad"], x["n"]) for k, x in v.items() if k != "passed"})
