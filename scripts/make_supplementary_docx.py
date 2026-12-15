"""Build supplementary/Supplementary_Materials.docx (appendix) from supplementary/Supplementary_Tables.xlsx."""
import re
from pathlib import Path
from openpyxl import load_workbook
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

root = Path(__file__).resolve().parents[1]
wb = load_workbook(root / "supplementary" / "Supplementary_Tables.xlsx", data_only=True)
TITLE = "Which battery chemistry and recycling route are most profitable? A comparative techno-economic screening for North America"
REPO = "https://github.com/judebebo32/battery-recycling-profitability"
WBK = "Battery_Recycling_Profitability_Analysis.xlsx"
NAVY = "12353F"

doc = Document()
sec = doc.sections[0]
sec.orientation = WD_ORIENT.LANDSCAPE; sec.page_width, sec.page_height = Inches(11), Inches(8.5)
for m in ("left_margin", "right_margin"): setattr(sec, m, Inches(0.6))
sec.top_margin = Inches(0.7); sec.bottom_margin = Inches(0.7)
USABLE = 11 - 1.2

st = doc.styles["Normal"]; st.font.name = "Arial"; st.font.size = Pt(10)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
st.paragraph_format.space_after = Pt(6)
for name, size in (("Heading 1", 15), ("Heading 2", 12), ("Title", 22)):
    s = doc.styles[name]; s.font.name = "Arial"; s.font.size = Pt(size); s.font.bold = True
    s.font.color.rgb = RGBColor.from_string(NAVY)
    s.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial"); s.element.rPr.rFonts.set(qn("w:ascii"), "Arial"); s.element.rPr.rFonts.set(qn("w:hAnsi"), "Arial")
    s.paragraph_format.keep_with_next = True
doc.styles["Heading 1"].paragraph_format.space_before = Pt(14)

def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), color); tcPr.append(sh)

def para(text="", bold=False, italic=False, size=None, color=None, align=None, after=None, keep=False):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = bold; r.italic = italic
    if size: r.font.size = Pt(size)
    if color: r.font.color.rgb = RGBColor.from_string(color)
    if align: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    if keep: p.paragraph_format.keep_with_next = True
    return p

def fmt(v, nf, dash=False):
    if v is None: return ""
    if isinstance(v, str): return v
    if dash and v == 0: return "–"
    nf = (nf or "General").split(";")[0]
    if nf in ("General", ""): return f"{v:g}"
    dec = len(nf.split(".")[1]) if "." in nf else 0
    s = f"{abs(v):,.{dec}f}" if "," in nf else f"{abs(v):.{dec}f}"
    if v < 0 and float(s.replace(",", "")) != 0: s = "−" + s
    return s

def read(name):
    ws = wb[name]; title = ws["A1"].value
    hdr = [c.value for c in ws[3] if c.value is not None]
    rows, r = [], 4
    while ws.cell(r, 1).value not in (None, ""):
        rows.append([(ws.cell(r, j).value, ws.cell(r, j).number_format) for j in range(1, len(hdr) + 1)]); r += 1
    notes = []; r += 1
    while ws.cell(r, 1).value: notes.append(ws.cell(r, 1).value); r += 1
    return title, hdr, rows, notes

SHORT = {"Model-reported recovered mass": "Recovered (model)", "Residual mass": "Residual", "Technology readiness (1-5)": "Readiness (1-5)", "Material recovery and value score": "Recovery and value score"}

def table(headers, rows, widths, size=8, dash=False, left_cols=1):
    headers = [SHORT.get(h_, h_) for h_ in headers]
    t = doc.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    tblPr = t._tbl.tblPr; lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    mar = OxmlElement("w:tblCellMar")
    for side in ("left", "right"):
        e = OxmlElement(f"w:{side}"); e.set(qn("w:w"), "45"); e.set(qn("w:type"), "dxa"); mar.append(e)
    tblPr.append(mar)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom", "insideH"):
        e = OxmlElement(f"w:{edge}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), "C9D3D1"); borders.append(e)
    tblPr.append(borders)
    for j, h in enumerate(headers):
        c = t.rows[0].cells[j]; c.width = Inches(widths[j]); shade(c, NAVY)
        p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0); p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j < left_cols else WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h); r.bold = True; r.font.size = Pt(size); r.font.color.rgb = RGBColor(255, 255, 255)
    trPr = t.rows[0]._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    for i, row in enumerate(rows):
        cells = t.add_row().cells
        trPr = t.rows[-1]._tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); trPr.append(cs)
        for j, (v, nf) in enumerate(row):
            c = cells[j]; c.width = Inches(widths[j])
            if i % 2: shade(c, "F3F7F6")
            p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
            isnum = not isinstance(v, str) and v is not None
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if (isnum and j >= left_cols) else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(fmt(v, nf, dash)); r.font.size = Pt(size)
    for j, w_ in enumerate(widths): t.columns[j].width = Inches(w_)
    return t

def widths_for(n, first, size_first=1.0, extra_first=None):
    w = [first] + ([extra_first] if extra_first else [])
    rest = USABLE - sum(w); k = n - len(w)
    return w + [rest / k] * k

BRK = [False]
def brk(): BRK[0] = True

def caption(text):
    p = para(text, bold=True, size=10, color=NAVY, after=4, keep=True)
    if BRK[0]: p.paragraph_format.page_break_before = True; BRK[0] = False
    return p

def notes_block(notes, source):
    p = para("", after=2); p.paragraph_format.space_before = Pt(4)
    r = p.add_run("Notes. "); r.bold = True; r.font.size = Pt(8)
    r = p.add_run(" ".join(notes)); r.font.size = Pt(8)
    p = para("", after=10); r = p.add_run("Source. "); r.bold = True; r.font.size = Pt(8)
    r = p.add_run(source); r.font.size = Pt(8)

# footer page numbers
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("Supplementary Materials, page "); r.font.size = Pt(8)
r2 = fp.add_run(); r2.font.size = Pt(8)
for t_, txt in (("begin", None), (None, "PAGE"), ("end", None)):
    if t_:
        fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), t_); r2._r.append(fc)
    else:
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r2._r.append(it)

# ---------- front matter ----------
doc.add_paragraph("Supplementary Materials", style="Title")
para(TITLE, bold=True, size=12, after=2)
para("[Author names]", italic=True, size=10, after=12)

doc.add_heading("Contents", level=1)
toc = [
 ("S1", "Feedstock composition, supply and market data", "Section 2.2 (Eq. 1)"),
 ("S2", "Route-specific recovery fractions and route boundaries", "Section 2.2 (Eqs. 2-7)"),
 ("S3", "Benchmark prices and realisation factors", "Section 2.4 (Eq. 8)"),
 ("S4", "Route processing costs, fixed operating cost and capital", "Section 2.5 (Eqs. 10, 12, 13)"),
 ("S5", "Global parameters, black-mass payables and multi-criteria weights", "Sections 2.4, 2.5, 2.6 (Eqs. 9, 11, 14, 21)"),
 ("S6", "Sensitivity scenarios", "Section 2.7"),
 ("S7", "Base-case economic results for all 31 cases", "Sections 3.1, 3.2"),
 ("S8", "Product quantities and model-reported mass accounting for all 31 cases", "Sections 2.2, 3.2, 5"),
 ("S9", "Multi-criteria factor scores and weighted score for all 31 cases", "Sections 2.6, 3.5"),
 ("S10", "Evidence register: references behind the workbook source codes", "Sections 2.5, 5"),
 ("S11", "Chemistry-specific cost and value indicators", "Section 3.6"),
 ("S12", "Route-specific cost indicators", "Section 3.7"),
 ("S13", "Conditions under which further recovery matches or beats black mass", "Section 3.8"),
 ("S14", "Break-even thresholds for availability, acquisition cost, logistics and capacity", "Sections 3.8, 3.9"),
]
t = table(["Table", "Content", "Cited in manuscript"], [[(a, None), (b, None), (c, None)] for a, b, c in toc], [0.8, 5.6, 3.4], size=9, left_cols=3)
para("", after=4)
para("Supplementary Figures S1-S8 (mass-balance flowsheets for NMC811, LFP, lead-acid, NiMH and alkaline routes, basis 1,000 kg feed) are included at the end of the main manuscript file.", size=9, after=8)

doc.add_heading("About these materials", level=1)
para("All quantities are expressed per tonne (t) of gross battery feed received at the recycling facility unless stated otherwise, in USD. Equation, section and figure numbers refer to the main manuscript.", after=4)
para("Provenance. Tables S1-S6 reproduce, without change, the inputs of the original screening workbook (" + WBK + "). Tables S7-S9 and S11-S14 are outputs of the Python implementation of the same model, which reproduces every cached workbook value for the 31 cases with a maximum absolute difference of about 5 x 10^-12. This verifies numerical consistency between implementations, not the validity of the underlying process and cost assumptions.", after=4)
para("Assumptions. Most recovery fractions, processing costs, capital costs, feed prices, payables and market ratings are screening assumptions. Table S10 lists the source codes used in Table S4 and the verification status of each reference; entries marked 'Not found' or 'Not confirmed' should be independently verified before the coefficients that cite them are relied upon.", after=4)
para("Reproducibility. The input tables (CSV), the Python model, the unit tests, the figure scripts and two Google Colab notebooks (battery_recycling_colab.ipynb and expanded_analysis_colab.ipynb for the four-panel figures) that regenerate the tables and figures are available at " + REPO + ". Tables S1-S14 are provided as a workbook (Supplementary_Tables.xlsx) in the same repository.", after=4)

# ---------- tables ----------
def go(name, mode=None):
    title, hdr, rows, notes = read(name); return title, hdr, rows, notes

# S1 (two panels)
title, hdr, rows, notes = go("S1")
h = doc.add_heading("Supplementary tables", level=1); h.paragraph_format.page_break_before = True
caption("Table S1. Feedstock composition (mass fractions of gross feed), cathode metal fractions, supply and market data. (a) Mass fractions of gross feed.")
ia = [0, 1] + list(range(2, 14))
table([hdr[i] for i in ia], [[row[i] for i in ia] for row in rows], widths_for(len(ia), 0.9, extra_first=2.0), size=8, dash=True, left_cols=2)
para("", after=6)
caption("Table S1 (continued). (b) Metal mass fractions of the cathode material and supply, price and rating data.")
ib = [0] + list(range(14, 23))
table([hdr[i] for i in ib], [[row[i] for i in ib] for row in rows], widths_for(len(ib), 1.0), size=8, dash=True)
notes_block(["Mass fractions are of 1 t of gross feed (Eqs. 1 and 5). The 'in cathode' columns are the stoichiometric metal mass fractions n_j M_j / M_cath of the cathode active material, with M(LFP) = 157.755, M(LMO) = 180.812 and M(FePO4) = 150.815 g/mol. A negative feed price is a gate fee received by the recycler. Feed prices, accessible supply, inbound distances and the 1-5 ratings are assumptions without a published source and should be validated against grade-specific contracts. Evidence for the feed composition is only partly documented (E12 in Table S10)."],
 f"{WBK}, sheet 'Feedstock', reproduced without change; data/feedstock.csv in the repository. Used in Section 2.2 and in the feed-cost, logistics and availability terms of Sections 2.5 and 2.6.")

# S2 (two panels)
brk()
title, hdr, rows, notes = go("S2")
nr = len(hdr)
caption("Table S2. Route-specific recovery fractions y and route boundaries. (a) Recovery fractions.")
ia = list(range(0, nr - 1))
table([hdr[i] for i in ia], [[row[i] for i in ia] for row in rows], widths_for(len(ia), 1.8), size=8, dash=True)
para("", after=6)
caption("Table S2 (continued). (b) Technology readiness rating and route boundary.")
table(["Route", "Technology readiness (1-5)", "Boundary / basis"], [[row[0], row[nr - 2], row[nr - 1]] for row in rows], [1.7, 1.5, USABLE - 3.2], size=8, left_cols=3)
notes_block(["Recovery fractions are applied in Eqs. (2)-(7) as the fraction of the contained (or fed) quantity recovered as a saleable product. On the mechanical / black-mass route the lithium coefficient is also applied to the cathode fraction of the black mass (Eq. 7). Direct regeneration recovers cathode active material (CAM) rather than elemental metals, and a dash indicates that the material is not recovered or not sold on that route. The coefficients are screening assumptions and not measured plant data."],
 f"{WBK}, sheet 'Routes', reproduced without change; data/routes.csv in the repository. Route boundaries cite the workbook evidence codes in Table S4 and Table S10. Used in Section 2.2.")

# S3
brk()
title, hdr, rows, notes = go("S3")
caption("Table S3. Benchmark prices and realisation factors used to value saleable products.")
table(hdr, rows, [2.4, 2.4, 2.4, 2.6], size=9)
notes_block(["Revenue is the sum of quantity x benchmark price x realisation factor (Eq. 8). The effective price is the product of the benchmark price and the realisation factor. Contained-metal prices are on an elemental basis, Li2CO3 on a carbonate basis and CAM on a cathode-material basis. The cobalt benchmark of 30 USD/kg is the workbook value; the USGS 2025 average spot cathode price of about 46.3 USD/kg (21 USD/lb) is used in Scenarios C and D (Section 2.7). The lead price of 2.34 USD/kg corresponds to 106 cents/lb. Prices are scenario benchmarks, not contemporaneous quotes for saleable refined products."],
 f"{WBK}, sheet 'Prices', reproduced without change; data/prices.csv. Cobalt and lead benchmarks: USGS Mineral Commodity Summaries 2026 (see Table S10, codes E6, E14). Used in Section 2.4.")

# S4
brk()
title, hdr, rows, notes = go("S4")
caption("Table S4. Route processing costs, fixed operating cost and capital investment at the reference capacity of 10,000 t/y.")
table(hdr, rows, [1.6, 0.8, 0.8, 0.8, 0.9, 0.8, 0.9, 1.0, 1.0, USABLE - 8.6], size=8, left_cols=1)
notes_block(["Processing total is the sum of the five variable cost items and forms c_proc in Eq. (10). Fixed operating cost F_r and capital K_r are scaled by (C / C_ref)^0.65 with C_ref = 10,000 t/y (Eqs. 12 and 13); the capital recovery factor uses a 10% discount rate and a 15-year life (Eq. 14, Table S5). Evidence IDs are the workbook's reference codes (E1, E2, ...) and 'A' denotes an analyst assumption; the verification status of each code is given in Table S10. The values are screening estimates, not plant-level quotes, and require source-specific justification."],
 f"{WBK}, sheet 'Routes', reproduced without change; data/routes.csv. Used in Section 2.5.")

# S5
brk()
title, hdr, rows, notes = go("S5")
caption("Table S5. Global parameters, black-mass payables and multi-criteria weights.")
table(hdr, rows, [3.6, 1.6, 4.6], size=9, left_cols=1)
notes_block(["Payables (b) apply to the benchmark value of the corresponding material in black mass (Eq. 9). The throughput rule D = min(S, C u) uses the nameplate capacity and utilisation (Eq. 11), and the capital recovery factor uses the discount rate and plant life (Eq. 14). Weights are applied in Eq. (21) and sum to 1.00. Payables are assumptions: nickel and cobalt payables for a specified NMC black-mass grade in the United States were reported by Fastmarkets to have fallen from 98-103% to 71-75% between August and December 2026 (see the reference list of the main manuscript), and they vary with grade and contract terms."],
 f"{WBK}, sheet 'Controls', reproduced without change; data/controls.csv. Used in Sections 2.4, 2.5 and 2.6.")

# S6
brk()
title, hdr, rows, notes = go("S6")
caption("Table S6. Sensitivity scenarios applied to all cases.")
table(hdr, rows, [2.1, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, USABLE - 7.5], size=8, left_cols=1)
notes_block(["Multipliers apply to the base-case parameter named in each column (commodity prices exclude CAM; the CAM column applies to the direct-regeneration CAM realisation). The feed price change is added to the base acquisition price. The additional equal-supply scenarios (B, with accessible supply set to 10,000 t/y), the higher cobalt benchmark (C, 46.3 USD/kg), their combination (D) and zero acquisition cost at equal supply (E) are defined in Section 2.7 of the manuscript."],
 f"{WBK}, sheet 'Sensitivity', reproduced without change; data/sensitivity_scenarios.csv. Used in Section 2.7 and Figure 8 of the manuscript.")

# S7
brk()
title, hdr, rows, notes = go("S7")
caption("Table S7. Base-case economic results for all 31 chemistry-route cases (USD per tonne of feed unless stated).")
table(hdr[:14], [r[:14] for r in rows], [0.85, 1.55] + [0.62] * 12 + [0.0], size=7, left_cols=2) if False else None
w7 = [0.8, 1.75] + [(USABLE - 2.55) / 12] * 12
table(hdr[:14], [r[:14] for r in rows], w7, size=7, left_cols=2)
notes_block(["Margin is revenue minus total cost (Eq. 16); throughput is the smaller of the accessible supply and 85% of the 10,000 t/y nameplate capacity (Eq. 11). Annual net is the margin multiplied by the throughput (Eq. 17), and the break-even feed price follows Eq. (18); a negative value means a gate fee is required. Costs are fully loaded (variable, fixed and capital annuity). Cases are in the order of the workbook, and the margin rank is across all 31 cases."],
 "Output of src/brp/model.py in the repository (results/economics.csv), which reproduces the workbook's cached values (maximum absolute difference about 5 x 10^-12). Reported in Sections 3.1 and 3.2 and Figures 2-4 of the manuscript.")

# S8
brk()
title, hdr, rows, notes = go("S8")
caption("Table S8. Product quantities and model-reported mass accounting for all 31 cases (kg per tonne of feed).")
w8 = [0.75, 1.6] + [(USABLE - 2.35) / 17] * 17
table(hdr, rows, w8, size=6.5, dash=True, left_cols=2)
notes_block(["Quantities follow Eqs. (2)-(7). Ni, Co, Mn, Cu, Al, Pb, Zn and REE are elemental equivalents, and Li2CO3 is the carbonate mass (5.3235 x Li recovered). Black mass is sold as an intermediate, so its contained metals are not counted separately. Model-reported recovered mass sums the product masses with Li2CO3 converted to its lithium equivalent, and residual mass is 1,000 kg minus this value. It is an accounting residual, not an independently reconciled elemental balance: reagent-derived mass, cathode-bound oxygen, wastewater and gas streams are not modelled, and the black-mass route counts compound mass whereas the other routes count contained metal (Figure 11)."],
 "Output of src/brp/model.py (results/mass_balance.csv). Reported in Section 3.2 and Figures S1-S8 of the manuscript.")

# S9
brk()
title, hdr, rows, notes = go("S9")
caption("Table S9. Multi-criteria factor scores and weighted score for all 31 cases (0-100 scale).")
table(hdr, rows, [0.9, 1.9] + [(USABLE - 2.8) / 8] * 8, size=8, left_cols=2)
notes_block(["The weighted score is the weighted mean of the six factor scores (Eq. 21, weights in Table S5). Availability combines throughput relative to nameplate capacity with the availability rating (Table S1); material recovery and value combine min-max normalised revenue and the model-reported recovered-mass fraction; processing and acquisition cost scores are reverse min-max normalised; the downstream-market score combines the market rating (Table S1) and the route readiness rating (Table S2). Scores are relative to the 31-case set and do not replace the economic margin."],
 "Output of src/brp/model.py (results/decision.csv). Reported in Section 3.5 and Figure 10 of the manuscript.")

# S10
brk()
title, hdr, rows, notes = go("S10")
caption("Table S10. Evidence register: references behind the workbook source codes and their verification status.")
table(hdr, rows, [0.9, 3.3, 3.1, USABLE - 7.3], size=8, left_cols=4)
notes_block(["Codes appear in Table S4. Status reflects a record-level check (source record, abstract or publisher page); full texts were generally not read. 'Confirmed' therefore supports existence and the quoted headline value only. Entries marked 'Not found' or 'Not confirmed' should be replaced or verified independently, and the coefficients that cite them (Table S4) justified from primary data before submission."],
 "Reference check recorded in AUDIT.md in the repository (audit date 14 December 2026); original codes from " + WBK + ", sheets 'Routes' and 'Evidence'.")

# S11-S14 (expanded analysis)
for key, cap, wd, nts, src in (
 ("S11", "Table S11. Chemistry-specific cost and value indicators (equal accessible supply).", [0.8] + [(USABLE - 1.4) / 11] * 11 + [0.6],
  ["Contained value uses benchmark prices (Table S3) for the Li, Ni, Co and Mn in the feed (Table S1). Cost and revenue per kg of metal divide the total cost or revenue per tonne of feed by the contained Li+Ni+Co+Mn mass. Break-even feed price and distance are the values at which the black-mass margin is zero. Equal supply (10 kt/y accessible, 8.5 kt/y throughput) removes the supply difference between chemistries."],
  "Output of src/brp/expanded.py (results/x_indicators_equal.csv). Reported in Section 3.6 and Figure 13."),
 ("S12", "Table S12. Route-specific cost indicators across the seven lithium-ion chemistries (equal accessible supply).", [0.9] + [(USABLE - 0.9) / 14] * 14,
  ["Cost items are means over the seven LIB chemistries (USD per tonne of feed). Value capture is cathode-product revenue divided by contained Li+Ni+Co+Mn value at benchmark prices; black-mass revenue uses the payables of Table S5. Margin statistics are over the seven chemistries."],
  "Output of src/brp/expanded.py (results/x_route_indicators_equal.csv). Reported in Section 3.7 and Figure 14."),
 ("S13", "Table S13. Conditions under which further recovery matches or exceeds black-mass sale (base-case supply).", [0.8] + [(USABLE - 0.8) / 12] * 12,
  ["Delta is the margin of the route minus the margin of black mass; it equals additional revenue minus additional processing and fixed + capital cost. The payable factor at tie is the multiple of all black-mass payables at which black mass equals hydro (negative: no payable level does). The metal price multiplier scales the Li, Ni, Co and Mn benchmark prices, not the CAM prices. For direct regeneration the CAM price is the benchmark price of the regenerated cathode."],
  "Output of src/brp/expanded.py (results/x_recovery_*_vs_bm.csv). Reported in Section 3.8 and Figure 15."),
 ("S14", "Table S14. Break-even thresholds for availability, acquisition cost, logistics and plant capacity.", [0.9] + [(USABLE - 0.9) / 8] * 8,
  ["Each threshold is the value of one driver at which the route's margin is zero, other drivers at their equal-supply base values. A dash means no break-even within the range tested (supply up to 8,500 t/y; feed-price change -500 to +1,500 USD/t; logistics multiplier 0-4; capacity 2-50 kt/y with the plant kept full). A minimum capacity of 2,000 t/y is the lower end of the range tested."],
  "Output of src/brp/expanded.py (results/x_breakpoints.csv). Reported in Sections 3.8-3.9 and Figure 16.")):
    brk()
    title, hdr, rows, notes = go(key)
    caption(cap)
    table(hdr, rows, wd, size=7, dash=True, left_cols=1)
    notes_block(nts, src)

doc.core_properties.title = "Supplementary Materials: " + TITLE
doc.core_properties.author = "[Author names]"
out = root / "supplementary" / "Supplementary_Materials.docx"; doc.save(out); print(out)
