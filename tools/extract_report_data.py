"""Extracts the source data embedded into an HTML report (the invisible `sct-source-data` JSON block).

Creates `<report name>_source/` next to the report with:
    data/<SerialNumber>.json    measurement files the report was built on
    <specification file name>   the YAML specification the report was compared against (as parsed from the file, without comments)

Run:
    uv run python tools/extract_report_data.py results/Device.html
"""

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

BLOCK_PATTERN = re.compile(r'<script type="application/json" id="sct-source-data">(.*?)</script>', re.DOTALL)


def read_source_data(html_path: Path) -> dict:
    """
    Reads the embedded source data block of a report.

    Args:
        html_path: Path to the HTML report.

    Returns:
        dict: The payload {"devices": [...], "spec": {...}}.

    Raises:
        ValueError: If the report has no source data block.
    """
    match = BLOCK_PATTERN.search(html_path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"No source data block in {html_path}")
    return json.loads(match.group(1))


def extract(html_path: Path) -> Path:
    """
    Writes the embedded source data of a report into `<report name>_source/` next to it.

    Args:
        html_path: Path to the HTML report.

    Returns:
        Path: The created folder.
    """
    payload = read_source_data(html_path)
    target = html_path.with_name(f"{html_path.stem}_source")
    data_dir = target / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    for device in payload["devices"]:
        (data_dir / f"{device['serial']}.json").write_text(
            json.dumps(device["data"], ensure_ascii=False, indent=2), encoding="utf-8")

    spec = payload["spec"]
    (target / spec["file"]).write_text(
        yaml.safe_dump(spec["values"], allow_unicode=True, sort_keys=False), encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", type=Path, help="HTML report to extract the source data from")
    args = parser.parse_args()
    try:
        print(extract(args.report))
    except (OSError, ValueError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
