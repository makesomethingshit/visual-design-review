import json, os, warnings
from multiprocessing import Pool
from PIL import Image
warnings.filterwarnings("ignore")
import scheme
ids = sorted(json.load(open("tone_real.json")))
def path(i):
    for d in ["raw_posters2026t", "raw_posters2026", "raw_posters2026b"]:
        p = f"/home/claude/momadata/{d}/{i}.jpg"
        if os.path.exists(p): return p
def one(i): return i, scheme.describe(Image.open(path(i)))
if __name__ == "__main__":
    with Pool(2) as p: R = dict(p.map(one, ids, chunksize=8))
    json.dump(R, open("scheme_real.json", "w"), ensure_ascii=False)
    from collections import Counter; print(Counter(v["scheme"] for v in R.values()).most_common())
