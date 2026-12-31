import pytest

from bcm_record.cli import DEMO_CONFIG
from bcm_record.config import load_config
from bcm_record.record import RecordBuilder
from test_missing_values import build, rows
from datetime import datetime


@pytest.mark.parametrize("value,unit,expected", [
    ("6000", "cGy", "60 Gy"), ("6000 cGy", "cGy", "60 Gy"), ("6000 cGy", "", "60 Gy"),
    ("60", "Gy", "60 Gy"), ("60 Gy", "", "60 Gy"), ("60,5", "Gy", "60.5 Gy"),
    ("60", "", "60 (unit not documented)"), ("60 Gy", "cGy", "60 Gy (conflicting unit: cGy)"),
    ("see note", "Gy", "see note (not interpreted)"), (None, "Gy", "Not documented"),
])
def test_dose_units_are_never_guessed(value, unit, expected):
    b = RecordBuilder(load_config(DEMO_CONFIG), {}, datetime(2026, 9, 14))
    assert b.dose_text(value, unit) == expected


def test_missing_delivered_dose_is_not_zero():
    r = rows()
    r["treatment_status"][0]["PrimaryRefPointDelivered"] = None
    block = build(r)["pages"][0][4]
    assert block["rows"][0][3] == "Not documented / 60 Gy"
    assert "0 Gy" not in block["note"].replace("60 Gy", "")


def test_two_fractions_on_one_day_are_both_listed():
    r = rows()
    r["treatment_records"] = [{"TreatmentDate": "2026-09-03", "PlanSetupId": "P1_DEMO", "FractionNumber": n} for n in (1, 2)]
    assert len(build(r)["pages"][1][3]["rows"]) == 2


def test_shortened_lists_are_announced():
    r = rows()
    r["treatment_records"] = [{"TreatmentDate": "2026-09-03", "PlanSetupId": "P1_DEMO", "FractionNumber": n} for n in range(1, 13)]
    assert "Shortened: 8 of 12 entries shown." in build(r)["pages"][1][3]["note"]


def test_other_allergy_does_not_set_the_drug_flag():
    r = rows()
    r["allergies"][0].update(AllergyDescription="Pollen", AllergyTypeDesc="Environmental")
    flag = build(r)["pages"][0][1]["rows"][0]
    assert flag[1]["text"] == "Not recorded" and "see section 7" in flag[2]


def test_untyped_allergy_is_not_hidden():
    r = rows()
    r["allergies"][0]["AllergyTypeDesc"] = None
    assert build(r)["pages"][0][1]["rows"][0][1]["text"] == "Active"


def test_stage_is_labelled_when_several_diagnoses_exist():
    r = rows()
    r["diagnoses"].append(dict(r["diagnoses"][0], DiagnosisCode="C34.1", TStage="cT1", NStage="", MStage=""))
    note = build(r)["pages"][0][2]["note"]
    assert "C61: Stage: cT2b cN0 cM0" in note and "C34.1: Stage: cT1" in note
