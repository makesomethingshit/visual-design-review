"""Absolute check (formulas doc §31): is a poster's nearest neighbour in the coordinate space judged more alike than a random poster?
Space: base 6 composites + X_alpha + X_flat + R_over + R_split + R_edge. Same designer excluded."""
import json, random
import numpy as np
import triplets as TR

n = TR.n; keys = TR.keys
D = ((TR.new[:, None] - TR.new[None]) ** 2).sum(-1); D[TR.same] = np.inf
order = np.argsort(D, 1)
rnd = random.Random(20261205)
qs = rnd.sample(range(n), 16)
trials = []
for q in qs:
    nn = int(order[q, 0])
    far = [int(j) for j in order[q, 20:] if np.isfinite(D[q, j])]
    trials.append(dict(q=keys[q], nn=keys[nn], rand=keys[rnd.choice(far)], kind="main"))
for t in rnd.sample(trials, 2):
    trials.append(dict(t, kind="repeat"))
rnd.shuffle(trials)
for k, t in enumerate(trials):
    t["n"] = k + 1; t["nn_left"] = rnd.random() < 0.5
json.dump(trials, open("nn_vs_random.json", "w"), indent=1)
print(len(trials))
