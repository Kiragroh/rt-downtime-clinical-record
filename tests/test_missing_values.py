import copy
import json
from datetime import datetime

from bcm_record.cli import DEMO_CONFIG, DEMO_FIXTURE, DEMO_PATIENT
from bcm_record.config import load_config
from bcm_record.record import RecordBuilder


def rows():
    data = json.loads(DEMO_FIXTURE.read_text(encoding="utf-8"))
    r = copy.deepcopy(data["patients"][DEMO_PATIENT])
    r["patient_key"] = DEMO_PATIENT
    return r


def cells(record):
    out = []
    for page in record["pages"]:
        for block in page:
            for row in block.get("rows", []) + block.get("demographics", []):
                out += [c["text"] if isinstance(c, dict) else str(c) for c in row]
    return out


def build(r):
    return RecordBuilder(load_config(DEMO_CONFIG), r, datetime(2026, 9, 14, 18, 0)).build()


def test_unanswered_question_is_not_documented_not_no():
    record = build(rows())
    flags = record["pages"][0][1]["rows"]
    prior_rt = [f for f in flags if f[0] == "Prior radiotherapy"][0]
    assert prior_rt[1]["text"] == "Not documented"
    implant = [f for f in flags if f[0] == "Implant status"][0]
    assert implant[1]["text"] == "Not recorded"


def test_absent_sources_are_not_recorded():
    r = rows()
    for key in ("allergies", "performance_status", "toxicity", "questionnaires", "journal"):
        r[key] = []
    text = cells(build(r))
    assert "Not recorded" in text
    assert "No" not in text and "no" not in text


def test_empty_values_are_not_documented():
    r = rows()
    r["demographics"][0]["PatientLanguage"] = ""
    r["demographics"][0]["PatientNotes"] = None
    demo = build(r)["pages"][0][0]["demographics"]
    assert ["Preferred language", "Not documented"] in demo
