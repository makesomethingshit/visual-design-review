"""gyeol §14: confirmation set of designers never used (not in the 88, the exploration set, or the held-out 69)."""
import csv, json, sys
import numpy as np
CAND = {
    "constructivist": ["Varvara Stepanova", "Lyubov Popova", "Aleksei Gan", "Solomon Telingater", "Mikhail Dlugach", "Anton Lavinsky", "Dmitrii Bulanov", "Grigorii Borisov", "Nikolai Sidelnikov", "Natalia Pinus", "Vasilii Elkin", "Elizaveta Ignatovich"],
    "swiss": ["Emil Ruder", "Siegfried Odermatt", "Rosmarie Tissi", "Hans Neuburg", "Carlo Vivarelli", "Ernst Keller", "Theo H. Ballmer", "Max Bill", "Gérard Ifert", "Fridolin Müller", "Bruno Monguzzi", "Odermatt & Tissi"],
    "plakatstil_deco": ["Hans Rudi Erdt", "Julius Klinger", "Julius Gipkens", "Otto Baumberger", "Emil Cardinaux", "Charles Loupot", "E. McKnight Kauffer", "Edward McKnight Kauffer", "Leo Marfurt", "Austin Cooper", "Tom Purvis", "Roger Broders", "Jean Dupas", "Pierre Fix-Masseau"],
    "japanese": ["Mitsuo Katsui", "Makoto Nakamura", "Eiko Ishioka", "Shin Matsunaga", "Ryuichi Yamashiro", "Katsumi Asaba", "Gan Hosoya", "U. G. Sato", "Tadashi Masuda", "Hiroshi Ohchi", "Kenji Itoh", "Yoshio Hayakawa"],
    "newwave": ["Willi Kunz", "Katherine McCoy", "Jayme Odgers", "Hans-Rudolf Lutz", "Kenneth Hiebert", "Rudi Meyer", "Inge Druckrey"],
    "pushpin": ["Barry Zaid", "John Alcorn", "James McMullan", "Reynold Ruffins", "Edward Sorel", "Isadore Seltzer", "George Stavrinos", "Haruo Miyauchi"],
    "polish": ["Roman Cieslewicz", "Waldemar Swierzy", "Rafal Olbinski", "Józef Mroszczak", "Eryk Lipinski", "Tadeusz Trepkowski", "Maciej Urbaniec", "Andrzej Pagowski", "Jan Sawka", "Wiesław Wałkuski", "Mieczysław Wasilewski", "Leszek Hołdanowicz", "Hubert Hilscher", "Bronislaw Zelek", "Marian Stachurski", "Andrzej Krajewski"],
    "psychedelic": ["Rick Griffin", "Bob Schnepf", "David Singer", "Bob Fried", "Gary Grimshaw", "Mari Tepper", "Greg Irons", "Dennis Nolan", "Alton Kelley", "Jim Blashfield", "Norman Orr", "Carl Lundgren"],
}
PRINT = ("lithograph", "offset", "screenprint", "silkscreen", "letterpress", "serigraph", "photolithograph", "print")


def main():
    used = set()
    for f in ["/home/claude/momadata/groups.json", "/home/claude/momadata/heldout.json"]:
        for v in json.load(open(f)).values():
            for x in v: used |= {a.strip() for a in x["artist"].split(",")}
    usedids = {x["id"] for f in ["/home/claude/momadata/groups.json", "/home/claude/momadata/heldout.json"] for v in json.load(open(f)).values() for x in v}
    rows = list(csv.DictReader(open("/home/claude/momadata/Artworks.csv", encoding="utf-8-sig")))
    rng = np.random.default_rng(20261207); out = {}; avail = {}
    for s, names in CAND.items():
        pool = {}
        for r in rows:
            arts = [a.strip() for a in r["Artist"].split(",")]
            if not any(a in names for a in arts) or any(a in used for a in arts): continue
            if r["ObjectID"] in usedids or not r["ImageURL"]: continue
            if r["Department"] != "Architecture & Design": continue
            if not any(p in r["Medium"].lower() for p in PRINT): continue
            try: h = float(r["Height (cm)"] or 0)
            except ValueError: h = 0
            if h < 40: continue
            pool.setdefault(arts[0], []).append(dict(id=r["ObjectID"], artist=r["Artist"], title=r["Title"][:60], date=r["Date"], img=r["ImageURL"], url=r["URL"]))
        avail[s] = {a: len(v) for a, v in pool.items()}
        pick = []
        for a in sorted(pool):  # max 3 per designer
            v = pool[a]; pick += [v[i] for i in rng.permutation(len(v))[:3]]
        out[s] = [pick[i] for i in rng.permutation(len(pick))[:12]]
    json.dump(out, open("newdesigner_sample.json", "w"), indent=1, ensure_ascii=False)
    json.dump(avail, open("newdesigner_available.json", "w"), indent=1, ensure_ascii=False)
    for s in out: print(s, len(out[s]), avail[s])


if __name__ == "__main__":
    main()
