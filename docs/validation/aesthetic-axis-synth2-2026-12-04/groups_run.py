"""Measure exploration set + style-group sample (formulas doc §25)."""
import json, os, sys
from multiprocessing import Pool
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import materials

EXPL = json.load(open("/home/claude/judge/all_urls.json"))
GRP = json.load(open("/home/claude/momadata/groups.json"))
DROP = {"plate"}


def load(key):
    if key.startswith("G:"):
        return Image.open(f"/home/claude/momadata/raw/{key[2:]}.jpg").convert("RGB")
    url, crop = EXPL[key]
    im = Image.open("/home/claude/judge/raw/" + key.replace(":", "_")).convert("RGB")
    return im.crop((crop[0], crop[1], crop[0] + crop[2], crop[1] + crop[3])) if crop else im


def one(key):
    try:
        return key, materials.measure(load(key))
    except Exception as e:
        return key, {"error": str(e)}


if __name__ == "__main__":
    keys = sorted(EXPL) + [f"G:{x['id']}" for g in GRP.values() for x in g]
    with Pool(2) as p:
        R = dict(p.map(one, keys))
    json.dump(R, open("groups_materials.json", "w"), indent=0)
    print(len(R), [k for k, v in R.items() if "error" in v])
