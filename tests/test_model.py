import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np
from brp import model as m, analysis as an

def _inp():
    return m.read_inputs(ROOT / "data")

def test_31_cases():
    assert len(m.run(_inp())["economics"]) == 31

def test_margin_identity():
    e = m.run(_inp())["economics"]
    assert np.allclose(e.margin, e.revenue - e.total_cost)

def test_li2co3_stoichiometry():
    assert abs(m.c(_inp(), "li2co3") - 5.3235) < 1e-3

def test_equal_supply_changes_throughput():
    e = m.run(an.equal_supply(_inp()))["economics"]
    assert np.allclose(e.throughput_tpy[:28], 8500)

def test_mechanical_mass_closure_not_negative():
    mb = m.run(_inp())["mass_balance"]
    assert (mb["Unrecovered"] > -1e-6).all()

def test_feed_free_removes_feed_cost():
    e = m.run(an.feed_free(_inp()))["economics"]
    assert (e.feed == 0).all()
