import pytest
from pycalphad import variables as v

from refstate import _build_reference


def test_complete_gibbs_branches_use_lower_inclusive_intervals():
    expression = _build_reference("FE", {"gibbs_intervals": [
        {"lower": 1, "upper": 100, "expression": "-2*T*ln(T)"},
        {"lower": 100, "upper": 200, "expression": "300 - 5*T"},
    ]})

    assert float(expression.subs({v.T: 50})) == pytest.approx(-391.2023005428146)
    assert float((-v.T * expression.diff(v.T, 2)).subs({v.T: 50})) == pytest.approx(2)
    assert float(expression.subs({v.T: 100})) == -200
    assert float(expression.subs({v.T: 200})) == 0
    assert float(expression.subs({v.T: 0})) == 0


@pytest.mark.parametrize(("intervals", "other", "error"), [
    ([], {}, "standalone"),
    ([{"lower": 0, "upper": 50, "expression": "T"}], {"einstein": {}}, "standalone"),
    ([{"lower": 0, "upper": 50, "expression": "T"},
      {"lower": 60, "upper": 100, "expression": "T"}], {}, "contiguous"),
    ([{"lower": 0, "upper": float("inf"), "expression": "T"}], {}, "finite"),
    ([{"lower": 0, "upper": 50, "expression": "T + P"}], {}, "T only"),
    ([{"lower": 0, "upper": 50, "expression": "T + 1/0"}], {}, "finite Gibbs"),
])
def test_invalid_gibbs_intervals_are_rejected(intervals, other, error):
    with pytest.raises(ValueError, match=error):
        _build_reference("FE", {"gibbs_intervals": intervals, **other})
