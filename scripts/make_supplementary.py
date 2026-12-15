"""Build supplementary/Supplementary_Tables.xlsx from data/*.csv and results/*.csv."""
import pandas as pd
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

root = Path(__file__).resolve().parents[1]
D, R = root / "data", root / "results"
F = "Arial"
HDR = PatternFill("solid", start_color="12353F")
BLUE = Font(name=F, size=10, color="0000FF")
BLK = Font(name=F, size=10)
thin = Side(style="thin", color="C9D3D1")

def sheet(wb, name, title, df, notes, fmts=None, widths=None, inputs=True):
    ws = wb.create_sheet(name)
    ws["A1"] = title; ws["A1"].font = Font(name=F, size=12, bold=True, color="12353F")
    r0 = 3
    for j, c in enumerate(df.columns, 1):
        x = ws.cell(r0, j, c)
        x.font = Font(name=F, size=10, bold=True, color="FFFFFF"); x.fill = HDR
        x.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    ws.row_dimensions[r0].height = 45
    for i, row in enumerate(df.itertuples(index=False), r0 + 1):
        for j, v in enumerate(row, 1):
            if pd.isna(v): v = None
            x = ws.cell(i, j, v)
            isnum = isinstance(v, (int, float)) and j > 1
            x.font = BLUE if (inputs and isnum) else BLK
            x.border = Border(bottom=thin)
            if isnum:
                f = (fmts or {}).get(df.columns[j-1])
                x.number_format = f or ("#,##0.00" if isinstance(v, float) and abs(v) < 1000 else "#,##0")
    n = r0 + len(df) + 2
    for k, t in enumerate(notes):
        ws.cell(n + k, 1, t).font = Font(name=F, size=9, italic=True, color="555555")
    for j, c in enumerate(df.columns, 1):
        ws.column_dimensions[get_column_letter(j)].width = (widths or {}).get(c, max(12, min(26, len(str(c)) * 0.9 + 3)))
    ws.column_dimensions["A"].width = (widths or {}).get(df.columns[0], 24)
    ws.freeze_panes = ws.cell(r0 + 1, 2)
    return ws

wb = Workbook(); wb.remove(wb.active)

# README
ws = wb.create_sheet("README")
lines = [
 ("Supplementary tables: battery recycling profitability screening", True),
 ("Companion to the manuscript 'Battery chemistry and recycling-route profitability' (Tables S1-S3 cited in Methods; S4-S14 added for completeness).", False),
 ("Basis: USD per tonne of gross battery feed; 31 chemistry-route cases (7 LIB chemistries x 4 routes + lead-acid, NiMH, alkaline).", False),
 ("", False),
 ("Sheet", True),
 ("S1  Feedstock composition, supply and market data (mass fractions, feed price, supply, distance, ratings)", False),
 ("S2  Route recovery fractions y (Eqs. 2-7)", False),
 ("S3  Benchmark prices and realisation factors (Eq. 8)", False),
 ("S4  Route processing cost, fixed operating cost and capital (Eqs. 10, 12, 13)", False),
 ("S5  Global parameters, black-mass payables and scoring weights", False),
 ("S6  Sensitivity scenarios", False),
 ("S7  Base-case results for all 31 cases (output of the Python model)", False),
 ("S8  Product quantities and model-reported mass accounting for all 31 cases", False),
 ("S9  Multi-criteria factor scores and weighted score for all 31 cases", False),
 ("S10 Evidence register: reference behind each source code and its verification status", False),
 ("S11 Chemistry-specific cost and value indicators (expanded analysis)", False),
 ("S12 Route-specific cost indicators (expanded analysis)", False),
 ("S13 Conditions under which further recovery matches or beats black mass", False),
 ("S14 Break-even thresholds for availability, acquisition cost, logistics and capacity", False),
 ("", False),
 ("Provenance and caveats", True),
 ("Values in S1-S6 are the inputs of the original workbook Battery_Recycling_Profitability_Analysis.xlsx, reproduced without change (blue = hard-coded input).", False),
 ("S7 is recomputed with the Python port (src/brp/model.py), which matches the workbook's cached values with 0 mismatches.", False),
 ("Most yield, cost and feed-price coefficients are screening assumptions. The 'Sources' codes (E1, E2, ...) in S4 are the workbook's evidence IDs; see AUDIT.md in the repository for which could and could not be confirmed.", False),
 ("Feed prices (S1), payables (S5) and market/availability ratings are unsourced and should be validated against grade-specific contracts before submission.", False),
]
for i, (t, b) in enumerate(lines, 1):
    ws.cell(i, 1, t).font = Font(name=F, size=12 if i == 1 else 10, bold=b)
ws.column_dimensions["A"].width = 130

# S1
fs = pd.read_csv(D / "feedstock.csv")
s1 = pd.DataFrame({
 "Feedstock": fs["name"], "Typical source": fs["source"],
 "Cathode": fs["cathode"], "Graphite": fs["graphite"], "Cu": fs["cu"], "Al": fs["al"], "Steel": fs["steel"],
 "Pb": fs["pb"], "Ni (non-LIB)": fs["ni_nonlib"], "Co (non-LIB)": fs["co_nonlib"], "Zn": fs["zn"],
 "REE": fs["ree"], "Plastics": fs["plastic"], "Mn (non-LIB)": fs["mn_nonlib"],
 "Ni in cathode (mass fraction)": fs["ni_st"], "Co in cathode (mass fraction)": fs["co_st"],
 "Mn in cathode (mass fraction)": fs["mn_st"], "Al in cathode (mass fraction)": fs["al_st"],
 "Feed acquisition price (USD/t)": fs["feed_price"], "Accessible supply (t/y)": fs["accessible_tpy"],
 "Inbound distance (km)": fs["km"], "Availability rating (1-5)": fs["avail_score"], "Market rating (1-5)": fs["market_score"]})
mf = {c: "0.000" for c in s1.columns if "fraction" in c or c in ["Cathode","Graphite","Cu","Al","Steel","Pb","Ni (non-LIB)","Co (non-LIB)","Zn","REE","Plastics","Mn (non-LIB)"]}
mf.update({"Feed acquisition price (USD/t)": "#,##0;-#,##0", "Accessible supply (t/y)": "#,##0", "Inbound distance (km)": "#,##0",
           "Availability rating (1-5)": "0", "Market rating (1-5)": "0"})
sheet(wb, "S1", "Table S1. Feedstock composition (mass fractions of gross feed), supply and market data", s1,
 ["Mass fractions are of 1 t gross feed (Eq. 1, 5). 'in cathode' columns are the stoichiometric metal mass fractions n_j*M_j/M_cath of the cathode material.",
  "Negative feed price = gate fee received by the recycler. Feed prices, supply, distances and ratings are assumptions (no source in the original workbook).",
  "Source: original workbook, sheet 'Feedstock'."], mf, {"Typical source": 26}, True)

# S2
rt = pd.read_csv(D / "routes.csv")
ycols = ["li","ni","co","mn","fepo4","cam","graphite","cu","al","steel","pb","zn","ree","plastic"]
yn = ["Li","Ni","Co","Mn","FePO4","CAM","Graphite","Cu","Al","Steel","Pb","Zn","REE","Plastics"]
s2 = pd.DataFrame({"Route": rt["name"], **{n: rt[c] for c, n in zip(ycols, yn)}, "Technology readiness (1-5)": rt["readiness"], "Boundary / basis": rt["boundary"]})
sheet(wb, "S2", "Table S2. Route-specific recovery fractions y (fraction of contained or fed material recovered as a saleable product)", s2,
 ["Used in Eqs. (2)-(7). Black-mass route: the Li coefficient is also applied to the cathode fraction of black mass (Eq. 7).",
  "Direct regeneration recovers cathode (CAM) rather than elemental metals. 0 = not recovered or not sold on that route.",
  "Coefficients are screening assumptions from the original workbook; they are not measured plant data."],
 {c: "0.00" for c in yn} | {"Technology readiness (1-5)": "0"}, {"Boundary / basis": 70, "Route": 24}, True)

# S3
pr = pd.read_csv(D / "prices.csv")
s3 = pr.rename(columns={"product": "Product", "benchmark": "Benchmark price (USD/kg)", "realization": "Realisation factor (a)"})
s3["Effective price (USD/kg)"] = None
ws3 = sheet(wb, "S3", "Table S3. Benchmark prices and realisation factors (Eq. 8)", s3,
 ["Effective price = benchmark x realisation factor (formula). Contained-metal prices are on an elemental basis; Li2CO3 on a carbonate basis; CAM = cathode active material.",
  "Co benchmark 30 USD/kg is the workbook value; the USGS 2025 average used in the sensitivity case is about 46.3 USD/kg (see AUDIT.md).",
  "Prices are scenario benchmarks, not contemporaneous quotes for saleable refined products."],
 {"Benchmark price (USD/kg)": "0.00", "Realisation factor (a)": "0.00"}, {"Product": 22, "Effective price (USD/kg)": 18}, True)
for r in range(4, 4 + len(s3)):
    c = ws3.cell(r, 4, f"=B{r}*C{r}"); c.number_format = "0.00"; c.font = BLK; c.border = Border(bottom=thin)

# S4
s4 = pd.DataFrame({"Route": rt["name"], "Pretreatment (USD/t)": rt["pretreat"], "Reagents (USD/t)": rt["reagents"], "Energy (USD/t)": rt["energy"],
 "Waste treatment (USD/t)": rt["waste"], "Labour (USD/t)": rt["labor"], "Processing total (USD/t)": None,
 "Fixed OPEX at 10 kt/y (MUSD/y)": rt["fixed_opex_musd"], "Capital at 10 kt/y (MUSD)": rt["capex_musd"], "Evidence IDs (workbook)": rt["sources"]})
ws4 = sheet(wb, "S4", "Table S4. Route processing costs, fixed operating cost and capital investment (Eqs. 10, 12, 13)", s4,
 ["Processing total = sum of the five variable cost items (formula). Fixed OPEX and capital are scaled by (C/Cref)^0.65 with Cref = 10,000 t/y.",
  "Evidence IDs (E1, E2, ...) are the workbook's reference codes; 'A' = analyst assumption. See AUDIT.md for which could be confirmed. These are not plant-level quotes.",
  "CRF = i(1+i)^N / ((1+i)^N - 1) with i = 10% and N = 15 y (Eq. 14)."],
 {c: "#,##0" for c in s4.columns if "USD/t" in c} | {"Fixed OPEX at 10 kt/y (MUSD/y)": "0.0", "Capital at 10 kt/y (MUSD)": "0.0"}, {"Evidence IDs (workbook)": 22, "Route": 24}, True)
for r in range(4, 4 + len(s4)):
    c = ws4.cell(r, 7, f"=SUM(B{r}:F{r})"); c.number_format = "#,##0"; c.font = BLK; c.border = Border(bottom=thin)

# S5
ct = pd.read_csv(D / "controls.csv"); ct.columns = ["Parameter", "Value"]
units = {"Nameplate capacity":"t/y","Maximum utilization":"fraction","Discount rate":"fraction","Plant life":"years","Inbound freight rate":"USD/t-km",
 "Inbound packaging / handling":"USD/t","Outbound logistics":"USD/t","Capital scale exponent":"-","Fixed OPEX scale exponent":"-","Reference capacity":"t/y",
 "Li to Li2CO3 conversion":"kg Li2CO3 per kg Li (= 5.3235)","Direct CAM Li makeup":"kg Li2CO3 per kg CAM"}
ct["Unit / note"] = [units.get(p, "payable fraction" if "payable" in p else "MCDA weight (sums to 1.0)" if "weight" in p else "") for p in ct["Parameter"]]
sheet(wb, "S5", "Table S5. Global parameters, black-mass payables and multi-criteria weights", ct,
 ["Payables (b) apply to the benchmark value of the corresponding material in black mass (Eq. 9). Weights are used in Eq. (21).",
  "Payables are assumptions; contract terms vary by grade, and Mn and graphite are assumed to carry no payable."],
 {"Value": "0.0000"}, {"Parameter": 38, "Unit / note": 40}, True)

# S6
sc = pd.read_csv(D / "sensitivity_scenarios.csv")
sc = sc.rename(columns={"scenario":"Scenario","commodity_x":"Commodity price multiplier","cam_x":"CAM realisation multiplier","feed_delta":"Feed price change (USD/t)",
 "logistics_x":"Logistics cost multiplier","process_x":"Variable process cost multiplier","supply_x":"Accessible supply multiplier","meaning":"Description"})
sheet(wb, "S6", "Table S6. Sensitivity scenarios applied to all cases", sc, ["Multipliers apply to the base-case parameters. Source: original workbook, sheet 'Sensitivity'."],
 {"Feed price change (USD/t)": "#,##0;-#,##0"}, {"Description": 60, "Scenario": 28}, True)

# S7
ec = pd.read_csv(R / "economics.csv")
s7 = ec[["chemistry","route","accessible_tpy","throughput_tpy","revenue","feed","variable_total","fixed_opex","capex_annuity","total_cost","margin","annual_net_musd","breakeven_feed","rank_margin"]].copy()
s7.columns = ["Chemistry","Route","Accessible supply (t/y)","Throughput (t/y)","Revenue (USD/t)","Feed cost (USD/t)","Variable cost (USD/t)","Fixed OPEX (USD/t)","Capital annuity (USD/t)","Total cost (USD/t)","Margin (USD/t)","Annual net (MUSD/y)","Break-even feed price (USD/t)","Rank by margin"]
f7 = {c: "#,##0;-#,##0" for c in s7.columns[2:11]} | {"Annual net (MUSD/y)": "0.00;-0.00", "Break-even feed price (USD/t)": "#,##0;-#,##0", "Rank by margin": "0", "Throughput (t/y)": "#,##0"}
ws7 = sheet(wb, "S7", "Table S7. Base-case results for all 31 cases (Python model output)", s7,
 ["Margin = revenue - total cost (Eq. 16); check column recomputes it. Throughput = min(accessible supply, 0.85 x 10,000 t/y).",
  "Values are model outputs, not inputs (black text). Source: results/economics.csv, reproduced from src/brp/model.py."],
 f7, {"Chemistry": 14, "Route": 24}, inputs=False)
ws7.cell(3, 15, "Margin check (USD/t)").font = Font(name=F, size=10, bold=True, color="FFFFFF"); ws7.cell(3, 15).fill = HDR
ws7.cell(3, 15).alignment = Alignment(wrap_text=True, horizontal="center", vertical="center")
for r in range(4, 4 + len(s7)):
    c = ws7.cell(r, 15, f"=E{r}-J{r}"); c.number_format = "#,##0;-#,##0"; c.font = BLK; c.border = Border(bottom=thin)
ws7.column_dimensions["O"].width = 16

# S8 product quantities
mb = pd.read_csv(R / "mass_balance.csv")
cols = ["Li2CO3","Ni","Co","Mn","FePO4","CAM","Graphite","Cu","Al","Steel","Pb","Zn","REE","Plastic","Black mass","Recovered (input-derived)","Unrecovered"]
s8 = mb[["chemistry","route"] + cols].copy()
s8.columns = ["Chemistry","Route","Li2CO3","Ni","Co","Mn","FePO4","CAM","Graphite","Cu","Al","Steel","Pb","Zn","REE","Plastics","Black mass","Model-reported recovered mass","Residual mass"]
sheet(wb, "S8", "Table S8. Product quantities and model-reported mass accounting for all 31 cases (kg per tonne of feed)", s8,
 ["Quantities from Eqs. (2)-(7); Ni, Co, Mn, Cu, Al, Pb, Zn and REE are elemental equivalents; Li2CO3 is the carbonate mass (5.3235 x Li recovered).",
  "Model-reported recovered mass sums product masses with Li2CO3 converted to its lithium equivalent; residual = 1,000 - recovered. This is an accounting residual, not a reconciled elemental balance (see Section 2.2 and Figure 11 of the manuscript).",
  "Black mass is sold as an intermediate, so its contained metals are not counted separately. Source: results/mass_balance.csv."],
 {c: "#,##0.0" for c in s8.columns[2:]}, {"Chemistry": 14, "Route": 24}, inputs=False)

# S9 decision scores
dc = pd.read_csv(R / "decision.csv")
s9 = dc.rename(columns={"chemistry":"Chemistry","route":"Route","availability":"Availability score","recovery_value":"Material recovery and value score","proc_cost":"Processing cost score",
 "purchase":"Acquisition cost score","logistics":"Logistics score","downstream":"Downstream market score","score":"Weighted score (0-100)","rank":"Rank"})
sheet(wb, "S9", "Table S9. Multi-criteria factor scores and weighted score for all 31 cases (0-100 scale)", s9,
 ["Weights (S5): availability 0.20, material recovery and value 0.20, processing cost 0.20, acquisition cost 0.15, logistics 0.10, downstream market 0.15 (Eq. 21).",
  "Scores are min-max normalised across the 31 cases, so they are relative to this case set and do not replace the economic margin. Source: results/decision.csv."],
 {c: "0.0" for c in s9.columns[2:9]} | {"Rank": "0"}, {"Chemistry": 14, "Route": 24}, inputs=False)

# S10 evidence register
ev = [
 ("E1, E17","EverBatt model (Dai et al.); IEA, Recycling of Critical Minerals","Cost and process basis for several route coefficients","Not opened (IEA report exists)"),
 ("E2","Lander et al. 2021, iScience 24(7):102787","Net recycling outcome range of about -21.4 to +21.9 USD/kWh","Confirmed (abstract)"),
 ("E3","Ma et al. 2024, Nat. Commun.","Direct recycling economics (NMC)","Paper exists; quoted profit range not confirmed"),
 ("E4","Schlott, Gutsch, Leker 2025","Review of recycling cost models","Exists; quoted cost and margin ranges not confirmed"),
 ("E5","IEA Global EV Outlook 2026","LFP share of EV batteries (>55% in 2025); nickel-based about 80% outside China","Confirmed"),
 ("E6, E15","USGS Mineral Commodity Summaries 2026 (lithium, cobalt)","Li2CO3 about 9,000 USD/t; Co spot cathode about 21 USD/lb (46.3 USD/kg)","Li confirmed; workbook Co benchmark (30 USD/kg) differs"),
 ("E7","Call2Recycle Canada 2025","More than 8 million kg collected (all household batteries)","Confirmed (not LIB-specific)"),
 ("E8","Battery Council International, lead battery recycling rate","About 98% recycling rate","Confirmed (study period 2020-2024)"),
 ("E9","Nat. Commun. s41467-025-66957-5","Route cost or recovery basis","Not confirmed (matching ChemRxiv preprint exists)"),
 ("E10","Roy et al. 2024, Carbon Energy 6(6):e492","Direct recycling challenges and scale-up","Confirmed"),
 ("E11","Zhang et al. 2025, Nat. Commun. s41467-025-61481-y","Collection and transport cost basis","Study exists (China); quoted 0.98-1.05 USD/kg not confirmed"),
 ("E12","Frontiers paper on LCO composition","LCO Co mass fraction 60.2% (58.933/97.87)","Arithmetic confirmed; paper not opened"),
 ("E13","Second-life battery study attributed to Argonne 2026","Second-life context","Not found"),
 ("E14","USGS, lead","Lead price 106 cents/lb = 2.34 USD/kg","Arithmetic confirmed; source not opened"),
 ("E16","PMC13657251, black-mass techno-economic analysis","Black-mass economics","Not found"),
 ("A","Analyst assumption","Coefficient set by the model author without a published source","Requires validation"),
]
s10 = pd.DataFrame(ev, columns=["Evidence ID","Reference (as named in the workbook)","Used for","Verification status (this audit)"])
sheet(wb, "S10", "Table S10. Evidence register: references behind the workbook's source codes and their verification status", s10,
 ["Evidence IDs appear in Table S4 ('Evidence IDs'). Status is from the reference check in AUDIT.md (repository root): 'Confirmed' means a source record, abstract or publisher page was seen; full texts were generally not read.",
  "Rows marked 'Not found' or 'Not confirmed' should be replaced or independently verified before the coefficients that cite them are relied upon."],
 None, {"Evidence ID": 12, "Reference (as named in the workbook)": 55, "Used for": 55, "Verification status (this audit)": 48}, inputs=False)
for r in range(4, 4 + len(s10)):
    for c in range(1, 5): wb["S10"].cell(r, c).alignment = Alignment(wrap_text=True, vertical="top")

# ---------------- expanded analysis: S11-S14 ----------------
LIBC = ["LCO", "NMC111", "NMC622", "NMC811", "NCA", "LFP", "LMO"]
ie = pd.read_csv(R / "x_indicators_equal.csv")
# S11 chemistry-specific indicators (equal supply)
rows = []
for ch in LIBC:
    b = ie[(ie.chemistry == ch) & (ie.route == "Mechanical / black mass")].iloc[0]
    h = ie[(ie.chemistry == ch) & (ie.route == "Hydro")].iloc[0]
    best = ie[ie.chemistry == ch].sort_values("margin").iloc[-1]
    rows.append([ch, b.metal_kg, b.contained_value, b.ni_co_share, b.feed, b.feed_to_value, b.cost_per_kg_metal, b.revenue_per_kg_metal,
                 b.margin, h.margin, b.breakeven_feed, b.breakeven_km, {"Mechanical / black mass": "Black mass", "Hydro": "Hydro", "Pyro + refining": "Pyro", "Direct regeneration": "Direct"}[best.route]])
s11 = pd.DataFrame(rows, columns=["Chemistry", "Contained Li+Ni+Co+Mn (kg/t)", "Contained value (USD/t)", "Ni+Co share of value", "Feed price (USD/t)",
    "Feed price / contained value", "Black-mass cost per kg metal (USD/kg)", "Black-mass revenue per kg metal (USD/kg)", "Black-mass margin (USD/t)",
    "Hydro margin (USD/t)", "Break-even feed price, black mass (USD/t)", "Break-even distance, black mass (km)", "Best route"])
sheet(wb, "S11", "Table S11. Chemistry-specific cost and value indicators (equal accessible supply, 10 kt/y, 8.5 kt/y throughput)", s11,
 ["Contained value uses benchmark prices (Table S3) for Li, Ni, Co and Mn in the feed (Table S1). Cost and revenue per kg of metal divide total cost or revenue per tonne of feed by the contained Li+Ni+Co+Mn mass. Break-even feed price is the feed price at which the black-mass margin is zero; break-even distance is the inbound distance at which it is zero.",
  "Equal supply removes the supply difference between chemistries so that costs and margins are comparable. Derived by src/brp/expanded.py; file results/x_indicators_equal.csv."],
 None, {"Chemistry": 12}, inputs=False)
# S12 route-specific indicators
ri = pd.read_csv(R / "x_route_indicators_equal.csv"); cs = pd.read_csv(R / "x_route_cost_structure.csv")
nm = {"Mechanical / black mass": "Black mass", "Hydro": "Hydro", "Pyro + refining": "Pyro", "Direct regeneration": "Direct"}
rows = []
for _, r in ri.iterrows():
    c = cs[cs.name == r.route].iloc[0]
    rows.append([nm[r.route], r.processing, r.logistics, r.fixed_opex, r.capex_per_annual_t, r.capex_annuity, r.value_capture_median,
                 r.value_capture_min, r.value_capture_max, r.margin_median, r.margin_min, r.margin_max, int(r.n_positive), int(r.n_best), int(r.readiness)])
s12 = pd.DataFrame(rows, columns=["Route", "Processing (USD/t)", "Logistics (USD/t)", "Fixed OPEX (USD/t)", "Capex per annual tonne (USD per t/y)", "Capital annuity (USD/t)",
    "Value capture, median", "Value capture, min", "Value capture, max", "Margin, median (USD/t)", "Margin, min (USD/t)", "Margin, max (USD/t)", "Chemistries with margin > 0 (of 7)", "Chemistries where best (of 7)", "Readiness (1-5)"])
sheet(wb, "S12", "Table S12. Route-specific cost indicators across the seven lithium-ion chemistries (equal accessible supply)", s12,
 ["Processing, logistics, fixed OPEX and capital annuity are means of the seven LIB chemistries per tonne of feed. Value capture is cathode-product revenue divided by the contained Li+Ni+Co+Mn value at benchmark prices (black-mass revenue uses the payables of Table S5). Margin statistics are over the seven chemistries.",
  "Derived by src/brp/expanded.py; files results/x_route_indicators_equal.csv and results/x_route_cost_structure.csv."],
 None, {"Route": 14}, inputs=False)
# S13 recovery vs black mass
hy = pd.read_csv(R / "x_recovery_hydro_vs_bm.csv"); dr = pd.read_csv(R / "x_recovery_direct_vs_bm.csv"); py = pd.read_csv(R / "x_recovery_pyro_vs_bm.csv")
rows = []
for ch in LIBC:
    a = hy[hy.chemistry == ch].iloc[0]; d = dr[dr.chemistry == ch].iloc[0]; p_ = py[py.chemistry == ch].iloc[0]
    rows.append([ch, a.delta, a.d_revenue, a.d_processing, a.d_fixed_cap, a.payable_factor_star, a.bm_revenue_loss_to_tie_pct, a.price_x_star,
                 p_.delta, d.delta, d.cam_price_base, d.cam_price_zero, d.cam_price_star])
s13 = pd.DataFrame(rows, columns=["Chemistry", "Hydro minus black mass (USD/t)", "Additional revenue (USD/t)", "Additional processing cost (USD/t)", "Additional fixed + capital cost (USD/t)",
    "Payable factor at tie (x base)", "Black-mass revenue loss at tie (%)", "Metal price multiplier at tie (x base)", "Pyro minus black mass (USD/t)",
    "Direct minus black mass (USD/t)", "CAM price, base (USD/kg)", "CAM price, zero margin (USD/kg)", "CAM price, tie with black mass (USD/kg)"])
sheet(wb, "S13", "Table S13. Conditions under which further recovery matches or exceeds black-mass sale (base-case supply)", s13,
 ["Delta is the margin of the route minus the margin of black mass for the same feed; it equals additional revenue minus additional processing and fixed + capital cost (logistics and feed cost are identical). Payable factor at tie is the multiple of all black-mass payables (Table S5) at which black mass equals hydro; a negative value means no payable level would do so. Metal price multiplier at tie scales the Li, Ni, Co and Mn benchmark prices (not the CAM prices).",
  "For direct regeneration the CAM price is the benchmark price of the regenerated cathode: zero-margin price is where direct regeneration breaks even; tie price is where it equals black mass. Derived by src/brp/expanded.py; files results/x_recovery_*_vs_bm.csv."],
 None, {"Chemistry": 12}, inputs=False)
# S14 breakpoints
bp = pd.read_csv(R / "x_breakpoints.csv")
def nz(v): return None if pd.isna(v) else v
rows = [[r.chemistry, nz(r.bm_min_supply_tpy), nz(r.bm_max_feed_delta), nz(r.bm_max_logistics_x), nz(r.bm_min_capacity_tpy),
         nz(r.hy_min_supply_tpy), nz(r.hy_max_feed_delta), nz(r.hy_max_logistics_x), nz(r.hy_min_capacity_tpy)] for r in bp.itertuples()]
s14 = pd.DataFrame(rows, columns=["Chemistry", "Black mass: minimum accessible supply (t/y)", "Black mass: maximum feed-price increase (USD/t)", "Black mass: maximum logistics multiplier (x)",
    "Black mass: minimum capacity (t/y)", "Hydro: minimum accessible supply (t/y)", "Hydro: maximum feed-price increase (USD/t)", "Hydro: maximum logistics multiplier (x)", "Hydro: minimum capacity (t/y)"])
sheet(wb, "S14", "Table S14. Break-even thresholds for availability, acquisition cost, logistics and plant capacity", s14,
 ["Each threshold is the value of one driver at which the margin of the route is zero, with the other drivers at their equal-supply base values. Blank = no break-even within the range tested (supply up to 8,500 t/y, feed-price change -500 to +1,500 USD/t, logistics multiplier 0-4, capacity 2-50 kt/y with the plant kept full) or the margin is never positive. A minimum capacity of 2,000 t/y is the lower end of the range tested; a negative maximum feed-price increase means the margin is already negative at base feed price.",
  "Derived by src/brp/expanded.py (breakpoints); file results/x_breakpoints.csv."],
 None, {"Chemistry": 12}, inputs=False)


out = root / "supplementary" / "Supplementary_Tables.xlsx"
wb.save(out); print(out)
