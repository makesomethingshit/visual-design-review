"""§18 synthetic palettes: 30 images per scheme type built to the rule; accuracy of classify()."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
import scheme as S, handles_synth as HS
rng = np.random.default_rng(20261212)


def pal(t):
    h0 = rng.uniform(0, 360)
    if t == "무채색": return [HS.lch(95, 0, 0), HS.lch(20, 0, 0), HS.lch(60, 0, 0)]
    if t == "까마이외": L0, C0 = rng.uniform(45, 75), rng.uniform(25, 50); return [HS.lch(L0, C0, h0), HS.lch(L0 + 8, C0 - 6, h0 + 8), HS.lch(L0 - 6, C0 + 5, h0 - 6)]
    if t == "포 까마이외": L0, C0 = rng.uniform(45, 75), rng.uniform(25, 50); return [HS.lch(L0, C0, h0), HS.lch(L0 + 8, C0 + 8, h0 + 35), HS.lch(L0 - 5, C0, h0 + 18)]
    if t == "톤 온 톤": return [HS.lch(85, 20, h0), HS.lch(55, 45, h0 + 10), HS.lch(25, 30, h0 + 20)]
    if t == "톤 인 톤": L0 = rng.uniform(78, 88); return [HS.lch(L0, 30, h0), HS.lch(L0 + 2, 32, h0 + 100), HS.lch(L0 - 2, 28, h0 + 200)]
    if t == "보색·대비": return [HS.lch(50, 60, h0), HS.lch(80, 40, h0 + 180), HS.lch(95, 0, 0)]
    if t == "중차 색상": return [HS.lch(55, 60, h0), HS.lch(80, 30, h0 + 90), HS.lch(95, 0, 0)]
    if t == "단색 강조": return [HS.lch(96, 0, 0), HS.lch(15, 0, 0), HS.lch(55, 65, h0)]


def img(cols):
    im = Image.new("RGB", (600, 850), cols[0]); d = ImageDraw.Draw(im)
    d.rectangle([60, 80, 540, 420], fill=cols[1]); d.ellipse([150, 470, 470, 790], fill=cols[2]); return im


if __name__ == "__main__":
    res = {}; conf = {}
    for t in S.TYPES:
        got = [S.classify(S.main_colours(img(pal(t)))) for _ in range(30)]
        res[t] = round(sum(g == t for g in got) / 30, 2); conf[t] = {g: got.count(g) for g in set(got)}
        print(t, res[t], conf[t])
    acc = float(np.mean(list(res.values()))); print("mean", round(acc, 3))
    json.dump(dict(per_type=res, confusion=conf, mean=acc), open("scheme_synth.json", "w"), ensure_ascii=False, indent=1)
