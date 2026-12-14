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
                                "Relithiation\n(+ Li2CO3 makeup)", "Re-annealing / re-sintering\nto recycled CAM"],
        "Mechanical / black mass": ["Black mass sold as intermediate\n(payables: Li, Ni, Co; Mn and graphite = 0)"],
        "Lead smelting": ["Battery breaking +\npaste desulfurisation", "Reverberatory / rotary\nfurnace smelting", "Refining / alloying"],
        "NiMH hydro": ["Dismantling + shredding", "Acid leaching", "Ni / Co / REE recovery\n(precipitation, SX)"],
        "Alkaline hydro": ["Shredding + steel removal", "Acid / reductive leaching\nof Zn-Mn paste", "Zn / Mn recovery"],
    }[route]


def dot_for_case(chem: str, route: str, inp: m.Inputs, res: dict) -> str:
    """Process-flow-diagram style: sharp unit boxes with IDs, numbered streams, stream table."""
    mb = res["mass_balance"].loc[(chem, route)]
    eco = res["economics"].loc[(chem, route)]
    f, r = inp.feed.loc[chem], inp.routes.loc[route]
    lib = chem in m.LIB
    streams = []          # (no, description, kg/t or text)

    def S(desc, val):
        streams.append((len(streams) + 1, desc, val))
        return len(streams)

    g = ['digraph PFD {\n  rankdir=TB; splines=ortho; nodesep=0.5; ranksep=0.45; newrank=true;\n'
         '  node [fontname="Helvetica", fontsize=10]; edge [fontname="Helvetica", fontsize=9, arrowsize=0.7];\n'
         f'  labelloc=t; fontsize=13; label="Process flow diagram and mass balance: {chem} / {route}   (basis 1,000 kg feed)";\n']
    unit = lambda n, ttl, body="": g.append(
        f'  {n} [shape=box, style=filled, fillcolor="white", penwidth=1.6, label=<<B>{n.replace("U","U-")}</B><BR/>{ttl}{("<BR/><FONT POINT-SIZE=\'8\'>" + body + "</FONT>") if body else ""}>];\n')

    def stream(a_, b_, desc, val, style=""):
        k = S(desc, val)
        sid = f"s{k}"
        g.append(f'  {sid} [shape=circle, width=0.28, fixedsize=true, fontsize=9, label="{k}", style=filled, fillcolor="#f2f2f2"];\n')
        g.append(f'  {a_} -> {sid} [arrowhead=none{style}];\n  {sid} -> {b_} [{style.lstrip(",")}];\n')
        return k

    def terminal(n, text, shape="plaintext"):
        g.append(f'  {n} [shape={shape}, label="{text}", fontname="Helvetica-Bold"];\n')

    terminal("IN", "Spent\\n" + chem)
    unit("U101", "Discharge &amp; dismantling")
    unit("U102", "Shredding, screening,<BR/>magnetic / eddy separation",
         f"pretreatment {r.pretreat:,.0f} USD/t")
    stream("IN", "U101", f"Spent {chem} received", 1000.0)
    stream("U101", "U102", "Discharged / dismantled cells", 1000.0)
    # pretreatment products
    for key, lab in [("Cu", "Copper"), ("Al", "Aluminium"), ("Steel", "Steel"), ("Plastic", "Plastics")]:
        v = mb[key]
        if v > 0:
            terminal(f"P_{key}", lab, "box")
            stream("U102", f"P_{key}", f"{lab} fraction", v)
    last = "U102"
    if route == "Mechanical / black mass":
        bm = mb["Black mass"]
        terminal("P_BM", "Black mass\\n(sold, payables)", "box")
        stream("U102", "P_BM", "Black mass (cathode + graphite, after yields)", bm)
    else:
        if lib:
            bmk = 1000 * (f.cathode + f.graphite)
            first = None
        units = _units(chem, route)
        ids = []
        for i, u in enumerate(units):
            n = f"U2{i+1:02d}"
            body = (f"reagents {eco.reagents:,.0f}, energy {eco.energy:,.0f}, labour {eco.labor:,.0f} USD/t" if i == 0 else "")
            unit(n, u.replace("\n", "<BR/>"), body)
            ids.append(n)
        if lib:
            stream("U102", ids[0], "Black mass feed (cathode + graphite, before yields)", bmk)
        else:
            stream("U102", ids[0], "Pretreated material to main process", max(1000 - sum(mb[k] for k in ["Cu","Al","Steel","Plastic"]), 0))
        g.append(f'  R_in [shape=plaintext, label="Reagents / energy"];\n')
        stream("R_in", ids[0], "Process chemicals and energy (cost only, not modelled in kg)", f"{eco.reagents+eco.energy:,.0f} USD/t")
        for a_, b_ in zip(ids, ids[1:]):
            stream(a_, b_, "Intermediate (internal stream, not separately modelled)", "n/m")
        last = ids[-1]
        for key, lab in [("Li2CO3", "Li2CO3"), ("Ni", "Nickel product"), ("Co", "Cobalt product"), ("Mn", "Manganese product"),
                         ("FePO4", "FePO4"), ("CAM", "Recycled cathode (CAM)"), ("Graphite", "Graphite"),
                         ("Pb", "Lead"), ("Zn", "Zinc"), ("REE", "Rare earths")]:
            v = mb[key]
            if v > 0:
                terminal(f"P_{key}", lab, "box")
                stream(last, f"P_{key}", lab, v)
    terminal("W", "Wastes / losses", "box")
    stream("U102", "W", "Rejects (separation losses, electrolyte, binder)", "-", ",style=dashed")
    if route != "Mechanical / black mass":
        stream(last, "W", "Residue, slag, effluent", "-", ",style=dashed")
    # stream table
    rows = "".join(f'<TR><TD>{k}</TD><TD ALIGN="LEFT">{d}</TD><TD ALIGN="RIGHT">{(f"{v:,.1f}" if isinstance(v,(int,float)) else v)}</TD></TR>'
                   for k, d, v in streams)
    rows += f'<TR><TD></TD><TD ALIGN="LEFT"><B>Total unrecovered / losses (model)</B></TD><TD ALIGN="RIGHT"><B>{mb["Unrecovered"]:,.1f}</B></TD></TR>'
    rows += f'<TR><TD></TD><TD ALIGN="LEFT"><B>Revenue / total cost / margin, USD/t</B></TD><TD ALIGN="RIGHT"><B>{eco.revenue:,.0f} / {eco.total_cost:,.0f} / {eco.margin:+,.0f}</B></TD></TR>'
    g.append('  TBL [shape=plaintext, label=<<TABLE BORDER="1" CELLBORDER="1" CELLSPACING="0" CELLPADDING="3">'
             '<TR><TD BGCOLOR="#e8e8e8"><B>No.</B></TD><TD BGCOLOR="#e8e8e8"><B>Stream</B></TD><TD BGCOLOR="#e8e8e8"><B>kg / t feed</B></TD></TR>'
             + rows + '</TABLE>>];\n  { rank=same; TBL; U101; }\n')
    g.append("}\n")
    return "".join(g)


def render(dot: str, path_noext: Path, fmt="png", dpi=170):
    path_noext.parent.mkdir(parents=True, exist_ok=True)
    src = path_noext.with_suffix(".dot")
    src.write_text(dot)
    if shutil.which("dot"):
        out = str(path_noext.with_suffix("." + fmt))
        cmd = ["dot", f"-T{fmt}", f"-Gdpi={dpi}", str(src), "-o", out]
        try:
            subprocess.run(cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError:   # ortho router can fail on some graphs
            src.write_text(dot.replace("splines=ortho", "splines=polyline"))
            subprocess.run(cmd, check=True)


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
    return "".join(s).replace('style="rounded,filled"', 'style="filled", penwidth=1.4').replace("nodesep=0.35; ranksep=0.45;", "nodesep=0.35; ranksep=0.45; splines=ortho;")
