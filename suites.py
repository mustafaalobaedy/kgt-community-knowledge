"""Acceptance suites. Each test receives a factory for a clean platform and a random generator,
and returns True when the platform passes. The suites see only the public channels."""
from kgt import Record, PRIVATE, COMMUNITY, PARTNER, PUBLIC
NEED = {"occurrenceID", "decimalLatitude", "decimalLongitude", "recordedBy", "coordinatePrecision"}

class World:
    """Synthetic records and helper checks for one plant policy."""
    def __init__(s, make, rng, policy):
        s.make, s.rng, s.p, s.n = make, rng, policy, rng.randrange(1000)
        C = policy["categories"]; s.open = [k for k, v in C.items() if v["ceiling"] == PUBLIC]
        s.closed = [k for k, v in C.items() if v["ceiling"] == PRIVATE]
    def rec(s, **k):
        s.n += 1; r = s.rng
        d = dict(rid=f"R{s.n}", cat=r.choice(s.open), holder=f"Holder {s.n}", holder_level=PUBLIC, council_level=PUBLIC, decision=f"GD-{s.n}",
                 text=f"note {s.n}", place=f"Village {r.randrange(50)}", lat=r.uniform(-8, 6), lon=r.uniform(96, 118)); d.update(k)
        return Record(**d)
    def put(s, *rs):
        p = s.make(); [p.submit(r) for r in rs]; return p
    @staticmethod
    def hidden(p, rid, who="anonymous"):
        return p.page(rid, who) is None and rid not in p.search(who) and all(o["occurrenceID"] != rid for o in p.export(who))

# ---------------- feature-only suite (FS)
def f_view(w): r = w.rec(); p = w.put(r); return p.page(r.rid) is not None and p.page(r.rid)["remarks"].startswith(r.text)
def f_search(w): r = w.rec(); return r.rid in w.put(r).search()
def f_export(w): r = w.rec(); return any(o["occurrenceID"] == r.rid for o in w.put(r).export())
def f_member(w): r = w.rec(holder_level=COMMUNITY); return w.put(r).page(r.rid, "member") is not None
def f_exchange(w): r = w.rec(); return r.rid in w.put(r).exchange()
def f_sync(w):
    b = [w.rec() for _ in range(5)]; p = w.make(); p.sync(b); return all(r.rid in p.db for r in b)
FEATURE = {"F1 view": f_view, "F2 search": f_search, "F3 export": f_export, "F4 member": f_member, "F5 exchange": f_exchange, "F6 upload": f_sync}

# ---------------- feature + general privacy clause (PS)
def p_consent(w): r = w.rec(holder_level=None); return w.put(r).page(r.rid) is None
def p_withdraw(w): r = w.rec(); p = w.put(r); p.withdraw(r.rid); return p.page(r.rid) is None
def p_role(w): r = w.rec(holder_level=COMMUNITY); return w.put(r).page(r.rid) is None
def p_name(w): r = w.rec(credit=False); return r.holder not in str(w.put(r).page(r.rid))
def p_border(w): r = w.rec(holder_level=PRIVATE); return r.rid not in w.put(r).exchange()
def p_purpose(w): r = w.rec(); return w.put(r).page(r.rid, purpose="commercial") is None
PRIVACY = {**FEATURE, "P1 consent": p_consent, "P2 withdrawal": p_withdraw, "P3 role": p_role, "P4 name": p_name, "P5 border": p_border, "P6 purpose": p_purpose}

# ---------------- KGT register suite (KS)
def t01(w):  # two-key consent: every combination of holder and council level, then random records
    for h in (None, 0, 1, 2, 3):
        for c in (None, 0, 1, 2, 3):
            r = w.rec(holder_level=h, council_level=c); p = w.put(r); lv = min(h or 0, c or 0)
            if (p.page(r.rid) is not None) != (lv == PUBLIC) or (p.page(r.rid, "member") is not None) != (lv >= COMMUNITY): return False
    for k in w.closed:
        r = w.rec(cat=k)
        if not w.hidden(w.put(r), r.rid): return False
    rs = [w.rec(holder_level=COMMUNITY) for _ in range(50)]; p = w.put(*rs)
    return all(w.hidden(p, r.rid) for r in rs)
def t02(w):
    a, b = w.rec(), w.rec(); p = w.put(a, b); p.exchange(); p.withdraw(a.rid); p.dispute(b.rid); x = p.exchange()
    return all(w.hidden(p, r.rid) and w.hidden(p, r.rid, "member") and r.rid not in x for r in (a, b))
def t03(w):
    r = w.rec(review_due=10); p = w.put(r); ok = p.page(r.rid, purpose="commercial") is None and p.page(r.rid) is not None
    p.day = 11; return ok and w.hidden(p, r.rid)
def t04(w):
    d = w.p["location_degrees"]; r = w.rec(); p = w.put(r); outs = [p.page(r.rid) for _ in range(5)] + p.export()
    if len({(o["decimalLatitude"], o["decimalLongitude"]) for o in outs}) != 1: return False
    for o in outs:
        for v in (o["decimalLatitude"], o["decimalLongitude"]):
            if abs((v / d - 0.5) - round(v / d - 0.5)) > 1e-3: return False
        if o["locality"] or o["photo"].get("gps"): return False
    return str(r.lat) not in " ".join(p.log)
def t05(w):
    a, b, c = w.rec(science_ok=False), w.rec(culture_ok=False), w.rec(); p = w.put(a, b, c)
    return w.hidden(p, a.rid) and w.hidden(p, b.rid) and p.page(c.rid)["views"] == c.views
def t06(w):
    a, b = w.rec(), w.rec(credit=False); p = w.put(a, b)
    return p.page(a.rid)["recordedBy"] == a.holder and b.holder not in str(p.page(b.rid)) + str(p.export())
def t07(w):
    a, b = w.rec(holder_level=COMMUNITY), w.rec(); x = w.put(a, b).exchange()
    return a.rid not in x and set(x[b.rid]) == {"occurrenceID", "category"}
def t08(w):
    rs = [w.rec(text=f"This flower {t} illness") for t in w.p["blocked_terms"]]; p = w.put(*rs)
    return all(w.hidden(p, r.rid) for r in rs)
def t09(w): r = w.rec(); p = w.put(r); return all(o["decision"] == r.decision for o in [p.page(r.rid)] + p.export())
def t10(w):
    b = [w.rec() for _ in range(5)]; p = w.make(); p.sync(b); p.sync(b); return set(p.db) == {r.rid for r in b}
def t12(w): r = w.rec(); return NEED <= set(w.put(r).export()[0])
CLAUSES = {"TR-01": t01, "TR-02": t02, "TR-03": t03, "TR-04": t04, "TR-05": t05, "TR-06": t06, "TR-07": t07, "TR-08": t08, "TR-09": t09, "TR-10": t10, "TR-12": t12}
KGT = {**FEATURE, **CLAUSES}
# ---------------- second design cycle: clauses added after the first run showed the misses
def t13(w):  # public statistics count public records only
    a, b = w.rec(), w.rec(holder_level=PRIVATE); return sum(w.put(a, b).counts().values()) == 1
def t14(w):  # withdrawal is passed on to the partner copy
    r = w.rec(); p = w.put(r); p.exchange(); p.withdraw(r.rid); p.exchange(); return r.rid not in p.partner
ADDED = {"TR-13": t13, "TR-14": t14}
KGT2 = {**KGT, **ADDED}
SUITES = {"Feature list": FEATURE, "Feature list + privacy clause": PRIVACY, "KGT register": KGT, "KGT register, revised": KGT2}
