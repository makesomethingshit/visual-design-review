import json, os, warnings
from multiprocessing import Pool
from PIL import Image
warnings.filterwarnings("ignore")
import tone
ids = sorted(json.load(open("treat_real.json")))
def path(i):
    for d in ["raw_posters2026t", "raw_posters2026", "raw_posters2026b"]:
        p = f"/home/claude/momadata/{d}/{i}.jpg"
        if os.path.exists(p): return p
def one(i): return i, tone.describe(Image.open(path(i)))
if __name__ == "__main__":
    with Pool(4) as p: R = dict(p.map(one, ids, chunksize=8))
    json.dump(R, open("tone_real.json", "w")); print(len(R))
