import json
import sys
from pathlib import Path

import yaml
from jinja2 import Environment, select_autoescape
from jinja2.utils import htmlsafe_json_dumps

import src.helpers as helpers

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import extract_report_data  # noqa: E402

BLOCK_TEMPLATE = '<script type="application/json" id="sct-source-data">\n{{ source_data_json }}\n</script>'


def test_source_data_round_trip(tmp_path):
    """The embedded block survives rendering (including a closing script tag in the data) and is extracted back."""
    data = {"SerialNumber": "SN1", "Note": "</script><b>&'", "Measurements": []}
    spec_values = {"Brightness": {"min": 80, "typ": 100, "max": None}}
    source_data = helpers.build_source_data([("SN1", data)], "Dev.yaml", spec_values)

    html = Environment(autoescape=select_autoescape(["html"])).from_string(BLOCK_TEMPLATE).render(
        source_data_json=htmlsafe_json_dumps(source_data, indent=2, ensure_ascii=False))
    report = tmp_path / "Dev.html"
    report.write_text(f"<html><body>{html}</body></html>", encoding="utf-8")

    target = extract_report_data.extract(report)

    assert target == tmp_path / "Dev_source"
    assert json.loads((target / "data" / "SN1.json").read_text(encoding="utf-8")) == data
    assert yaml.safe_load((target / "Dev.yaml").read_text(encoding="utf-8")) == spec_values
