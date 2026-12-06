"""§15 real posters: run the 8 detectors on the 1,001 (minus non-posters). Resumable: python3 treat_real.py <seconds>."""
import csv, json, os, sys, time, warnings
from multiprocessing import Pool
from PIL import Image
warnings.filterwarnings("ignore")
REL = json.load(open("genre_relabel.json"))["labels"]
META = {}
for f in ["/home/claude/corpus2026/posters-2026/meta.csv", "/home/claude/corpus2026/posters-2026b/meta.csv"]:
    for r in csv.DictReader(open(f, encoding="utf-8")): META[r["file"][:-4]] = r
ids = sorted(i for i in META if REL.get(i) != "포스터 아님")


def path(i):
    for d in ["raw_posters2026t", "raw_posters2026", "raw_posters2026b"]:
        p = f"/home/claude/momadata/{d}/{i}.jpg"
        if os.path.exists(p): return p


ENG = None


def one(i):
    global ENG
    import treatments as TR, text_run
    if ENG is None:
        from rapidocr_onnxruntime import RapidOCR
        ENG = RapidOCR()
    im = Image.open(path(i)).convert("RGB"); v = TR.all_but_stretch(im)
    _, boxes = text_run.measure(ENG, im); v["TR_stretch"] = TR.stretch(boxes)
    return i, v


if __name__ == "__main__":
    P = "treat_real.json"; store = json.load(open(P)) if os.path.exists(P) else {}
    todo = [i for i in ids if i not in store]; t0 = time.time(); budget = float(sys.argv[1]) if len(sys.argv) > 1 else 540
    with Pool(4) as pool:
        while todo and time.time() - t0 < budget:
            b, todo = todo[:32], todo[32:]
            for k, v in pool.map(one, b): store[k] = v
            json.dump(store, open(P, "w"))
    print(len(store), "of", len(ids))
