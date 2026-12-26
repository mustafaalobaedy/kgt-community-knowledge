"""Usage: python3 experiments.py e1 | e2 | e3 | all   (writes results/*.json, seed 2027)"""
import json, os, random, sys
import numpy as np
from kgt import Platform, MUTANTS, load_policy, grid, Record, PUBLIC
from suites import SUITES, CLAUSES, World
HERE = os.path.dirname(os.path.abspath(__file__)); SEED = 2027
def save(n, d): json.dump(d, open(f"{HERE}/results/{n}.json", "w"), indent=1); print(n, "saved")

def _one(job):
    """One fault on one plant: share of runs in which each test and each suite fails."""
    plant, m, runs = job; pol = load_policy(plant); f = () if m == "none" else (m,)
    tests = {t: fn for s in SUITES.values() for t, fn in s.items()}; hit = {t: 0 for t in tests}; det = {s: 0 for s in SUITES}
    for k in range(runs):
        fail = set()
        for t, fn in tests.items():
            rng = random.Random(f"{SEED}-{m}-{k}-{t}")
            if not fn(World(lambda: Platform(pol, f, rng), rng, pol)): fail.add(t); hit[t] += 1
        for s, ts in SUITES.items(): det[s] += bool(fail & set(ts))
    return plant, m, {"tests": {t: v / runs for t, v in hit.items() if v}, "suites": {s: v / runs for s, v in det.items()}}

def e1(runs=100):
    """Mutation testing of the reference platform against the acceptance suites."""
    from multiprocessing import Pool
    out = {"orchid": {}, "butterfly_pea": {}}
    with Pool(max(1, (os.cpu_count() or 2) // 2)) as p:
        for plant, m, r in p.map(_one, [(p_, m, runs) for p_ in out for m in ["none", *MUTANTS]], chunksize=2): out[plant][m] = r
    save("e1_mutation", {"runs": runs, "result": out})

def e2(n=20000, seeds=20):
    """Human error at the gates. True limit T = min(H, C, S). Each actor records a wrong level with probability e.
    With probability q the council copies the holder's recorded level instead of judging."""
    cats = load_policy("orchid")["categories"].values(); dflt = np.array([c["default"] for c in cats]); ceil = np.array([c["ceiling"] for c in cats])
    def draw(rng, base):
        x = base + rng.choice([0, -1, 1], size=base.shape, p=[.7, .15, .15]); return np.clip(x, 0, 3)
    def err(rng, x, e): return np.where(rng.random(x.shape) < e, (x + rng.integers(1, 4, x.shape)) % 4, x)
    E = [0, .02, .05, .1, .15, .2, .3]; Q = [0, .5, 1]; rows = []
    for e in E:
        for q in Q:
            acc = {k: [] for k in ("holder", "holder_council", "kgt")}
            for s in range(seeds):
                rng = np.random.default_rng([SEED, s]); k = rng.integers(0, len(dflt), n)
                H, C, S = draw(rng, dflt[k]), draw(rng, dflt[k]), draw(rng, np.maximum(dflt[k], ceil[k])); T = np.minimum(np.minimum(H, C), S)
                h, c, sc = err(rng, H, e), err(rng, C, e), err(rng, S, e); c = np.where(rng.random(n) < q, h, c)
                for name, lv in (("holder", h), ("holder_council", np.minimum(h, c)), ("kgt", np.minimum(np.minimum(h, c), sc))):
                    acc[name].append([np.mean(lv > T), np.mean(lv < T)])
            for name, a in acc.items():
                a = np.array(a); rows.append({"e": e, "q": q, "rule": name, "over": a[:, 0].mean(), "over_sd": a[:, 0].std(ddof=1), "under": a[:, 1].mean(), "under_sd": a[:, 1].std(ddof=1)})
    save("e2_gates", {"n": n, "seeds": seeds, "rows": rows})

def e3():
    """Exposure of orchid records in open data, and the effect of coordinate generalization."""
    import pandas as pd
    from scipy.stats import spearmanr
    d = pd.read_csv(f"{HERE}/data/raw/occurrences.csv"); d["obscured"] = d.withheld.notna(); d["iucn"] = d.iucn.fillna("NE")
    d["threatened"] = d.iucn.isin(["CR", "EN", "VU"]); R = {"exposure": {}, "years": {}}
    d["precise"] = ~d.obscured & (d.uncertainty_m <= 1000)
    for (g, c), x in d.groupby(["group", "country"]):
        R["exposure"][f"{g}_{c}"] = {"records": len(x), "species": int(x.species.nunique()), "genera": int(x.genus.nunique()), "obscured": int(x.obscured.sum()),
            "auto_threatened": int(x.withheld.fillna("").str.contains("threatened").sum()), "observer": int(x.withheld.fillna("").str.contains("observer").sum()),
            "precise_1km": int(x.precise.sum()), "precise_100m": int((~x.obscured & (x.uncertainty_m <= 100)).sum()), "no_uncertainty": int((~x.obscured & x.uncertainty_m.isna()).sum()),
            "coarse": int((~x.obscured & (x.uncertainty_m > 1000)).sum()), "threatened": int(x.threatened.sum()), "threatened_obscured": int((x.threatened & x.obscured).sum()), "not_evaluated": int((x.iucn == "NE").sum()),
            "ne_precise": int(((x.iucn == "NE") & x.precise).sum()), "ne_obscured": int(((x.iucn == "NE") & x.obscured).sum())}
    o = d[d.group == "orchid"]; R["iucn"] = {k: {"n": len(x), "obscured": int(x.obscured.sum()), "precise_1km": int(x.precise.sum()), "precise_100m": int((~x.obscured & (x.uncertainty_m <= 100)).sum())} for k, x in o.groupby("iucn")}
    R["years"] = {c: x.groupby("year").size().astype(int).rename(index=lambda i: str(int(i))).to_dict() for c, x in o.groupby("country")}
    R["genera"] = {c: x.genus.value_counts().astype(int).to_dict() for c, x in o.groupby("country")}
    # generalization on precise records
    p = o[o.precise]; la, lo = p.lat.values, p.lon.values; KM = 111.32
    dist = lambda a, b: np.hypot((a - la) * KM, (b - lo) * KM * np.cos(np.radians(la)))
    cell = lambda a, b, k: list(zip(np.floor(np.sin(np.radians(a)) * 6371 / k), np.floor(np.radians(b) * 6371 / k)))
    def rich(cs): s = pd.DataFrame({"c": cs, "s": p.species.values}).dropna(); return s.groupby("c").s.nunique()
    G = []
    for g in (.001, .01, .1, .5, 1.0):
        a, b = (np.floor(la / g) + .5) * g, (np.floor(lo / g) + .5) * g; q = dist(a, b); row = {"deg": g, "median_km": float(np.median(q)), "p95_km": float(np.quantile(q, .95)), "area_km2": float(np.median((g * KM) ** 2 * np.cos(np.radians(la))))}
        for k in (25, 50, 100):
            c0, c1 = cell(la, lo, k), cell(a, b, k); r0, r1 = rich(c0).align(rich(c1), fill_value=0)
            row[f"same_{k}"] = float(np.mean([x == y for x, y in zip(c0, c1)])); row[f"rho_{k}"] = float(spearmanr(r0, r1)[0])
        G.append(row)
    R["grid"] = G; R["n_precise"] = len(p)
    # averaging attack on a random shift within a 0.1 degree cell, repeated 20 times
    rng = np.random.default_rng(SEED); A = []
    for n in (1, 2, 5, 10, 20, 50, 100, 200):
        e = [np.median(dist(la + rng.uniform(-.05, .05, (n, len(la))).mean(0), lo + rng.uniform(-.05, .05, (n, len(la))).mean(0))) for _ in range(20)]
        A.append({"n": n, "median_km": float(np.mean(e)), "sd": float(np.std(e, ddof=1))})
    R["averaging"] = A
    # all real orchid records through the reference platform: O6 (wild habitat) and O1 (names)
    pol = load_policy("orchid"); P = Platform(pol); leak = {"O6_released": 0, "O1_released": 0, "O1_exact": 0}
    for i, r in enumerate(o.itertuples()):
        for c in ("O6", "O1"):
            x = Record(f"R{2 * i + (c == 'O1')}", c, "h", 3, 3, "GD", lat=r.lat, lon=r.lon); P.submit(x); y = P.page(x.rid)
            if y: leak[c + "_released"] += 1; leak["O1_exact"] += (y["decimalLatitude"], y["decimalLongitude"]) == (r.lat, r.lon)
    R["platform"] = {"records": len(o), **leak}
    save("e3_location", R)

if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "all"
    for f in (e1, e2, e3):
        if a in (f.__name__, "all"): f()
