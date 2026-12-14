"""Graphviz mass-balance flowsheets (kg per tonne of feed) generated from model output."""
from __future__ import annotations
import subprocess, shutil
from pathlib import Path
import pandas as pd
from . import model as m

BLUE, GREEN, GREY, RED, AMBER = "#dbe9f6", "#dff0d8", "#eeeeee", "#f8d7da", "#fff3cd"


def _kg(x, nd=1):
    return f"{x:,.{nd}f}"


def _node(name, label, fill, shape="box"):
    label = label.replace('"', "'").replace("\n", "\\n")
    return f'  {name} [label="{label}", shape={shape}, style="rounded,filled", fillcolor="{fill}"];\n'


def _edge(a, b, label=""):
    lab = f' [label="{label.replace(chr(10), chr(92)+"n")}"]' if label else ""
    return f"  {a} -> {b}{lab};\n"


def _units(chem, route):
    """Qualitative unit operations per route (from the literature cited in the manuscript)."""
    return {
        "Hydro": ["Leaching\n(H2SO4 + reductant)", "Solid-liquid separation\n(graphite residue)",
                  "Impurity removal\n(Fe, Al, Cu)", "Co / Ni / Mn recovery\n(solvent extraction / precipitation)",
                  "Li2CO3 precipitation"],
        "Pyro + refining": ["Smelting\n(~1,400-1,500 C, reductant)", "Alloy (Ni-Co-Cu) +\nslag (Li, Al, Mn)",
                            "Hydrometallurgical alloy refining", "Li recovery from slag / dust\n(optional)"],
        "Direct regeneration": ["Cathode / anode separation\n(delamination, flotation)", "Impurity purge\n(wash, magnetic)",
                                "Relithiation\n(+ Li2CO3 makeup)", "Re-annealing / re-sintering\n-> recycled CAM"],
        "Mechanical / black mass": ["Black mass sold as intermediate\n(payables: Li, Ni, Co; Mn and graphite = 0)"],
        "Lead smelting": ["Battery breaking +\npaste desulfurisation", "Reverberatory / rotary\nfurnace smelting", "Refining / alloying"],
        "NiMH hydro": ["Dismantling + shredding", "Acid leaching", "Ni / Co / REE recovery\n(precipitation, SX)"],
        "Alkaline hydro": ["Shredding + steel removal", "Acid / reductive leaching\nof Zn-Mn paste", "Zn / Mn recovery"],
    }[route]


def dot_for_case(chem: str, route: str, inp: m.Inputs, res: dict) -> str:
    mb = res["mass_balance"].loc[(chem, route)]
    eco = res["economics"].loc[(chem, route)]
    f, r = inp.feed.loc[chem], inp.routes.loc[route]
    lib = chem in m.LIB
    comp = {"Cathode": f.cathode, "Graphite": f.graphite, "Cu": f.cu, "Al": f.al, "Steel": f.steel,
            "Pb": f.pb, "Zn": f.zn, "Plastic": f.plastic}
    comp = {k: v * 1000 for k, v in comp.items() if v > 0}
    other = 1000 - sum(comp.values())
    g = ['digraph G {\n  rankdir=TB; fontname="Helvetica"; nodesep=0.3; ranksep=0.45;\n'
         '  node [fontname="Helvetica", fontsize=10]; edge [fontname="Helvetica", fontsize=9];\n'
         f'  labelloc=t; label="Mass-balance flowsheet - {chem} via {route}  (basis: 1,000 kg feed)"; fontsize=14;\n']
    g.append(_node("feed", f"Spent {chem}\n1,000 kg\n(feed cost {eco.feed:+,.0f} USD/t;\n{eco.throughput_tpy:,.0f} t/y)", AMBER))
    g.append(_node("pre", f"Pre-treatment\ndischarge, dismantle, shred, sort\n(pretreat cost {r.pretreat:,.0f} USD/t)", BLUE))
    g.append(_edge("feed", "pre"))
    comp_txt = "\\n".join(f"{k} {_kg(v,0)}" for k, v in comp.items()) + f"\\nElectrolyte/binder/other {_kg(max(other,0),0)}"
    g.append(_node("comp", "Feed composition (kg/t, workbook)\n" + comp_txt.replace("\\n", "\n"), GREY, "note"))
    g.append("  feed -> comp [style=dotted, arrowhead=none];\n")
    # pretreatment outputs (metal fractions, yields of the route)
    pre_prod = []
    for key, lab in [("Cu", "Cu foil/wire"), ("Al", "Al"), ("Steel", "Steel casing"), ("Plastic", "Plastic")]:
        v = mb[key]
        if v > 0:
            pre_prod.append((key, lab, v))
    for i, (key, lab, v) in enumerate(pre_prod):
        g.append(_node(f"p_{key}", f"{lab}\n{_kg(v)} kg", GREEN))
        g.append(_edge("pre", f"p_{key}"))
    # core process chain
    units = _units(chem, route)
    prev = "pre"
    if route == "Mechanical / black mass":
        bm = mb["Black mass"]
        g.append(_node("bm", f"Black mass (cathode + graphite)\n{_kg(bm)} kg\n(payables applied in revenue)", GREEN))
        g.append(_edge("pre", "bm", "cathode x Li yield\n+ graphite x yield"))
        g.append(_node("note", units[0], GREY, "note"))
        g.append("  bm -> note [style=dotted, arrowhead=none];\n")
        endnode = "bm"
    else:
        for i, u in enumerate(units):
            n = f"u{i}"
            cost = ""
            if i == 0:
                cost = f"\n[reagents {eco.reagents:,.0f}, energy {eco.energy:,.0f}\nwaste {eco.waste:,.0f}, labour {eco.labor:,.0f} USD/t]"
            g.append(_node(n, u + cost, BLUE))
            if i == 0 and lib:
                bmk = 1000 * (f.cathode + f.graphite)
                g.append(_node("bm0", f"Black mass (model-implied)\ncathode + graphite\n{_kg(bmk)} kg before yields", GREEN))
                g.append(_edge("pre", "bm0"))
                g.append(_edge("bm0", n))
            else:
                g.append(_edge(prev, n))
            prev = n
        endnode = prev
        prods = [("Li2CO3", "Li2CO3"), ("Ni", "Ni"), ("Co", "Co"), ("Mn", "Mn"), ("FePO4", "FePO4"),
                 ("CAM", "Recycled CAM"), ("Graphite", "Graphite"), ("Pb", "Pb"), ("Zn", "Zn"), ("REE", "REE")]
        for key, lab in prods:
            v = mb[key]
            if v > 0:
                g.append(_node(f"o_{key}", f"{lab}\n{_kg(v)} kg", GREEN))
                g.append(_edge(endnode, f"o_{key}"))
    # losses / unrecovered
    g.append(_node("loss", f"Unrecovered / losses / wastes\n{_kg(mb['Unrecovered'])} kg\n(waste cost {eco.waste:,.0f} USD/t)", RED))
    g.append(_edge("pre", "loss", "rejects"))
    if route != "Mechanical / black mass":
        g.append(_edge(endnode, "loss", "slag, residue,\nwastewater"))
    g.append(_node("econ", f"Revenue {eco.revenue:,.0f} USD/t\nTotal cost {eco.total_cost:,.0f} USD/t\nMargin {eco.margin:+,.0f} USD/t",
                   AMBER, "box"))
    g.append("  { rank=sink; econ; }\n")
    g.append(_edge("loss", "econ", "") if False else "")
    g.append("}\n")
    return "".join(g)


def render(dot: str, path_noext: Path, fmt="png", dpi=170):
    path_noext.parent.mkdir(parents=True, exist_ok=True)
    src = path_noext.with_suffix(".dot")
    src.write_text(dot)
    if shutil.which("dot"):
        subprocess.run(["dot", f"-T{fmt}", f"-Gdpi={dpi}", str(src), "-o", str(path_noext.with_suffix("." + fmt))], check=True)


def methodology_dot() -> str:
    def b(n, t, fill=BLUE):
        return _node(n, t, fill)
    s = ['digraph M {\n  rankdir=TB; fontname="Helvetica"; nodesep=0.35; ranksep=0.45;\n'
         '  node [fontname="Helvetica", fontsize=10]; edge [fontname="Helvetica", fontsize=9];\n'
         '  labelloc=t; label="Methodology: sequential flowsheet of the screening model"; fontsize=14;\n']
    s += [b("in", "1. Inputs (data/*.csv)\nfeedstock composition, accessible supply, distance, feed price\nroute yields + cost coefficients\nbenchmark prices x realisation\ncontrols (capacity, utilisation, discount rate...)", AMBER)]
    s += [b("st", "2. Feedstock stoichiometry\ncathode formula unit + molar masses ->\ncontained Li, Ni, Co, Mn, FePO4 (kg/t)\nLi2CO3 equivalent = Li x 5.3235")]
    s += [b("mb", "3. Mass balance per chemistry-route case (31)\nkg/t = contained x yield; black mass route sells\n1000(cathode x Li yield + graphite x yield)\nrecovered, unrecovered, stream count")]
    s += [b("rv", "4. Revenue\nquantity x benchmark x realisation;\nblack mass = payables x benchmark (Li 35%, Ni 70%, Co 70%)")]
    s += [b("ec", "5. Economics (USD per tonne feed)\nvariable = feed + freight + packaging + outbound + pretreat\n+ reagents + energy + waste + labour\nfixed OPEX and CAPEX annuity scaled (cap/ref)^0.65 / throughput\nmargin = revenue - total cost; break-even feed, km")]
    s += [b("dc", "6. Multi-criteria decision score (0-100)\nsix min-max factors, weights 0.20/0.20/0.20/0.15/0.10/0.15")]
    s += [b("sn", "7. Stress tests\nten scenarios, scale (2-50 kt/y), break-even Li2CO3", GREEN)]
    s += [b("au", "8. Audit extensions (this work)\nequal-supply case, USGS Co price, free-feed break-even,\nLi x Co price grid, mass-closure consistency", GREEN)]
    s += [b("vf", "9. Verification\nPython port vs workbook cached values (0 mismatches)\nreference and price check against sources", RED)]
    s += [b("out", "10. Outputs\ntables (results/*.csv), figures, flowsheets", AMBER)]
    s += ["  in -> st -> mb -> rv -> ec -> dc -> sn -> au -> out;\n  ec -> vf; mb -> vf; vf -> out [style=dashed];\n}\n"]
    return "".join(s)
