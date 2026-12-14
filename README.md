# Battery recycling profitability: chemistry x route screening

Python port, audit and extensions of `Battery_Recycling_Profitability_Analysis.xlsx` (31 chemistry-route cases, USD per tonne of feed), with figures, mass-balance flowsheets and a manuscript draft.

## Layout
- `src/brp/model.py` – port of the workbook (mass balance, revenue, economics, MCDA, sensitivity, scale, break-even)
- `src/brp/analysis.py` – audit scenarios (equal supply, USGS Co price, free feed, price grid)
- `src/brp/figures.py`, `src/brp/flowsheets.py` – matplotlib figures and Graphviz flowsheets
- `data/*.csv` – inputs extracted from the workbook; `results/*.csv` – outputs
- `scripts/verify_against_workbook.py` – checks the port against the workbook's cached values
- `scripts/run_all.py` – regenerates everything (`python scripts/run_all.py [workbook.xlsx]`)
- `figures/` (11 figures, `fig01` is the methodology flowsheet) and `figures/flowsheets/` (31 flowsheets; needs Graphviz `dot`)
- `manuscript/manuscript.md` (+ `.docx`), `AUDIT.md`

## Run
```
pip install -r requirements.txt
python scripts/run_all.py
pytest
```
