"""§9 measures on the held-out 69 (re-runs OCR; heldout_run did not keep boxes)."""
import json, warnings
from multiprocessing import Pool
from PIL import Image
warnings.filterwarnings("ignore")
import os
SETN = os.environ.get("SET", "heldout"); ND = SETN == "newdesigner"
RAW = {"newdesigner": "/home/claude/momadata/raw_nd", "heldout": "/home/claude/momadata/raw_ho"}.get(SETN, f"/home/claude/momadata/raw_{SETN}"); ENG = None


def one(pid):
    global ENG
    import text_run, gridillu
    if ENG is None:
        from rapidocr_onnxruntime import RapidOCR
        ENG = RapidOCR()
    im = Image.open(f"{RAW}/{pid}.jpg").convert("RGB")
    _, boxes = text_run.measure(ENG, im)
    ps = [b["p"] for b in boxes]
    v, tb = gridillu.grid_measures(im, ps)
    v.update(gridillu.illu_measures(im, tb)); v.update(gridillu.text_case(boxes)); v.update(gridillu.baseline_wobble(im, ps))
    return pid, v


if __name__ == "__main__":
    HO = json.load(open({"newdesigner": "newdesigner_sample.json", "heldout": "heldout_sample.json"}.get(SETN, f"{SETN}_sample.json"))); ids = [x["id"] for v in HO.values() for x in v]
    out = dict(Pool(int(os.environ.get("POOL", 3))).map(one, ids, chunksize=3))
    json.dump(out, open({"newdesigner": "newdesigner_gridillu.json", "heldout": "heldout_gridillu.json"}.get(SETN, f"{SETN}_gridillu.json"), "w"), indent=0); print("done", len(out))
