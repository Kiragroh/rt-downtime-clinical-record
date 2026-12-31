from pathlib import Path

from bcm_record.cli import DEMO_CONFIG, DEMO_FIXTURE, DEMO_PATIENT, build
from bcm_record.config import load_config
from bcm_record.sources import FixtureSource

SECTIONS = ["1  Patient demographics", "Patient status flags", "2  Diagnoses", "3  Prescriptions",
            "4  Treatment status", "5  Setup notes", "6  Workflow milestones", "7  Additional information",
            "8  Upcoming appointments", "9  Completed treatment sessions", "10  Questionnaires",
            "11  Clinical journal"]


def test_demo_renders_three_pages_with_all_sections(tmp_path: Path):
    result = build(FixtureSource(DEMO_FIXTURE), load_config(DEMO_CONFIG), DEMO_PATIENT, tmp_path)
    assert result["pages"] == 3
    titles = [s["title"] for s in result["sections"]]
    for title in SECTIONS:
        assert title in titles
    pages = {s["title"]: s["page"] for s in result["sections"]}
    assert pages["5  Setup notes"] == 1 and pages["9  Completed treatment sessions"] == 2
    assert Path(result["path"]).stat().st_size > 5000


def test_document_appendix_is_optional(tmp_path: Path):
    cfg = load_config(DEMO_CONFIG)
    cfg["document_appendix"]["enabled"] = True
    result = build(FixtureSource(DEMO_FIXTURE), cfg, DEMO_PATIENT, tmp_path)
    assert result["pages"] == 4
    assert result["sections"][-1]["title"].startswith("Appendix")


def test_photo_placeholder_is_drawn_and_can_be_disabled(tmp_path: Path):
    cfg = load_config(DEMO_CONFIG)
    result = build(FixtureSource(DEMO_FIXTURE), cfg, DEMO_PATIENT, tmp_path)
    assert {"title": "photo:placeholder", "page": 1} in result["sections"]
    cfg["output"]["photo"] = "none"
    result = build(FixtureSource(DEMO_FIXTURE), cfg, DEMO_PATIENT, tmp_path)
    assert {"title": "photo:none", "page": 1} in result["sections"]
    assert result["pages"] == 3
