# tests/test_calculate.py

import random
import subprocess
import sys
from pathlib import Path

import pytest

from src import calculate

# Reference pairs of Sharma, Wu, Dalal (2005): (L1, a1, b1), (L2, a2, b2), Delta E 2000
SHARMA_PAIRS = [
    ((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
    ((50.0, 3.1571, -77.2803), (50.0, 0.0, -82.7485), 2.8615),
    ((50.0, 2.8361, -74.0200), (50.0, 0.0, -82.7485), 3.4412),
    ((50.0, 2.5, 0.0), (50.0, 0.0, -2.5), 4.3065),
    ((50.0, 2.5, 0.0), (73.0, 25.0, -18.0), 27.1492),
    ((50.0, 2.5, 0.0), (61.0, -5.0, 29.0), 22.8977),
    ((50.0, 2.5, 0.0), (56.0, -27.0, -3.0), 31.9030),
    ((50.0, 2.5, 0.0), (58.0, 24.0, 15.0), 19.4535),
]


@pytest.mark.parametrize("lab1, lab2, expected", SHARMA_PAIRS)
def test_delta_e_matches_the_published_pairs(lab1, lab2, expected):
    """Delta E 2000 reproduces the reference values of the CIEDE2000 paper in both directions."""
    assert calculate.delta_e_cie2000(lab1, lab2) == pytest.approx(expected, abs=1e-4)
    assert calculate.delta_e_cie2000(lab2, lab1) == pytest.approx(expected, abs=1e-4)


def test_delta_e_of_equal_colors_is_zero():
    assert calculate.delta_e_cie2000((40.0, 10.0, -20.0), (40.0, 10.0, -20.0)) == 0.0


def test_xyy_to_lab_of_the_d50_white_is_100_0_0():
    """The D50 white point (x, y of D50, Y = 1) converts to L = 100, a = b = 0."""
    x = 0.96422 / (0.96422 + 1.0 + 0.82521)
    y = 1.0 / (0.96422 + 1.0 + 0.82521)
    assert calculate.xyy_to_lab(x, y, 1.0) == pytest.approx((100.0, 0.0, 0.0), abs=1e-9)


def test_xyy_to_lab_with_zero_y_is_black():
    assert calculate.xyy_to_lab(0.3, 0.0, 100.0) == pytest.approx((0.0, 0.0, 0.0), abs=1e-12)


def test_matches_colormath_on_random_data():
    """Own conversion and Delta E give the same values as colormath on random data (colormath is a dev dependency)."""
    pytest.importorskip("colormath2")
    from colormath2.color_conversions import convert_color
    from colormath2.color_diff import delta_e_cie2000
    from colormath2.color_objects import LabColor, xyYColor

    rnd = random.Random(7)
    for _ in range(3000):
        x, y, lv = rnd.uniform(0.05, 0.75), rnd.uniform(0.02, 0.85), rnd.uniform(0.0, 1500.0)
        expected_lab = convert_color(xyYColor(x, y, lv), LabColor)
        lab = calculate.xyy_to_lab(x, y, lv)
        assert lab == pytest.approx((expected_lab.lab_l, expected_lab.lab_a, expected_lab.lab_b), abs=1e-9)

        other = (rnd.uniform(0, 100), rnd.uniform(-120, 120), rnd.uniform(-120, 120))
        expected = delta_e_cie2000(expected_lab, LabColor(*other))
        assert calculate.delta_e_cie2000(lab, other) == pytest.approx(expected, rel=1e-9, abs=1e-9)


def test_report_calculations_do_not_import_colormath():
    """Importing the calculations does not load colormath (the start time of --evaluate)."""
    root = Path(__file__).resolve().parents[2]
    code = "import sys; import src.calculate; sys.exit(1 if any(m.startswith(('colormath2', 'networkx')) for m in sys.modules) else 0)"
    assert subprocess.run([sys.executable, "-c", code], cwd=root).returncode == 0
