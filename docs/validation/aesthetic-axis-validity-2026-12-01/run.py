"""Run every intervention on N base posters and write results.json and matrix.md."""
import copy, json, statistics as st, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import synth as s
mr = s.mr
COORDS = list(mr.COORDS)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 12

def spearman(a, b):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
            for k in range(i, j + 1): r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    ra, rb = rank(a), rank(b)
    ma, mb = st.mean(ra), st.mean(rb)
    sa = sum((x - ma) ** 2 for x in ra) ** .5; sb = sum((y - mb) ** 2 for y in rb) ** .5
    return sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / (sa * sb) if sa and sb else None

if __name__ == "__main__":
    t0 = time.time(); rows = []
    tmp = Path(tempfile.mkdtemp())
    for name, (target, sign, fn) in s.IV.items():
        for seed in range(1, N + 1):
            vals = []
            for t in range(5):
                p = s.base(seed); fn(p, t)
                png = tmp / f"{name}-{seed}-{t}.png"
                lay = s.render(p, png)
                m = mr.measure(mr.load_layout(lay), image=png)
                vals.append(m["u"])
            rows.append({"iv": name, "seed": seed, "u": vals})
        print(name, "%.0fs" % (time.time() - t0), flush=True)
    json.dump(rows, open(Path(__file__).parent / "results.json", "w"))
