"""Extracts the source data embedded into a report: the invisible `sct-source-data` JSON block of an HTML report, or the
invisible text block that stays in the text layer of the PDF printed from it.

Creates `<report name>_source/` next to the report with:
    data/<SerialNumber>.json    measurement files the report was built on
    <specification file name>   the YAML specification the report was compared against (as parsed from the file, without comments)

Run:
    uv run python tools/extract_report_data.py results/Device.html
    uv run python tools/extract_report_data.py results/Device.pdf
"""

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from src.helpers import decode_from_text  # noqa: E402

BLOCK_PATTERN = re.compile(r'<script type="application/json" id="sct-source-data">(.*?)</script>', re.DOTALL)


def read_source_data(report_path: Path) -> dict:
    """
    Reads the embedded source data of a report.

    Args:
        report_path: Path to the HTML report or to the PDF printed from it.

    Returns:
        dict: The payload {"devices": [...], "spec": {...}}.

    Raises:
        ValueError: If the report has no source data block or the block is damaged.
    """
    if report_path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        return decode_from_text("".join(page.extract_text() for page in PdfReader(report_path).pages))

    match = BLOCK_PATTERN.search(report_path.read_text(encoding="utf-8"))
    if not match:
        raise ValueError(f"No source data block in {report_path}")
    return json.loads(match.group(1))


def extract(report_path: Path) -> Path:
    """
    Writes the embedded source data of a report into `<report name>_source/` next to it.

    Args:
        report_path: Path to the HTML report or to the PDF printed from it.

    Returns:
        Path: The created folder.
    """
    payload = read_source_data(report_path)
    target = report_path.with_name(f"{report_path.stem}_source")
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
    parser.add_argument("report", type=Path, help="HTML report or PDF to extract the source data from")
    args = parser.parse_args()
    try:
        print(extract(args.report))
    except (OSError, ValueError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
