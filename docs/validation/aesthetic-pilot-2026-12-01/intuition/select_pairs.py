"""Pick poster pairs for the intuition comparison (formulas doc §17, hypotheses doc 'intuition comparison').

conflict: hypothesis A and B order the pair oppositely, each by >= 0.35 in percentile rank
agree:    both order it the same way by >= 0.5 (checks the question is understood)
small:    the unused pair with the smallest larger-of-two rank difference (checks how often '비슷함' is used near zero)
"""
import json, random, itertools
random.seed(20261203)
R = json.load(open('/home/claude/visual-design-review/docs/validation/aesthetic-pilot-2026-12-01/hypotheses.json'))
dup = {"7848", "7862", "7233", "6257", "6775", "7767", "8735", "101455", "8838", "8837", "8780", "8108"}
pool = {k: v for k, v in R.items() if not (k.startswith('M:') and k[2:] in dup)}
AX = {  # axis: question, hypothesis pairs; each hypothesis high = the question's answer
  'sym':  ('어느 쪽이 더 좌우 대칭으로 보이나요?', [('S_a', 'S_b')]),
  'hier': ('어느 쪽이 크기·굵기 위계가 더 강하게 보이나요? (가장 눈에 띄는 글자가 나머지를 압도함)', [('H_a2', 'H_c'), ('H_a', 'H_c')]),
  'mod':  ('어느 쪽이 요소들의 크기·간격이 더 통일되어(같은 모듈로) 보이나요?', [('M_a', 'M_b')]),
  'curve':('어느 쪽이 더 곡선적으로 보이나요? (직각·직선의 반대)', [('C_a', 'C_b')]),
  'fill': ('어느 쪽이 더 색면 위주로 보이나요? (선·글자 위주의 반대)', [('F_a', 'F_b'), ('F_b', 'F_c')]),
}
def pct(h, ids):
    xs = sorted(pool[i][h] for i in ids)
    return {i: (sum(x < pool[i][h] for x in xs) + 0.5 * (sum(x == pool[i][h] for x in xs) - 1)) / (len(xs) - 1) for i in ids}
trials = []
for ax, (q, hps) in AX.items():
    used = set()
    for a, b in hps:
        ids = [i for i in pool if pool[i].get(a) is not None and pool[i].get(b) is not None]
        pa, pb = pct(a, ids), pct(b, ids)
        cand = []
        for x, y in itertools.combinations(ids, 2):
            da, db = pa[x] - pa[y], pb[x] - pb[y]
            cand.append((x, y, da, db))
        def take(kind, n, ok, score):
            got = 0
            for x, y, da, db in sorted((c for c in cand if ok(c[2], c[3])), key=lambda c: -score(c[2], c[3])):
                if got == n: break
                if x in used or y in used: continue
                used.update((x, y)); got += 1
                trials.append(dict(axis=ax, q=q, kind=kind, ha=a, hb=b, x=x, y=y, da=round(da, 2), db=round(db, 2),
                                   va=[pool[x][a], pool[y][a]], vb=[pool[x][b], pool[y][b]]))
        take('conflict', 4 if len(hps) == 1 else 3, lambda da, db: da * db < 0 and min(abs(da), abs(db)) >= 0.35, lambda da, db: min(abs(da), abs(db)))
        take('agree', 1, lambda da, db: da * db > 0 and min(abs(da), abs(db)) >= 0.5, lambda da, db: min(abs(da), abs(db)))
    # one small-difference pair per axis, on the first hypothesis pair
    a, b = hps[0]; ids = [i for i in pool if pool[i].get(a) is not None and pool[i].get(b) is not None]
    pa, pb = pct(a, ids), pct(b, ids)
    x, y = min((c for c in itertools.combinations(ids, 2) if c[0] not in used and c[1] not in used),
               key=lambda c: max(abs(pa[c[0]] - pa[c[1]]), abs(pb[c[0]] - pb[c[1]])) + 1e-3 * random.random())
    trials.append(dict(axis=ax, q=q, kind='small', ha=a, hb=b, x=x, y=y, da=round(pa[x] - pa[y], 2), db=round(pb[x] - pb[y], 2), va=[pool[x][a], pool[y][a]], vb=[pool[x][b], pool[y][b]]))
# repeats: 3 conflict trials shown again, sides swapped, to measure the judge's own consistency
rep = random.sample([t for t in trials if t['kind'] == 'conflict'], 3)
for t in rep: trials.append(dict(t, kind='repeat', x=t['y'], y=t['x'], da=-t['da'], db=-t['db'], va=t['va'][::-1], vb=t['vb'][::-1]))
random.shuffle(trials)
for n, t in enumerate(trials): t['n'] = n + 1; t['left_is_x'] = random.random() < 0.5
json.dump(trials, open('trials.json', 'w'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(trials), Counter((t['axis'], t['kind']) for t in trials))
