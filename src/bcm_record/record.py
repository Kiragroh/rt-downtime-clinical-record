"""Turn query rows into the 11-section record shown in Supplement 2.

Missing values follow two rules, set in config "display":
  * not_recorded   - the source has no entry for the item (no row at all)
  * not_documented - an entry exists, but the value is empty
A missing value is never rendered as a negation such as "No".
"""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

PAGE_WIDTH = 186  # usable width in mm on A4 with 12 mm margins


class Labels:
    def __init__(self, display: dict):
        self.not_recorded = display["not_recorded"]
        self.not_documented = display["not_documented"]
        self.date_format = display["date_format"]
        self.datetime_format = display["datetime_format"]


def is_empty(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip() in {"", "NA", "N/A"})


def to_datetime(value: Any) -> datetime | None:
    if is_empty(value):
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    if isinstance(value, int) or (isinstance(value, str) and re.fullmatch(r"\d{8}", value.strip())):
        s = str(value).strip()
        if s in {"0", "00000000"}:
            return None
        return datetime(int(s[:4]), int(s[4:6]), int(s[6:8]))
    s = str(value).strip()
    try:
        return datetime.fromisoformat(s[:19])
    except ValueError:
        pass
    for fmt in ("%d.%m.%Y %H:%M", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def status(text: str, kind: str) -> dict:
    """A table cell with a status symbol: done, scheduled, alert, info or unknown."""
    return {"text": text, "kind": kind}


def number(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".")


class RecordBuilder:
    def __init__(self, config: dict, rows: dict, snapshot: datetime):
        self.cfg = config
        self.rows = rows
        self.snapshot = snapshot
        self.L = Labels(config["display"])
        self.cut: dict[str, str] = {}

    # ---- formatting helpers -------------------------------------------------
    def d(self, value: Any, missing: str | None = None) -> str:
        dt = to_datetime(value)
        return dt.strftime(self.L.date_format) if dt else (missing or self.L.not_recorded)

    def dt(self, value: Any) -> str:
        v = to_datetime(value)
        if not v:
            return self.L.not_recorded
        if v.hour == 0 and v.minute == 0:
            return v.strftime(self.L.date_format)
        return v.strftime(self.L.datetime_format)

    def field(self, row: dict | None, key: str) -> str:
        if row is None:
            return self.L.not_recorded
        value = row.get(key)
        return self.L.not_documented if is_empty(value) else str(value).strip()

    # ---- section 1 ----------------------------------------------------------
    def demographics(self) -> list[list[str]]:
        rows = self.rows.get("demographics") or []
        if not rows:
            raise LookupError("no demographic record returned for this patient")
        p = rows[0]
        name = " ".join(x for x in (p.get("PatientFirstName"), p.get("PatientLastName")) if not is_empty(x))
        sex = self.field(p, "Sex")
        inpatient = p.get("InPatientFlag")
        admission = (self.L.not_recorded if inpatient is None
                     else "Inpatient" if str(inpatient) in {"1", "True", "true", "Y"} else "Outpatient")
        phones = [x for x in (p.get("PatientMobilePhone"), p.get("PatientHomePhone")) if not is_empty(x)]
        ref = self.field(p, "ReferringPhysician")
        if not is_empty(p.get("ReferringSpecialty")):
            ref += f" ({p['ReferringSpecialty']})"
        if not is_empty(p.get("ReferringPhone")):
            ref += f"; {p['ReferringPhone']}"
        emerg = self.field(p, "EmergencyContactName")
        if not is_empty(p.get("EmergencyContactRelationship")):
            emerg += f" ({p['EmergencyContactRelationship']})"
        if not is_empty(p.get("EmergencyContactPhone")):
            emerg += f"; {p['EmergencyContactPhone']}"
        return [
            ["Patient ID", self.field(p, "PatientId")],
            ["Name", name or self.L.not_documented],
            ["Date of birth / sex", f"{self.d(p.get('PatientDateOfBirth'), self.L.not_documented)} / {sex}"],
            ["Preferred language", self.field(p, "PatientLanguage")],
            ["Interpreter required", self.interpreter()],
            ["Admission status", admission],
            ["Address", self.field(p, "PatientFullAddress")],
            ["Telephone", " / ".join(phones) if phones else self.L.not_documented],
            ["Email", self.field(p, "PatientEMailAddress")],
            ["Treating physician", self.field(p, "TreatingPhysician")],
            ["Referring physician", ref],
            ["Emergency contact", emerg],
        ]

    def _icon_rows(self, names: list[str]) -> list[dict]:
        wanted = {n.strip().lower() for n in names}
        return [r for r in self.rows.get("status_flags", [])
                if str(r.get("StatusIconDescription", "")).strip().lower() in wanted]

    @staticmethod
    def _active(row: dict) -> bool:
        return str(row.get("ActiveEntryIndicator", "")).strip().upper() in {"Y", "1", "TRUE"}

    def interpreter(self) -> str:
        icons = self.cfg["demographics"].get("interpreter_flag_icons") or []
        if not icons:
            return self.L.not_recorded
        hits = self._icon_rows(icons)
        if not hits:
            return self.L.not_recorded
        return "Yes" if any(self._active(r) for r in hits) else "Inactive flag"

    def status_flags(self) -> list[list]:
        out = []
        for flag in self.cfg.get("status_flags", []):
            label, kind = flag["label"], flag.get("kind", "info")
            if flag.get("source") == "allergies":
                out.append(self._allergy_flag(label, kind, flag.get("type_pattern")))
                continue
            hits = self._icon_rows(flag.get("icons", []))
            if hits:
                r = hits[0]
                active = self._active(r)
                out.append([label, status("Active" if active else "Inactive", kind if active else "info"),
                            str(r.get("StatusIconDescription")), self.d(r.get("TransLogDateTime"))])
                continue
            q = self._question(flag.get("question_pattern"))
            if q is not None:
                answered = not is_empty(q.get("PatientResponse"))
                out.append([label,
                            status(str(q["PatientResponse"]).strip() if answered else self.L.not_documented,
                                   kind if answered else "info"),
                            f"{q.get('QuestionnaireTitle') or 'Questionnaire'}",
                            self.d(q.get("QuestionnaireDateTime"))])
                continue
            out.append([label, status(self.L.not_recorded, "unknown"), "No entry in the source data",
                        self.L.not_recorded])
        return out

    def _question(self, pattern: str | None) -> dict | None:
        if not pattern:
            return None
        rx = re.compile(pattern, re.I)
        for q in self.rows.get("questionnaires", []):
            if rx.search(str(q.get("QuestionText", ""))):
                return q
        return None

    def _allergy_flag(self, label: str, kind: str, type_pattern: str | None = None) -> list:
        rows = self.rows.get("allergies", [])
        listed = [r for r in rows if not is_empty(r.get("AllergyDescription"))]
        real = listed
        if type_pattern:
            # Entries without a type are kept, so that an untyped allergy is never hidden.
            real = [r for r in listed if is_empty(r.get("AllergyTypeDesc"))
                    or re.search(type_pattern, str(r["AllergyTypeDesc"]), re.I)]
            if listed and not real:
                return [label, status(self.L.not_recorded, "unknown"), "Other allergy recorded, see section 7",
                        self.L.not_recorded]
        if real:
            detail = "; ".join(
                x for r in real for x in [r["AllergyDescription"].strip()
                                          + (f"; {r['AllergicReaction'].strip()}" if not is_empty(r.get("AllergicReaction")) else "")])
            return [label, status("Active", kind), detail, self.d(real[0].get("DimDateID_AllergyStartedOn"))]
        if any(str(r.get("NoKnownAllergy", "")).upper() in {"Y", "1", "TRUE"} for r in rows):
            return [label, status("No known allergy (recorded)", "info"), "Explicit entry", self.L.not_recorded]
        return [label, status(self.L.not_recorded, "unknown"), "No entry in the source data", self.L.not_recorded]

    # ---- section 2 ----------------------------------------------------------
    def diagnoses(self) -> tuple[list[list[str]], str | None]:
        rows = self.rows.get("diagnoses", [])
        table = [[self.field(r, "DiagnosisCode"), self.field(r, "Diagnosis"), self.field(r, "Region"),
                  self.d(r.get("DxDate"), self.L.not_documented)] for r in rows]
        if not rows:
            return [[self.L.not_recorded, "", "", ""]], None
        notes = []
        for r in rows:
            tnm = " ".join(x.strip() for x in (r.get("TStage"), r.get("NStage"), r.get("MStage")) if not is_empty(x))
            histology = r.get("PathologyComments") if not is_empty(r.get("PathologyComments")) else r.get("HistologyCode")
            line = f"{self.field(r, 'DiagnosisCode')}: " if len(rows) > 1 else ""
            line += (f"Stage: {tnm or self.L.not_documented}  |  Histology: "
                     f"{str(histology).strip() if not is_empty(histology) else self.L.not_documented}")
            if not is_empty(r.get("Comments")):
                line += f"\n{r['Comments'].strip()}"
            notes.append(line)
        return table, "\n".join(notes)

    # ---- section 3 ----------------------------------------------------------
    def dose_text(self, value: Any, unit: Any) -> str:
        """Dose in Gy. A unit is never guessed: without one, the raw value is shown as such."""
        if is_empty(value):
            return self.L.not_documented
        raw = str(value).strip()
        m = re.fullmatch(r"([0-9]+(?:[.,][0-9]+)?)\s*(cGy|Gy)?", raw, re.I)
        if not m:
            return f"{raw} (not interpreted)"
        number_ = float(m.group(1).replace(",", "."))
        in_value = (m.group(2) or "").lower()
        in_field = "" if is_empty(unit) else str(unit).strip().lower()
        if in_value and in_field and in_value != in_field:
            return f"{raw} (conflicting unit: {unit})"
        u = in_value or in_field or str(self.cfg["prescriptions"].get("dose_unit_fallback") or "").lower()
        if u == "gy":
            return f"{number(number_)} Gy"
        if u == "cgy":
            return f"{number(number_ / 100.0)} Gy"
        return f"{raw} (unit {self.L.not_documented.lower()})"

    def prescriptions(self) -> list[list]:
        groups: dict[tuple, dict] = {}
        for r in self.rows.get("prescriptions", []):
            key = (r.get("CourseId"), r.get("DimPrescriptionID"), r.get("AnatomyName"))
            g = groups.setdefault(key, {"row": r, "total": None, "fraction": None})
            if r.get("ItemType") == "TOTAL DOSE":
                g["total"] = self.dose_text(r.get("ItemValue"), r.get("ItemValueUnit"))
            elif r.get("ItemType") == "DOSE PER FRACTION":
                g["fraction"] = self.dose_text(r.get("ItemValue"), r.get("ItemValueUnit"))
        out = []
        for g in groups.values():
            r = g["row"]
            fx = r.get("NumberOfFractions")
            total = g["total"] or self.L.not_documented
            per = f"{g['fraction'] or self.L.not_documented} per fraction"
            dose = f"{total} / {fx} fractions" if not is_empty(fx) else total
            dose += "\n" + per
            approved = str(r.get("Status") or "").strip() or self.L.not_documented
            approval = f"{approved}\n{self.d(r.get('ApprovedOn'), '')}".rstrip()
            if not is_empty(r.get("ApprovedBy")):
                approval += f"\n{r['ApprovedBy']}"
            kind = "done" if approved.lower() == "approved" else "info"
            out.append([f"{self.field(r, 'CourseId')}\n{self.field(r, 'Site')}",
                        f"{self.field(r, 'PrescriptionName')} / rev {self.field(r, 'Revision')}\n{self.field(r, 'AnatomyName')}",
                        dose, self.field(r, "Technique"), status(approval, kind)])
        return out or [[self.L.not_recorded, "", "", "", ""]]

    # ---- sections 4 and 5 ---------------------------------------------------
    def treatment(self) -> tuple[list, str, list, dict]:
        rows = self.rows.get("treatment_status", [])
        table, notes, setup, per_fraction = [], [], [], {}
        for r in rows:
            planned = r.get("PrimaryRefPointPlanned")
            delivered = r.get("PrimaryRefPointDelivered")
            n_plan, n_done, n_rem = r.get("NoFractionsPlanned"), r.get("NoFractionsTreated"), r.get("NoFractionsRemaining")
            cp = f"{self.field(r, 'CourseId')} / {self.field(r, 'PlanSetupId')}"
            shown = [self.L.not_documented if is_empty(x) else f"{number(float(x))} Gy" for x in (delivered, planned)]
            fractions = [self.L.not_documented if is_empty(x) else str(x) for x in (n_done, n_plan)]
            table.append([cp, self.field(r, "PrimaryRefPointId"), " / ".join(fractions), " / ".join(shown),
                          f"{self.d(r.get('FirstDayOfTreatment'))}\n{self.d(r.get('LastDayOfTreatment'))}"])
            if not is_empty(planned) and n_plan:
                per_fraction[r.get("PlanSetupId")] = float(planned) / float(n_plan)
            rem_fx = self.L.not_documented.lower() if is_empty(n_rem) else f"{n_rem} fractions"
            rem_dose = (self.L.not_documented.lower() if is_empty(planned) or is_empty(delivered)
                        else f"{number(float(planned) - float(delivered))} Gy")
            notes.append(f"{cp}: remaining {rem_fx} / {rem_dose}. Treatment unit: {self.field(r, 'MachineId')}.")
            setup.append([cp, self.field(r, "SetupNote")])
        note = "Delivered / planned values at the primary reference point. " + " ".join(notes)
        if not table:
            table = [[self.L.not_recorded, "", "", "", ""]]
            setup = [[self.L.not_recorded, ""]]
            note = "No treated plan in the source data."
        return table, note, setup, per_fraction

    # ---- section 6 ----------------------------------------------------------
    def milestones(self) -> list[list]:
        acts = self.rows.get("activities", [])
        done = {s.lower() for s in self.cfg["appointment_status"]["completed"]}
        out = []
        for m in self.cfg.get("workflow_milestones", []):
            name_rx = re.compile(m.get("name_pattern") or "a^", re.I)
            cat_rx = re.compile(m["category_pattern"], re.I) if m.get("category_pattern") else None
            hits = [a for a in acts
                    if str(a.get("AppointmentStatus", "")).lower() in done
                    and name_rx.search(str(a.get("ActivityName", "")))
                    and (cat_rx is None or cat_rx.search(str(a.get("ActivityCategory", ""))))]
            hits.sort(key=lambda a: to_datetime(a.get("DerivedAppointmentTaskDate")) or datetime.max)
            if not hits:
                out.append([m["milestone"], self.L.not_recorded, self.L.not_recorded, "", status(self.L.not_recorded, "unknown")])
                continue
            a = hits[0] if m.get("pick", "earliest") == "earliest" else hits[-1]
            out.append([m["milestone"], self.field(a, "ActivityName"), self.d(a.get("DerivedAppointmentTaskDate")),
                        self.field(a, "Staff"), status("Completed", "done")])
        return out or [[self.L.not_recorded, "", "", "", ""]]

    # ---- section 7 ----------------------------------------------------------
    def additional(self) -> list[list[str]]:
        demo = (self.rows.get("demographics") or [{}])[0]
        note = demo.get("PatientNotes") if not is_empty(demo.get("PatientNotes")) else demo.get("PatientComment")
        out = [["Patient note", self.L.not_documented if is_empty(note) else str(note).strip(), "Patient record"]]
        ps = self.rows.get("performance_status", [])
        if ps:
            p = ps[0]
            value = " ".join(x for x in (str(p.get("ClassificationSchemeName") or "").strip(),
                                         str(p.get("ClassificationValue") or "").strip()) if x)
            if not is_empty(p.get("PerformanceStatusDescription")):
                value += f" - {p['PerformanceStatusDescription'].strip()}"
            out.append(["Performance status", value or self.L.not_documented, self.d(p.get("DimDateID_AssessmentDate"))])
        else:
            out.append(["Performance status", self.L.not_recorded, ""])
        allergies = [r for r in self.rows.get("allergies", []) if not is_empty(r.get("AllergyDescription"))]
        if allergies:
            for r in allergies:
                text = r["AllergyDescription"].strip()
                if not is_empty(r.get("AllergicReaction")):
                    text += f"; {r['AllergicReaction'].strip()}"
                sev = r.get("AllergySeverityDescripton")
                text += f". Severity: {sev.strip() if not is_empty(sev) else self.L.not_recorded.lower()}."
                out.append(["Allergy", text, self.d(r.get("DimDateID_AllergyStartedOn"))])
        else:
            out.append(["Allergy", self.L.not_recorded, ""])
        for item in self.rows.get("local_items", []):
            out.append([item.get("record", ""), item.get("value", self.L.not_documented), item.get("date", "")])
        smoking, alcohol = demo.get("SmokingUseStatus"), demo.get("AlcoholUseStatus")
        social = (f"Smoking: {smoking.strip() if not is_empty(smoking) else self.L.not_recorded.lower()}; "
                  f"alcohol: {alcohol.strip() if not is_empty(alcohol) else self.L.not_recorded.lower()}.")
        out.append(["Social history", social, "Patient record"])
        tox = self.rows.get("toxicity", [])
        if tox:
            for t in self._limit("toxicity", tox, 3):
                out.append(["Toxicity", f"{self.field(t, 'ToxicityAssessmentType')} {self.field(t, 'ToxicityComponentName')}, "
                                        f"grade {self.field(t, 'ToxicityGrade')}", self.d(t.get("AssessmentDateTime"))])
        else:
            out.append(["Toxicity", self.L.not_recorded, ""])
        return out

    def _limit(self, section: str, rows: list, limit: int) -> list:
        if len(rows) > limit:
            self.cut[section] = f"Shortened: {limit} of {len(rows)} entries shown."
        return rows[:limit]

    def _cut_note(self, section: str, note: str | None = None) -> str | None:
        return " ".join(x for x in (note, self.cut.get(section)) if x) or None

    # ---- sections 8 and 9 ---------------------------------------------------
    def upcoming(self) -> list[list]:
        open_ = {s.lower() for s in self.cfg["appointment_status"]["open"]}
        today = self.snapshot.replace(hour=0, minute=0)
        rows = [a for a in self.rows.get("activities", [])
                if str(a.get("AppointmentStatus", "")).lower() in open_
                and (to_datetime(a.get("DerivedAppointmentTaskDate")) or datetime.min) >= today]
        rows.sort(key=lambda a: to_datetime(a.get("AppointmentDateTime")) or to_datetime(a.get("DerivedAppointmentTaskDate")))
        out = [[self.dt(a.get("AppointmentDateTime") or a.get("DerivedAppointmentTaskDate")), self.field(a, "ActivityName"),
                f"{self.field(a, 'Staff')} / {self.field(a, 'Location')}", status("Scheduled", "scheduled")]
               for a in self._limit("upcoming", rows, self.cfg["upcoming_appointments"]["max_rows"])]
        return out or [[self.L.not_recorded, "", "", ""]]

    def completed(self, per_fraction: dict) -> list[list]:
        recs = sorted(self.rows.get("treatment_records", []),
                      key=lambda r: (to_datetime(r.get("TreatmentDate")) or datetime.min), reverse=True)
        out = []
        for r in self._limit("completed", recs, self.cfg["completed_treatments"]["max_rows"]):
            plan, fx = r.get("PlanSetupId"), r.get("FractionNumber")
            dpf = per_fraction.get(plan)
            dose = f"{number(dpf)} Gy" if dpf is not None else self.L.not_documented
            cum = f"{number(dpf * int(fx))} Gy" if dpf is not None and not is_empty(fx) else self.L.not_documented
            out.append([self.d(r.get("TreatmentDate")), f"{fx} / {plan}", dose, cum, status("Completed", "done")])
        return out or [[self.L.not_recorded, "", "", "", ""]]

    # ---- sections 10 and 11 -------------------------------------------------
    def questionnaires(self) -> list[list[str]]:
        show_empty = self.cfg["questionnaires"]["show_unanswered"]
        out = []
        for q in self.rows.get("questionnaires", []):
            answered = not is_empty(q.get("PatientResponse"))
            if not answered and not show_empty:
                continue
            out.append([f"{self.field(q, 'QuestionnaireTitle')}\n{self.d(q.get('QuestionnaireDateTime'))}",
                        self.field(q, "UserName"), self.field(q, "QuestionText"),
                        str(q["PatientResponse"]).strip() if answered else self.L.not_documented])
        return self._limit("questionnaires", out, self.cfg["questionnaires"]["max_rows"]) or [[self.L.not_recorded, "", "", ""]]

    def journal(self) -> tuple[list, list]:
        limit = self.cfg["journal"]["max_characters_per_entry"]
        current, old = [], []
        for j in self.rows.get("journal", []):
            text = str(j.get("JournalText") or "").strip()
            text = (text[:limit].rstrip() + " [...]") if len(text) > limit else (text or self.L.not_documented)
            flag = str(j.get("ApprovedFlag") or "").upper()
            state = "Signed" if flag == "Y" else "Pending" if flag == "N" else self.L.not_documented
            row = [f"{self.field(j, 'JournalTypeDescription')}\n{self.d(j.get('JournalDate'))}",
                   status(f"{state}\n{self.field(j, 'Author')}", "done" if state == "Signed" else "info"), text]
            (current if str(j.get("JournalValidEntryIndicator", "Y")).upper() == "Y" else old).append(row)
        n = self.cfg["journal"]["max_rows"]
        return (self._limit("journal", current, n) or [[self.L.not_recorded, "", ""]],
                self._limit("superseded", old, n))

    # ---- assembly -----------------------------------------------------------
    def build(self) -> dict:
        demo_rows = self.demographics()
        dx_rows, dx_note = self.diagnoses()
        tx_rows, tx_note, setup_rows, per_fraction = self.treatment()
        journal_rows, superseded = self.journal()
        p = self.rows["demographics"][0]
        name = " ".join(x for x in (p.get("PatientFirstName"), p.get("PatientLastName")) if not is_empty(x))
        page1 = [
            {"title": "1  Patient demographics", "demographics": demo_rows},
            {"title": "Patient status flags", "sub": True, "columns": ["Flag", "Recorded status", "Details", "Date"],
             "widths": [36, 40, 78, 32], "rows": self.status_flags()},
            {"title": "2  Diagnoses", "columns": ["ICD-10", "Diagnosis", "Region", "Date"],
             "widths": [20, 100, 34, 32], "rows": dx_rows, "note": dx_note},
            {"title": "3  Prescriptions", "columns": ["Course / site", "Prescription / target", "Dose", "Technique", "Approval"],
             "widths": [32, 42, 44, 24, 44], "rows": self.prescriptions()},
            {"title": "4  Treatment status", "columns": ["Course / plan", "Reference point", "Fractions", "Total dose",
                                                         "First / last treatment"],
             "widths": [34, 38, 25, 35, 54], "rows": tx_rows, "note": tx_note},
            {"title": "5  Setup notes", "columns": ["Course / plan", "Recorded setup"], "widths": [34, 152],
             "rows": setup_rows,
             "note": "This export documents the recorded setup only; it does not authorise treatment during downtime."},
        ]
        page2 = [
            {"title": "6  Workflow milestones", "columns": ["Milestone", "Activity", "Date", "Staff", "Status"],
             "widths": [34, 55, 29, 35, 33], "rows": self.milestones()},
            {"title": "7  Additional information", "columns": ["Record", "Value", "Date / source"],
             "widths": [37, 111, 38], "rows": self.additional(), "note": self._cut_note("toxicity")},
            {"title": "8  Upcoming appointments", "columns": ["Date / time", "Activity", "Staff / location", "Status"],
             "widths": [43, 45, 65, 33], "rows": self.upcoming(), "note": self._cut_note("upcoming")},
            {"title": "9  Completed treatment sessions", "columns": ["Date", "Fraction / plan", "Dose", "Cumulative dose", "Status"],
             "widths": [33, 45, 27, 44, 37], "rows": self.completed(per_fraction),
             "note": self._cut_note("completed", "Nominal values: planned dose / planned fractions, multiplied by the "
                                                 "fraction number. Delivered dose: see section 4.")},
        ]
        page3 = [
            {"title": "10  Questionnaires", "columns": ["Form / date", "User", "Question", "Recorded answer"],
             "widths": [48, 32, 52, 54], "rows": self.questionnaires(), "note": self._cut_note("questionnaires")},
            {"title": "11  Clinical journal", "columns": ["Type / date", "Status / user", "Entry"],
             "widths": [37, 36, 113], "rows": journal_rows, "note": self._cut_note("journal")},
        ]
        if self.cfg["journal"]["include_superseded"]:
            if superseded:
                page3.append({"title": "Superseded journal versions", "sub": True,
                              "columns": ["Type / date", "Status / user", "Entry"], "widths": [37, 36, 113],
                              "rows": superseded, "note": self._cut_note("superseded")})
            else:
                page3.append({"title": "Superseded journal versions", "sub": True,
                              "note": "No superseded entries in the source data."})
        appendix = []
        if self.cfg["document_appendix"]["enabled"]:
            types = {t.lower() for t in self.cfg["document_appendix"]["document_types"]}
            docs = [r for r in self.rows.get("document_index", [])
                    if not types or str(r.get("DocumentType", "")).lower() in types]
            appendix.append({"title": "Appendix  Document index", "columns": ["Document type", "Template", "Date", "Approved"],
                             "widths": [50, 66, 35, 35],
                             "rows": [[self.field(r, "DocumentType"), self.field(r, "TemplateName"),
                                       self.d(r.get("DocumentDate")), self.d(r.get("ApprovalDate"))]
                                      for r in self._limit("documents", docs, self.cfg["document_appendix"]["max_rows"])]
                             or [[self.L.not_recorded, "", "", ""]],
                             "note": self._cut_note("documents", "Metadata only. Document content and storage locations are not exported.")})
        return {
            "header": {"name": name or self.L.not_documented, "patient_id": str(p.get("PatientId")),
                       "snapshot": self.snapshot.strftime(self.L.datetime_format)},
            "pages": [page1, page2, page3],
            "appendix": appendix,
            "photo": self.rows.get("photo"),
        }
