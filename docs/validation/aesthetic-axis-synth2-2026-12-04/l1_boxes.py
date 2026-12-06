"""Per-box records under perturbation for gyeol §13 (aggregation alternatives)."""
import json, sys, warnings
from multiprocessing import Pool
import numpy as np, cv2
from PIL import Image
warnings.filterwarnings("ignore")
import l1_gyeol
KINDS = ["orig", "r800", "jpg60", "crop1"]; ENG = None


def rec(im):
    import text_run, typeface, relation, gridillu
    from skimage.color import rgb2lab
    _, boxes = text_run.measure(ENG, im)
    s = 1400 / max(im.size); r = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    W, H = r.size
    L = rgb2lab(np.asarray(r, float) / 255)[..., 0]; out = []
    for b in boxes:
        m = typeface.box_mask(L, b["p"]); y = typeface.measure_box(m) if m is not None else None
        bl = None
        if m is not None and m.sum() >= 20:
            cols = [np.where(m[:, x])[0] for x in range(m.shape[1])]; xs = [x for x, c in enumerate(cols) if len(c)]
            if len(xs) >= 5:
                bot = np.array([cols[x].max() for x in xs], float); a, c = np.polyfit(xs, bot, 1)
                bl = float((bot - (a * np.array(xs) + c)).std() / m.shape[0])
        out.append(dict(a=b["a"], ang=b["ang"], h=b["h"], x0=b["x0"], x1=b["x1"], Y=y, Y_base=bl))
    tb = gridillu.boxes_from_p([b["p"] for b in boxes])
    P = relation.picture_mask(r, tb)
    n, lb, st, _ = cv2.connectedComponentsWithStats(P.astype(np.uint8), connectivity=8)
    pics = [[int(st[j, 0]), int(st[j, 0] + st[j, 2]), int(st[j, 3])] for j in range(1, n) if st[j, 4] >= 0.005 * W * H]
    return dict(W=W, boxes=out, pics=pics)


def one(key):
    global ENG
    if ENG is None:
        from rapidocr_onnxruntime import RapidOCR
        ENG = RapidOCR()
    import groups_run
    im = groups_run.load(key).convert("RGB")
    return key, {k: rec(im if k == "orig" else l1_gyeol.perturb(im, k)) for k in KINDS}


if __name__ == "__main__":
    keys = list(json.load(open("text_boxes.json")))
    with Pool(4) as p: R = dict(p.map(one, keys, chunksize=2))
    json.dump(R, open("l1_boxes.json", "w")); print("done", len(R))
