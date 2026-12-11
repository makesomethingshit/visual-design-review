"""Resumable measurement for large sets: SET=<name> python3 resumable_measure.py <seconds>. Saves after every batch."""
import json, os, sys, time, warnings
from multiprocessing import Pool
warnings.filterwarnings("ignore")
SETN = os.environ["SET"]; BUDGET = float(sys.argv[1]) if len(sys.argv) > 1 else 540
import heldout_run as HR, heldout_gridillu as HG
ids = [x["id"] for v in json.load(open(f"{SETN}_sample.json")).values() for x in v]
paths = {"m": f"{SETN}_measures.json", "g": f"{SETN}_gridillu.json"}
store = {k: (json.load(open(p)) if os.path.exists(p) else {}) for k, p in paths.items()}
t0 = time.time()
with Pool(4) as pool:
    for key, fn in (("m", HR.one), ("g", HG.one)):
        todo = [i for i in ids if i not in store[key]]
        while todo and time.time() - t0 < BUDGET:
            batch, todo = todo[:24], todo[24:]
            for k, v in pool.map(fn, batch): store[key][k] = v
            json.dump(store[key], open(paths[key], "w"))
print({k: len(v) for k, v in store.items()}, "of", len(ids))
