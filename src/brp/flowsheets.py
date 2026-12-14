"""Colour-coded process flow diagrams (matplotlib).

Colour convention follows the stage colouring used in recycling-route reviews
(pre-treatment = grey, direct physical = green, pyrometallurgy = orange,
hydrometallurgy = blue); arrow width is proportional to stream mass.
"""
from __future__ import annotations
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
from . import model as m

C = dict(feed="#f3d9a4", pre="#cfd4da", phys="#bfe3c0", pyro="#f6c28b", hydro="#a9cdee",
         prod="#fff2a8", waste="#f1a7a7", band_pre="#f2f4f6", band_met="#fbf6ee", band_prod="#fffdf0", text="#1b2733")
ROUTE_COLOR = {"Hydro": "hydro", "Pyro + refining": "pyro", "Direct regeneration": "phys",
               "Mechanical / black mass": "phys", "Lead smelting": "pyro", "NiMH hydro": "hydro",
               "Alkaline hydro": "hydro"}
UNITS = {
    "Hydro": ["Leaching\n(H2SO4 + reductant)", "Solid-liquid\nseparation", "Impurity removal\n(Fe, Al, Cu)",
              "Co / Ni / Mn recovery\n(SX / precipitation)", "Li2CO3\nprecipitation"],
    "Pyro + refining": ["Smelting\n(1,400-1,500 C)", "Alloy / slag\nseparation", "Hydrometallurgical\nalloy refining", "Li recovery\nfrom slag / dust"],
    "Direct regeneration": ["Cathode / anode\nseparation", "Impurity purge\n(wash, magnetic)", "Relithiation\n(+ Li2CO3 makeup)", "Re-annealing"],
    "Mechanical / black mass": [],
    "Lead smelting": ["Battery breaking,\npaste desulfurisation", "Furnace smelting", "Refining / alloying"],
    "NiMH hydro": ["Acid leaching", "Impurity removal", "Ni / Co / REE recovery"],
    "Alkaline hydro": ["Steel removal", "Acid / reductive\nleaching (Zn-Mn)", "Zn / Mn recovery"],
}
PRODUCTS = [("Li2CO3", "Li2CO3"), ("Ni", "Nickel"), ("Co", "Cobalt"), ("Mn", "Manganese"), ("FePO4", "FePO4"),
            ("CAM", "Recycled cathode"), ("Graphite", "Graphite"), ("Pb", "Lead"), ("Zn", "Zinc"), ("REE", "Rare earths")]
COPRODUCTS = [("Cu", "Copper"), ("Al", "Aluminium"), ("Steel", "Steel"), ("Plastic", "Plastics")]


def _box(ax, x, y, w, h, text, color, bold=None, fs=8.5, ec="#44505c", lw=1.2):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc=C[color] if color in C else color, ec=ec, lw=lw, zorder=3))
    if bold:
        ax.text(x, y + h * 0.22, bold, ha="center", va="center", fontsize=fs, fontweight="bold", color=C["text"], zorder=4)
        ax.text(x, y - h * 0.12, text, ha="center", va="center", fontsize=fs - 1, color=C["text"], zorder=4, linespacing=1.1)
    else:
        ax.text(x, y, text, ha="center", va="center", fontsize=fs, color=C["text"], zorder=4, linespacing=1.1)


def _arrow(ax, p0, p1, kg=None, label=None, color="#3b4a59", dashed=False, rad=0.0, lab_off=(0, 0.18), lw=None):
    lw = lw if lw is not None else (1.0 + 7.0 * np.sqrt(max(kg or 0, 0) / 1000.0))
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle="-|>", mutation_scale=8 + lw * 1.2, lw=lw, color=color,
                                 alpha=0.85, linestyle="--" if dashed else "-", zorder=2,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))
    if label:
        mx, my = (p0[0] + p1[0]) / 2 + lab_off[0], (p0[1] + p1[1]) / 2 + lab_off[1]
        ax.text(mx, my, label, ha="center", va="center", fontsize=7.5, color=C["text"], zorder=5,
                bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.8))


def draw_case(chem: str, route: str, inp: m.Inputs, res: dict, out_png: Path, dpi=220):
    mb = res["mass_balance"].loc[(chem, route)]
    eco = res["economics"].loc[(chem, route)]
    f, r = inp.feed.loc[chem], inp.routes.loc[route]
    lib = chem in m.LIB
    col = ROUTE_COLOR[route]
    units = UNITS[route]
    n = len(units)
    xs_u = [9.2 + 2.95 * i for i in range(n)]
    x_prod = (xs_u[-1] + 3.8) if n else 9.2
    prods = [(lab, mb[k]) for k, lab in PRODUCTS if mb[k] > 0]
    if route == "Mechanical / black mass":
        prods = [("Black mass\n(sold on payables)", mb["Black mass"])]
    co = [(lab, mb[k]) for k, lab in COPRODUCTS if mb[k] > 0]
    ymax = max(len(prods), 3) * 0.55 + 1.2
    W = x_prod + 2.2
    fig, ax = plt.subplots(figsize=(W * 0.62, 7.0))
    ax.set_xlim(-0.2, W); ax.set_ylim(-4.2, 4.2); ax.axis("off")
    for xs_ in (2.2, 7.9, x_prod - 1.5):
        ax.plot([xs_, xs_], [-3.9, 3.5], color="#c9ced4", lw=0.9, ls=":", zorder=0)
    for xc, t in [(1.0, "FEED"), (5.1, "PRE-TREATMENT"), ((7.9 + x_prod - 1.5) / 2, {"Hydro": "HYDROMETALLURGY", "Pyro + refining": "PYROMETALLURGY + REFINING",
                  "Direct regeneration": "DIRECT REGENERATION", "Mechanical / black mass": "", "Lead smelting": "PYROMETALLURGY (SMELTING)",
                  "NiMH hydro": "HYDROMETALLURGY", "Alkaline hydro": "HYDROMETALLURGY"}[route]),
                  (x_prod + 0.3, "PRODUCTS")]:
        ax.text(xc, 3.75, t, ha="center", va="center", fontsize=9, fontweight="bold", color="#5b6773")
    ax.set_title(f"{chem} via {route}: mass-balance flowsheet (basis 1,000 kg feed; arrow width ~ mass)\n"
                 f"revenue {eco.revenue:,.0f} | total cost {eco.total_cost:,.0f} | margin {eco.margin:+,.0f} USD/t",
                 fontsize=10, loc="left")
    # feed + pretreatment
    _box(ax, 1.0, 0, 1.7, 1.3, f"1,000 kg\nfeed cost {eco.feed:+,.0f} USD/t", "feed", bold=f"Spent {chem}")
    _box(ax, 3.2, 0, 1.8, 1.0, "", "pre", bold="Discharge &\ndismantling", fs=8)
    _box(ax, 5.6, 0, 2.2, 1.35, f"pretreatment\n{r.pretreat:,.0f} USD/t", "pre", bold="Shred, screen,\nmagnetic separation", fs=8)
    _arrow(ax, (1.85, 0), (2.3, 0), 1000); _arrow(ax, (4.1, 0), (4.5, 0), 1000)
    # co-products above
    for i, (lab, kg) in enumerate(co):
        cx = 5.6 + (i - (len(co) - 1) / 2) * 1.35
        _box(ax, cx, 2.35, 1.2, 0.8, f"{kg:,.0f} kg", "prod", bold=lab, fs=8)
        _arrow(ax, (5.6 + (cx - 5.6) * 0.35, 0.68), (cx, 1.95), kg, None)
    # main process
    last_x = 6.7
    if route == "Mechanical / black mass":
        _box(ax, x_prod, 0, 2.3, 1.1, f"{mb['Black mass']:,.0f} kg", "prod", bold="Black mass\n(sold on payables)", fs=8)
        _arrow(ax, (6.75, 0), (x_prod - 1.15, 0), mb["Black mass"], f"{mb['Black mass']:,.0f} kg")
        last_x = 6.75
    else:
        bm = 1000 * (f.cathode + f.graphite) if lib else max(1000 - sum(mb[k] for k, _ in COPRODUCTS), 0)
        lab0 = f"black mass\n{bm:,.0f} kg" if lib else f"pretreated feed\n{bm:,.0f} kg"
        _arrow(ax, (6.7, 0), (xs_u[0] - 1.2, 0), bm, lab0, lab_off=(0, 0.6))
        for i, (x, u) in enumerate(zip(xs_u, units)):
            _box(ax, x, 0, 1.95, 1.15, "", col, bold=u, fs=8) if False else _box(ax, x, 0, 2.4, 1.15, u, col, fs=8)
            if i:
                _arrow(ax, (xs_u[i - 1] + 1.2, 0), (x - 1.2, 0), None, None, lw=2.0)
        # reagent input
        rx = xs_u[0]
        _arrow(ax, (rx, -1.7), (rx, -0.6), None, None, lw=2.0, color="#7a5c2e")
        ax.text(rx + 0.2, -1.3, f"reagents {eco.reagents:,.0f}, energy {eco.energy:,.0f} USD/t", ha="left", va="center", fontsize=7.5, color="#7a5c2e")
        last_x = xs_u[-1] + 1.2
        yy = np.linspace(-(len(prods) - 1) * 0.5, (len(prods) - 1) * 0.5, len(prods)) * 0.95
        for (lab, kg), y in zip(prods, yy):
            _box(ax, x_prod, y, 2.0, 0.72, f"{kg:,.1f} kg", "prod", bold=lab, fs=8)
            _arrow(ax, (last_x, 0.0), (x_prod - 1.0, y), kg, None, rad=0.0)
    # wastes
    wx = (5.6 + max(last_x, 6.7)) / 2 + (0 if route != "Mechanical / black mass" else 1.0)
    _box(ax, wx, -3.1, 5.2, 0.95, f"{mb['Unrecovered']:,.0f} kg unrecovered mass (electrolyte, binder, slag,\nresidue, effluent); waste handling {eco.waste:,.0f} USD/t", "waste", bold="Wastes and losses", fs=8)
    _arrow(ax, (5.6, -0.7), (wx - 1.4, -2.65), None, None, dashed=True, color="#a33", lw=1.6)
    if route != "Mechanical / black mass":
        _arrow(ax, (xs_u[-1], -0.6), (wx + 1.4, -2.65), None, None, dashed=True, color="#a33", lw=1.6)
    fig.savefig(out_png, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_methodology(out_png: Path, dpi=220):
    fig, ax = plt.subplots(figsize=(12.5, 5.2))
    ax.set_xlim(0, 14); ax.set_ylim(0, 5.6); ax.axis("off")
    ax.add_patch(Rectangle((0.05, 3.0), 13.9, 2.4, fc="#eef4fb", ec="none"))
    ax.add_patch(Rectangle((0.05, 0.2), 13.9, 2.6, fc="#eef7ee", ec="none"))
    ax.text(0.2, 5.2, "MODEL CHAIN", fontsize=9, fontweight="bold", color="#5b6773")
    ax.text(0.2, 2.6, "ANALYSIS, CHECKS AND OUTPUT (read right to left)", fontsize=9, fontweight="bold", color="#5b6773")
    X = [1.6, 4.4, 7.2, 10.0, 12.6]
    top = [("Inputs (data/*.csv)\nfeed composition, supply,\ndistance, feed price;\nroute yields and costs;\nprices; plant controls", "feed"),
           ("1. Stoichiometry\ncathode formula and\nmolar masses: contained\nLi, Ni, Co, Mn, FePO4", "hydro"),
           ("2. Mass balance\nkg/t = contained x yield\n31 chemistry-route\ncases", "hydro"),
           ("3. Revenue\nquantity x price x\nrealisation; black-mass\npayables", "hydro"),
           ("4. Economics (USD/t)\nvariable + fixed OPEX\n+ CAPEX annuity;\nmargin, break-even", "hydro")]
    bot = [("5. Weighted score\nsix criteria, min-max,\n0-100", "hydro"),
           ("6. Scenarios\n10 scenarios, scale\n2-50 kt/y, break-even\nLi2CO3 price", "phys"),
           ("7. Audit extensions\nequal supply, USGS Co\nprice, free feed,\nLi x Co grid", "phys"),
           ("8. Verification\nPython vs workbook:\n0 mismatching cells", "waste"),
           ("9. Outputs\ntables, figures,\nflowsheets,\nmanuscript", "feed")]
    for x, (t, c) in zip(X, top):
        _box(ax, x, 4.05, 2.35, 1.6, t, c, fs=8.5)
    for x, (t, c) in zip(X[::-1], bot):
        _box(ax, x, 1.5, 2.35, 1.6, t, c, fs=8.5)
    for a, b in zip(X, X[1:]):
        _arrow(ax, (a + 1.2, 4.05), (b - 1.2, 4.05), None, None, lw=2.0)
    _arrow(ax, (12.6, 3.2), (12.6, 2.35), None, None, lw=2.0)
    xb = X[::-1]
    for a, b in zip(xb, xb[1:]):
        _arrow(ax, (a - 1.2, 1.5), (b + 1.2, 1.5), None, None, lw=2.0)
    fig.savefig(out_png, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------
# Sankey mass-balance diagrams
# ----------------------------------------------------------------------------
from matplotlib.path import Path as MPath
from matplotlib.patches import PathPatch

MAT_COL = {"Copper": "#d98c5f", "Aluminium": "#9fb4c7", "Steel": "#7f8c99", "Plastics": "#c3a6d6",
           "Black mass": "#4a5560", "Pre-treatment rejects": "#e07a7a", "Process losses": "#e07a7a",
           "Li2CO3": "#7bc6d9", "Nickel": "#5fae6e", "Cobalt": "#3f6fb5", "Manganese": "#b07acb",
           "FePO4": "#d9a05b", "Recycled cathode": "#2f9e8f", "Graphite": "#6b6b6b", "Lead": "#555f8a",
           "Zinc": "#8fa9b8", "Rare earths": "#c9b037", "Pretreated feed": "#4a5560"}


def _ribbon(ax, x0, y0a, y0b, x1, y1a, y1b, color, alpha=0.5):
    xm = (x0 + x1) / 2
    verts = [(x0, y0a), (xm, y0a), (xm, y1a), (x1, y1a), (x1, y1b), (xm, y1b), (xm, y0b), (x0, y0b), (x0, y0a)]
    codes = [MPath.MOVETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4, MPath.LINETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4, MPath.CLOSEPOLY]
    ax.add_patch(PathPatch(MPath(verts, codes), fc=color, ec="none", alpha=alpha, zorder=1))


def sankey_case(chem, route, inp, res, out_png, dpi=220):
    mb = res["mass_balance"].loc[(chem, route)]
    eco = res["economics"].loc[(chem, route)]
    f = inp.feed.loc[chem]
    lib = chem in m.LIB
    L = m.c(inp, "li2co3")
    co = [(lab, mb[k]) for k, lab in COPRODUCTS if mb[k] > 0]
    co_sum = sum(v for _, v in co)
    mech = route == "Mechanical / black mass"
    if mech:
        bm = mb["Black mass"]; proc_in = bm; prods = []
    else:
        bm = 1000 * (f.cathode + f.graphite) if lib else max(1000 - co_sum, 0)
        proc_in = bm
        prods = []
        for k, lab in PRODUCTS:
            v = mb[k]
            if v > 0:
                prods.append((lab, v / L if k == "Li2CO3" else v, v))   # width (Li-equivalent for Li2CO3), label mass
    pre_loss = max(1000 - co_sum - bm, 0)
    prod_sum = sum(w for _, w, _ in prods)
    proc_loss = max(proc_in - prod_sum, 0) if not mech else 0
    # columns: 0 feed | 1 pretreatment | 2 pretreatment outputs | 3 process | 4 final
    H, gap = 6.0, 0.22
    sc = H / 1000.0
    xcol = [0.0, 2.6, 5.4, 8.4, 11.2]
    fig, ax = plt.subplots(figsize=(13, 6.4)); ax.axis("off")
    bw = 0.22
    col2 = co + [("Pretreated feed" if not lib else "Black mass", bm)] + ([("Pre-treatment rejects", pre_loss)] if pre_loss > 0.5 else [])
    col4 = [] if mech else [(lab, w) for lab, w, _ in prods] + ([("Process losses", proc_loss)] if proc_loss > 0.5 else [])
    labmass = {lab: v for lab, _, v in prods}

    def stack(items, total_h=None):
        n = len(items); tot = sum(v for _, v in items) * sc + gap * (n - 1)
        y = (H - tot) / 2 + tot  # top
        out = {}
        for name, v in items:
            h = max(v * sc, 0.02)
            out[name] = (y - h, y); y -= h + gap
        return out

    n0 = {"Feed": (0, 1000 * sc)}
    n1 = {"Pre-treatment": (0, 1000 * sc)}
    n2 = stack(col2)
    n3 = {"Process": (0, proc_in * sc)} if not mech else {}
    n3 = {k: ((H - proc_in * sc) / 2, (H - proc_in * sc) / 2 + proc_in * sc) for k in n3}
    n4 = stack(col4) if col4 else {}
    def box(x, y0, y1, color):
        ax.add_patch(Rectangle((x - bw / 2, y0), bw, y1 - y0, fc=color, ec="#333", lw=0.8, zorder=3))
    # shift feed and pretreat vertical centre
    def centre(n, tot):
        y0 = (H - tot * sc) / 2
        return {k: (y0, y0 + tot * sc) for k in n}
    n0 = centre(n0, 1000); n1 = centre(n1, 1000)
    pcol = {"hydro": "#7fb2e0", "pyro": "#f0a65e", "phys": "#8fd19b"}[ROUTE_COLOR[route]]
    box(xcol[0], *n0["Feed"], "#e9c882"); box(xcol[1], *n1["Pre-treatment"], "#aab2bb")
    for k, (a, b) in n2.items():
        box(xcol[2], a, b, MAT_COL.get(k, "#999"))
    for k, (a, b) in n3.items():
        box(xcol[3], a, b, pcol)
    for k, (a, b) in n4.items():
        box(xcol[4], a, b, MAT_COL.get(k, "#999"))
    # ribbons
    _ribbon(ax, xcol[0] + bw / 2, n0["Feed"][0], n0["Feed"][1], xcol[1] - bw / 2, n1["Pre-treatment"][0], n1["Pre-treatment"][1], "#e9c882", 0.6)
    cur = n1["Pre-treatment"][1]
    for k, v in col2:
        a, b = n2[k]; h = max(v * sc, 0.02)
        _ribbon(ax, xcol[1] + bw / 2, cur - h, cur, xcol[2] - bw / 2, a, b, MAT_COL.get(k, "#999"), 0.55); cur -= h
    bmname = "Black mass" if lib else "Pretreated feed"
    if n3:
        a, b = n2[bmname]; (c0, c1) = n3["Process"]
        _ribbon(ax, xcol[2] + bw / 2, a, b, xcol[3] - bw / 2, c0, c1, MAT_COL["Black mass"], 0.55)
        cur = c1
        for k, w in col4:
            a, b = n4[k]; h = max(w * sc, 0.02)
            _ribbon(ax, xcol[3] + bw / 2, cur - h, cur, xcol[4] - bw / 2, a, b, MAT_COL.get(k, "#999"), 0.6); cur -= h
    # labels
    ax.text(xcol[0], n0["Feed"][1] + 0.12, f"Spent {chem}\n1,000 kg", ha="center", va="bottom", fontsize=8.5)
    ax.text(xcol[1], n1["Pre-treatment"][1] + 0.12, f"Pre-treatment\n{eco.pretreat:,.0f} USD/t", ha="center", va="bottom", fontsize=8.5)
    for k, v in col2:
        a, b = n2[k]
        ax.text(xcol[2] + bw / 2 + 0.1, (a + b) / 2, f"{k}  {v:,.0f} kg", va="center", fontsize=8.2)
    if n3:
        a, b = n3["Process"]
        ax.text(xcol[3], b + 0.12, f"{route}\n(reagents {eco.reagents:,.0f}, energy {eco.energy:,.0f} USD/t)", ha="center", va="bottom", fontsize=8.5)
        ax.text(xcol[3], -0.05, "Unit operations:\n" + "\n".join(f"{i+1}. " + u.replace("\n", " ") for i, u in enumerate(UNITS[route])),
                ha="center", va="top", fontsize=7.3, color="#555", linespacing=1.3)
    for k, w in col4:
        a, b = n4[k]
        if k == "Process losses":
            t = f"{k}  {w:,.0f} kg"
        elif k == "Li2CO3":
            t = f"Li2CO3  {labmass[k]:,.1f} kg (Li contained {w:,.1f})"
        else:
            t = f"{k}  {labmass[k]:,.1f} kg"
        ax.text(xcol[4] + bw / 2 + 0.1, (a + b) / 2, t, va="center", fontsize=8.2)
    if mech:
        ax.text(xcol[3], H / 2, "Black mass is sold as an intermediate:\nno further processing in this route", ha="center", fontsize=8.5, color="#555")
    ax.set_xlim(-1.0, 14.8); ax.set_ylim(-1.9, H + 1.1)
    ax.set_title(f"{chem} via {route}: Sankey mass balance (kg per tonne of feed)    "
                 f"revenue {eco.revenue:,.0f} | cost {eco.total_cost:,.0f} | margin {eco.margin:+,.0f} USD/t", fontsize=10, loc="left")
    fig.savefig(out_png, dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)
