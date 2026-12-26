"""Charts from results/*.json. Usage: python3 figures.py"""
import json, os
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from kgt import MUTANTS
H = os.path.dirname(os.path.abspath(__file__)); L = lambda n: json.load(open(f"{H}/results/{n}.json"))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8.5, "text.color": "black", "axes.labelcolor": "black",
    "xtick.color": "black", "ytick.color": "black", "axes.spines.top": False, "axes.spines.right": False, "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.titlelocation": "left"})
B, O, G, V, Y, S = "#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9"
os.makedirs(f"{H}/figures", exist_ok=True)
def out(f, n): f.savefig(f"{H}/figures/fig_{n}.png", dpi=300); f.savefig(f"{H}/figures/fig_{n}.pdf"); plt.close(f)

def eda(R):
    f, a = plt.subplots(2, 2, figsize=(7.27, 6.3), layout="constrained")
    ax = a[0, 0]; ys = range(2010, 2027)
    for c, col, n, d in (("ID", B, "Indonesia", -.2), ("MY", O, "Malaysia", .2)): ax.bar([y + d for y in ys], [R["years"][c].get(str(y), 0) for y in ys], .4, color=col, label=n)
    ax.set(title="(a) Orchid records per year", ylabel="Records", xticks=range(2010, 2027, 4)); ax.legend(frameon=False)
    ax = a[0, 1]; g = {}
    for c in ("ID", "MY"):
        for k, v in R["genera"][c].items(): g.setdefault(k, {})[c] = v
    top = sorted(g, key=lambda k: -sum(g[k].values()))[:8][::-1]; y = np.arange(len(top)); i = [g[k].get("ID", 0) for k in top]
    ax.barh(y, i, color=B); ax.barh(y, [g[k].get("MY", 0) for k in top], left=i, color=O); ax.set_yticks(y, top, style="italic"); ax.set(title="(b) Most recorded genera", xlabel="Records (colors as in (a))")
    ax = a[1, 0]; E = R["exposure"]; names = ["Orchids,\nIndonesia", "Orchids,\nMalaysia", "Butterfly pea,\nIndonesia", "Butterfly pea,\nMalaysia"]; ks = ["orchid_ID", "orchid_MY", "butterfly_pea_ID", "butterfly_pea_MY"]
    b = np.zeros(4)
    for lab, col, fn in (("Obscured", G, lambda e: e["obscured"]), ("Open, up to 1 km", O, lambda e: e["precise_1km"]), ("Open, over 1 km", S, lambda e: e["coarse"]), ("Open, not stated", "#BBBBBB", lambda e: e["no_uncertainty"])):
        v = np.array([100 * fn(E[k]) / E[k]["records"] for k in ks]); ax.barh(range(4), v, left=b, color=col, label=lab)
        for j, x in enumerate(v):
            if x > 7: ax.text(b[j] + x / 2, j, f"{x:.0f}", ha="center", va="center", color="black", fontsize=8.5)
        b += v
    ax.set_yticks(range(4), names); ax.invert_yaxis(); ax.set(title="(c) Location detail in open data", xlabel="Share of records (%)", xlim=(0, 100)); ax.legend(frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(.4, -.2), columnspacing=1)
    ax = a[1, 1]; I = R["iucn"]; gr = [("Threatened\n(CR, EN, VU)", ("CR", "EN", "VU")), ("NT, LC,\nand DD", ("NT", "LC", "DD")), ("Not\nevaluated", ("NE",))]
    n = [sum(I[k]["n"] for k in s) for _, s in gr]; ob = [100 * sum(I[k]["obscured"] for k in s) / m for (_, s), m in zip(gr, n)]; pr = [100 * sum(I[k]["precise_1km"] for k in s) / m for (_, s), m in zip(gr, n)]
    x = np.arange(3); b1 = ax.bar(x - .2, ob, .38, color=G, label="Obscured"); b2 = ax.bar(x + .2, pr, .38, color=O, label="Open, up to 1 km")
    for bb in (b1, b2): ax.bar_label(bb, fmt="%.0f", fontsize=8.5, color="black", padding=1)
    ax.set_xticks(x, [f"{t}\nn = {m:,}" for (t, _), m in zip(gr, n)]); ax.set(title="(d) Protection by Red List status", ylabel="Share of orchid records (%)", ylim=(0, 100)); ax.legend(frameon=False)
    out(f, "eda")

def mutation(R):
    r = R["result"]["orchid"]; M = list(MUTANTS); su = list(r["none"]["suites"]); Z = np.array([[100 * r[m]["suites"][s] for s in su] for m in M])
    f, a = plt.subplots(figsize=(7.27, 6.4), layout="constrained"); cm = LinearSegmentedColormap.from_list("c", ["#F6D5C3", "#F7F0DC", "#8CC9B5"]); a.pcolormesh(Z, cmap=cm, vmin=0, vmax=100, edgecolors="white", linewidth=1.2); a.invert_yaxis()
    for i in range(len(M)):
        for j in range(4): a.text(j + .5, i + .5, f"{Z[i, j]:.0f}", ha="center", va="center", fontsize=8.5, color="black")
    a.set_yticks(np.arange(len(M)) + .5, [f"{MUTANTS[m][1]}  {m}" for m in M]); a.set_xticks(np.arange(4) + .5, ["Feature\nlist", "Feature list +\nprivacy clause", "KGT\nregister", "KGT register,\nrevised"]); a.xaxis.tick_top(); a.tick_params(length=0); [s.set_visible(False) for s in a.spines.values()]
    g = [MUTANTS[m][0] for m in M]; st = 0
    for i in range(1, len(g) + 1):
        if i == len(g) or g[i] != g[st]:
            if i < len(g): a.axhline(i, color="black", lw=.8)
            a.text(4.08, (st + i) / 2, g[st], va="center", fontsize=9, fontweight="bold"); st = i
    a.set_xlim(0, 4.95); out(f, "mutation")

def gates(R):
    f, a = plt.subplots(1, 2, figsize=(7.27, 3.7)); f.subplots_adjust(left=.07, right=.99, top=.92, bottom=.3, wspace=.2); rows = R["rows"]
    for ax, k, t in ((a[0], "over", "(a) Released too widely"), (a[1], "under", "(b) Released too narrowly")):
        for rule, q, col, ls, mk, lab in (("holder", 0, "#777777", "-", "s", "Holder consent only"), ("holder_council", 0, S, "-", "^", "Holder and council"), ("kgt", 0, G, "-", "o", "KGT, council judges"), ("kgt", .5, Y, "--", "D", "KGT, council copies half"), ("kgt", 1, O, ":", "v", "KGT, council copies all")):
            z = [r for r in rows if r["rule"] == rule and r["q"] == q]; ax.errorbar([100 * r["e"] for r in z], [100 * r[k] for r in z], yerr=[196 * r[k + "_sd"] / R["seeds"] ** .5 for r in z], color=col, ls=ls, marker=mk, ms=4.5, lw=1.6, label=lab)
        ax.set(title=t, xlabel="Error rate at each gate (%)", ylabel="Share of records (%)", ylim=(0, 32))
    f.legend(*a[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False); out(f, "gates")

def location(R):
    f, a = plt.subplots(1, 2, figsize=(7.27, 3.3), layout="constrained"); g = R["grid"]; x = [r["deg"] for r in g]
    ax = a[0]
    for k, c, m in ((100, G, "o"), (50, B, "^"), (25, O, "s")): ax.plot(x, [100 * r[f"same_{k}"] for r in g], color=c, marker=m, ms=5, lw=1.6, label=f"{k} km cells")
    ax.axvline(.1, color="black", lw=.8, ls=":"); ax.set_xscale("log"); ax.set_xticks(x, [str(v).rstrip("0").rstrip(".") for v in x]); ax.minorticks_off(); ax.set(title="(a) Usefulness for mapping", xlabel="Grid size (degrees)", ylabel="Records kept in the same cell (%)", ylim=(0, 104)); ax.legend(frameon=False, loc="lower left")
    ax = a[1]; A = R["averaging"]; ax.plot([r["n"] for r in A], [r["median_km"] for r in A], color=O, marker="o", ms=5, lw=1.6, label="Random shift, averaged"); ax.axhline(g[2]["median_km"], color=G, lw=1.8, label="Fixed 0.1° grid")
    ax.set_xscale("log"); ax.set_xticks([1, 10, 100], ["1", "10", "100"]); ax.set(title="(b) Repeated requests", xlabel="Number of requests", ylabel="Median distance to true point (km)", ylim=(0, 5.2)); ax.legend(frameon=False, loc="upper right", bbox_to_anchor=(1, .84)); out(f, "location")

eda(L("e3_location")); mutation(L("e1_mutation")); gates(L("e2_gates")); location(L("e3_location"))
