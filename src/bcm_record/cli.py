"""Command line: build the synthetic demo or export one patient from ARIA (read-only)."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from .config import load_config
from .record import RecordBuilder
from .render import render_pdf
from .sources import AriaSource, FixtureSource

REPO = Path(__file__).resolve().parents[2]
DEMO_FIXTURE = REPO / "fixtures" / "demo_rows.json"
DEMO_CONFIG = REPO / "fixtures" / "demo_config.yaml"
DEMO_PATIENT = "DEMO-BCM-001"


def _safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", value)


def build(source, config: dict, patient_id: str, out_dir: Path) -> dict:
    rows = source.fetch_all(patient_id, include_documents=config["document_appendix"]["enabled"])
    record = RecordBuilder(config, rows, source.snapshot()).build()
    name = config["output"]["filename_pattern"].format(patient_key=_safe_name(patient_id))
    return render_pdf(record, config, out_dir / name)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bcm_record", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo", help="render the synthetic example without a database")
    demo.add_argument("--out", default="output", help="output directory")
    exp = sub.add_parser("export", help="export one patient from the ARIA data warehouse (read-only)")
    exp.add_argument("--config", required=True, help="path to config.yaml")
    exp.add_argument("--patient-id", required=True, help="site patient identifier (DimPatient.PatientId)")
    exp.add_argument("--out", default=None, help="output directory (default: config output.directory)")
    args = parser.parse_args(argv)

    if args.command == "demo":
        config = load_config(DEMO_CONFIG)
        result = build(FixtureSource(DEMO_FIXTURE), config, DEMO_PATIENT, Path(args.out))
    else:
        config = load_config(args.config)
        out = Path(args.out or config["output"]["directory"])
        result = build(AriaSource(config), config, args.patient_id, out)
    print(f"Written {result['path']} ({result['pages']} pages)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
