"""Run: python3 test_kgt.py (or pytest)"""
import itertools, random
from kgt import Platform, Record, load_policy, grid
from suites import KGT2, World
POL = load_policy("orchid")
def rec(**k): return Record("R1", k.pop("cat", "O1"), "h", decision="GD-1", lat=-6.264553, lon=106.060461, **k)

def test_release_never_exceeds_any_party():
    for h, c, cat, sc, cu, w, d in itertools.product((None, 0, 1, 2, 3), (None, 0, 1, 2, 3), POL["categories"], (0, 1), (0, 1), (0, 1), (0, 1)):
        lv = Platform(POL).level(rec(cat=cat, holder_level=h, council_level=c, science_ok=sc, culture_ok=cu, withdrawn=w, disputed=d))
        assert lv <= min(h or 0, c or 0, POL["categories"][cat]["ceiling"])
        if w or d or not (sc and cu): assert lv == 0
def test_council_cannot_widen_and_holder_can_narrow():
    for h, c in itertools.product(range(4), range(4)):
        a = Platform(POL).level(rec(holder_level=h, council_level=c)); assert a <= h
        for h2 in range(h + 1): assert Platform(POL).level(rec(holder_level=h2, council_level=c)) <= a
def test_correct_platform_passes_both_plants():
    for plant in ("orchid", "butterfly_pea"):
        p = load_policy(plant)
        for k in range(20):
            for name, fn in KGT2.items(): r = random.Random(k); assert fn(World(lambda: Platform(p, (), r), r, p)), name
def test_grid_is_stable_and_bounded():
    for x in (-6.264553, 0.0, 0.05, 106.060461): assert abs(grid(x, .1) - x) <= .05 + 1e-9 and grid(grid(x, .1), .1) == grid(x, .1)

if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("passed", n)
