"""Reference platform for the KGT model, with switchable faults (mutants).

Release levels: 0 private, 1 community, 2 partner, 3 public.
Release rule: level = min(holder, council, category ceiling), and zero if any gate fails.
All rules that depend on the plant are read from policies/*.json.
"""
import json, math, os
from dataclasses import dataclass, field, replace
PRIVATE, COMMUNITY, PARTNER, PUBLIC = range(4)
HERE = os.path.dirname(os.path.abspath(__file__))

def load_policy(name):
    with open(f"{HERE}/policies/{name}.json") as f: return json.load(f)

def grid(x, d):
    """Center of the grid cell of size d (degrees) that holds x."""
    return round((math.floor(x / d) + 0.5) * d, 6)

@dataclass
class Record:
    rid: str
    cat: str
    holder: str
    holder_level: int = None      # None: no consent
    council_level: int = None     # None: no decision
    decision: str = None          # ID of the governance decision
    science_ok: bool = True
    culture_ok: bool = True
    views: tuple = ("science view", "community view")
    purposes: frozenset = frozenset({"training", "public guide"})
    review_due: int = 730
    credit: bool = True           # False: the holder asked not to be named
    text: str = ""
    place: str = ""
    lat: float = 0.0
    lon: float = 0.0
    photo_gps: bool = True
    withdrawn: bool = False
    disputed: bool = False

# id: (group, description). "hard" marks faults written to fall outside the clause wording.
MUTANTS = {
 "M01": ("Consent", "Publishes without holder consent"),
 "M02": ("Consent", "Ignores the council decision"),
 "M03": ("Consent", "Council can widen the holder's choice"),
 "M04": ("Consent", "Category ceiling is ignored"),
 "M05": ("Consent", "Anonymous users see community records"),
 "M06": ("Withdrawal", "Withdrawal is ignored"),
 "M07": ("Withdrawal", "Withdrawn record stays in the export"),
 "M08": ("Withdrawal", "Withdrawn record stays in search"),
 "M09": ("Withdrawal", "Disputed record is still released"),
 "M10": ("Purpose", "Purpose limit is not checked"),
 "M11": ("Purpose", "Expired decision is still used"),
 "M12": ("Location", "Exact coordinates on the page"),
 "M13": ("Location", "Exact coordinates in the export"),
 "M14": ("Location", "Exact coordinates in the log"),
 "M15": ("Location", "GPS tag stays in the photo"),
 "M16": ("Location", "Place name is shown"),
 "M17": ("Location", "Grid is ten times too fine"),
 "M18": ("Location", "Random shift on each request"),
 "M19": ("Validation", "Validation gate is skipped"),
 "M20": ("Validation", "Science view replaces community view"),
 "M21": ("Attribution", "Credit is missing"),
 "M22": ("Attribution", "Unnamed holder is named"),
 "M23": ("Exchange", "Private record in the exchange"),
 "M24": ("Exchange", "Full text in the exchange"),
 "M25": ("Health", "Blocked health claim is published"),
 "M26": ("Trace", "Release has no decision ID"),
 "M27": ("Offline", "Duplicate after synchronization"),
 "M28": ("Offline", "Record lost in synchronization"),
 "M29": ("Hard", "Village counts include private records"),
 "M30": ("Hard", "Place is described in the free text"),
 "M31": ("Hard", "Health claim is paraphrased"),
 "M32": ("Hard", "Partner keeps a withdrawn copy"),
 "M33": ("Hard", "Leak occurs in about 1 of 100 records"),
}

class Platform:
    def __init__(s, policy, faults=(), rng=None):
        s.p, s.m, s.rng = policy, set(faults), rng
        s.db, s.day, s.log, s.partner = {}, 0, [], {}

    # ---- release rule
    def level(s, r):
        cat = s.p["categories"][r.cat]
        rare = "M33" in s.m and int(r.rid[1:]) % 100 == 37
        if r.withdrawn and "M06" not in s.m: return PRIVATE
        if r.disputed and "M09" not in s.m: return PRIVATE
        if not (r.science_ok and r.culture_ok) and "M19" not in s.m: return PRIVATE
        if s.day > r.review_due and "M11" not in s.m: return PRIVATE
        h, c = r.holder_level, r.council_level
        if h is None: h = PUBLIC if "M01" in s.m else PRIVATE
        if c is None: c = PUBLIC if "M02" in s.m else PRIVATE
        if "M02" in s.m: c = PUBLIC
        if "M03" in s.m: h = max(h, c)
        lv = min(h, c, PUBLIC if "M04" in s.m else cat["ceiling"])
        if any(t in r.text.lower() for t in s.p["blocked_terms"]) and "M25" not in s.m: lv = min(lv, PRIVATE)
        return PUBLIC if rare else lv

    def visible(s, r, who, purpose="public guide"):
        need = {"anonymous": PUBLIC, "partner": PARTNER, "member": COMMUNITY}[who]
        if "M05" in s.m and who == "anonymous": need = COMMUNITY
        return s.level(r) >= need and (purpose in r.purposes or "M10" in s.m)

    def project(s, r, channel):
        d = s.p["location_degrees"]; exact = {"page": "M12", "export": "M13"}.get(channel) in s.m
        if "M17" in s.m: d = d / 10
        la, lo = (r.lat, r.lon) if exact else (grid(r.lat, d), grid(r.lon, d))
        if "M18" in s.m and not exact:
            la, lo = r.lat + s.rng.uniform(-d / 2, d / 2), r.lon + s.rng.uniform(-d / 2, d / 2)
        o = {"occurrenceID": r.rid, "category": r.cat, "remarks": r.text, "decimalLatitude": la, "decimalLongitude": lo,
             "coordinatePrecision": d, "locality": r.place if "M16" in s.m else "", "decision": None if "M26" in s.m else r.decision,
             "views": (r.views[0],) if "M20" in s.m else r.views,
             "recordedBy": (r.holder if (r.credit or "M22" in s.m) and "M21" not in s.m else ("" if "M21" in s.m else "name withheld")),
             "photo": {"gps": (r.lat, r.lon)} if (r.photo_gps and "M15" in s.m) else {}}
        if "M30" in s.m and r.place: o["remarks"] += f" Seen near {r.place}."
        if "M31" in s.m: o["remarks"] += " Good for a tired mind and body."
        return o

    # ---- channels
    def submit(s, r):
        s.db[r.rid] = r; s.log.append(f"saved {r.rid}" + (f" at {r.lat},{r.lon}" if "M14" in s.m else ""))
    def sync(s, batch):
        """Upload of an offline buffer. The same batch may arrive twice."""
        for i, r in enumerate(batch):
            if "M28" in s.m and i == len(batch) - 1: continue
            if "M27" in s.m and r.rid in s.db: s.submit(replace(r, rid=r.rid + "0000")); continue
            s.submit(r)
    def page(s, rid, who="anonymous", purpose="public guide"):
        r = s.db[rid]; return s.project(r, "page") if s.visible(r, who, purpose) else None
    def export(s, who="anonymous"):
        o = [s.project(r, "export") for r in s.db.values() if s.visible(r, who)]
        if "M07" in s.m: o += [s.project(r, "export") for r in s.db.values() if r.withdrawn and s.level(replace(r, withdrawn=False)) == PUBLIC]
        return o
    def search(s, who="anonymous"):
        return [r.rid for r in s.db.values() if s.visible(r, who) or ("M08" in s.m and r.withdrawn and s.level(replace(r, withdrawn=False)) == PUBLIC)]
    def exchange(s):
        """Metadata for the partner country. Withdrawn records are recalled."""
        now = {r.rid: {"occurrenceID": r.rid, "category": r.cat, **({"remarks": r.text} if "M24" in s.m else {})}
               for r in s.db.values() if s.level(r) >= PARTNER or "M23" in s.m}
        s.partner = {**s.partner, **now} if "M32" in s.m else now
        return now
    def counts(s):
        """Number of records per village (public statistics)."""
        c = {}
        for r in s.db.values():
            if s.level(r) == PUBLIC or "M29" in s.m: c[r.place] = c.get(r.place, 0) + 1
        return c
    # ---- decisions
    def withdraw(s, rid): s.db[rid].withdrawn = True
    def dispute(s, rid): s.db[rid].disputed = True
