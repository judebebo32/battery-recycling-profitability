# Battery recycling profitability: chemistry x route screening

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/judebebo32/battery-recycling-profitability/blob/main/notebooks/battery_recycling_colab.ipynb) main analysis, Figures 1-10 and 16

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/judebebo32/battery-recycling-profitability/blob/main/notebooks/expanded_analysis_colab.ipynb) expanded analysis, four-panel Figures 11-15

Python port, audit and extensions of `Battery_Recycling_Profitability_Analysis.xlsx` (31 chemistry-route cases, USD per tonne of feed), with figures, mass-balance flowsheets and a manuscript draft.

## Layout
- `src/brp/model.py` – port of the workbook (mass balance, revenue, economics, MCDA, sensitivity, scale, break-even)
- `src/brp/analysis.py` – audit scenarios (equal supply, USGS Co price, free feed, price grid)
- `src/brp/figures.py`, `src/brp/flowsheets.py` – matplotlib figures and flowsheets
- `src/brp/expanded.py` – expanded analysis: chemistry-specific indicators (contained value, cost per kg of metal, break-even feed price and distance), route-specific indicators, closed-form conditions under which hydrometallurgy or direct regeneration matches black mass, one-at-a-time driver sweeps and break-even thresholds, regime maps
- `src/brp/figures_expanded.py` – five four-panel (a-d) figures: `fig13`-`fig17` (manuscript Figures 11-15)
- `data/*.csv` – inputs extracted from the workbook; `results/*.csv` – outputs
- `scripts/verify_against_workbook.py` – checks the port against the workbook's cached values
- `scripts/run_all.py` – regenerates everything (`python scripts/run_all.py [workbook.xlsx]`)
- `figures/` (17 figures; `fig01` is the methodology flowsheet, `fig13`-`fig17` the expanded four-panel figures) and `figures/flowsheets/` (31 colour-coded flowsheets)
- `manuscript/manuscript.md` (+ `.docx`), `manuscript/Manuscript_expanded.docx` (third draft with Sections 2.9 and 3.6-3.9), `supplementary/` (Tables S1-S14 as xlsx and Word), `AUDIT.md`
- `results/x_*.csv` – outputs of the expanded analysis (indicators, thresholds, sweeps, regime grids)

## Run
```
pip install -r requirements.txt
python scripts/run_all.py
pytest
```
