![rt-downtime-clinical-record](docs/banner.png)

# rt-downtime-clinical-record

[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25833583-1682D4)](https://doi.org/10.5281/zenodo.25833583)

Illustrative read-only SQL queries for the ARIA data warehouse and an FPDF renderer that produce a compact, patient-level clinical record for radiotherapy downtime. The record has the 11 sections of Supplement 2 of the manuscript *Radiotherapy continuity during system downtime: A practical first aid kit for departmental preparedness*. The repository corresponds to checklist item 1.2 (mini clinical record) in Supplement 1.

> **Illustrative example for ARIA.** Schema, table and column names may vary across software versions and must be validated locally. This is consistent with the manuscript's recommendation that vendors provide version-stable standard exports. The code is not a medical device and must not be used clinically without local validation (see [DISCLAIMER.md](DISCLAIMER.md)).

![Synthetic example record, page 1](docs/example_page1.png)

## What it does

* `sql/` holds one parameterised, read-only `SELECT` per section. Each file states the section it serves, its parameter and the assumptions behind it.
* `src/bcm_record/` maps the query results to the record and renders a PDF with [fpdf2](https://py-pdf.github.io/fpdf2/). The record follows two rules for missing values:
  * **Not recorded:** the source contains no entry for the item.
  * **Not documented:** an entry exists, but its value is empty.

  A missing value is never shown as a negation such as "No".
* `fixtures/` holds a wholly synthetic patient (*Martin Beispiel*, `DEMO-BCM-001`). With it, the renderer can be tested without any database: the demo mode runs the same mapping code on fixture rows that mimic the query results.
* `config.example.yaml` holds every site-specific value: connection placeholders, status-icon descriptions, activity names for workflow milestones, display labels and the optional document appendix.

The focus is the compact three-page summary used for triage during an outage. Appending further document types is an optional, configurable flag (`document_appendix`). It lists document metadata only.

## Sections and data sources

| Section in Supplement 2 | SQL file | Main ARIA data-warehouse objects |
|---|---|---|
| 1 Patient demographics | `01_demographics.sql` | `DimPatient`, `GetPatientsDemographicsInfo`, `FactPatient`, `DimDoctor`, `DimPatientAdmissionStatus` |
| 1 Patient photo (optional) | `01c_patient_photo_optional.sql` | `DimPatientPhoto`; by default a neutral placeholder is drawn (`output.photo`) |
| 1 Patient status flags | `01b_status_flags.sql`, `07b_allergies.sql`, `10_questionnaires.sql` | `FactPatientStatusIcon`, `DimStatusIcon`, `FactPatientAllergy`, `FactQuestionnaires` |
| 2 Diagnoses | `02_diagnoses.sql` | `FactPatientDiagnosis`, `DimDiagnosisCode`, `DimDxSite` |
| 3 Prescriptions | `03_prescriptions.sql` | `FactPatientPrescription`, `DimPrescription`, `DimPrescriptionAnatomy`, `DimCourse` |
| 4 Treatment status | `04_treatment_status.sql` | `DimPlan`, `DimCourse`, `FactTreatmentHistory`, `DimMachine` |
| 5 Setup notes | `04_treatment_status.sql` | `DimField.SetupNote` (first treatment field of the plan) |
| 6 Workflow milestones | `06_activities.sql` | `DimActivityTransaction`, `DimActivity` (mapped in `config.yaml`) |
| 7 Additional information | `01_demographics.sql`, `07a`–`07c` | `DimPatient` (notes, social history), `DimPatientPerformanceStatus`, `FactPatientAllergy`, `FactPatientToxicity`; optional local items |
| 8 Upcoming appointments | `06_activities.sql` | `DimActivityTransaction` (open, from today) |
| 9 Completed treatment sessions | `09_treatment_records.sql` | `FactTreatmentHistory`, `DimPlan` |
| 10 Questionnaires | `10_questionnaires.sql` | `FactQuestionnaires`, `DimQuestionnaires` |
| 11 Clinical journal | `11_journal.sql` | `DimPatientJournal` (current and superseded versions) |
| Optional document index | `12_document_index_optional.sql` | ARIA clinical database (`dbo`), metadata only |

`00_resolve_patient.sql` maps the site patient identifier to the data-warehouse key used by all other queries.

Some data have no standard field and are therefore configured locally:

* **Interpreter need and implanted devices:** map them to status icons, or leave them as "Not recorded".
* **Workflow milestones:** match activity names with regular expressions.
* **Medication lists:** optional local items from another source.

## Quick start (demo, no database)

```bash
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
PYTHONPATH=src python -m bcm_record demo --out output
# Windows PowerShell: $env:PYTHONPATH="src"; python -m bcm_record demo --out output
python -m pytest -q
```

The demo writes `output/DEMO-BCM-001_demo_record.pdf`, three pages, all data synthetic.

## Use with an ARIA data warehouse

1. Install the database driver: `pip install -r requirements-aria.txt` (pyodbc) and a Microsoft ODBC driver for SQL Server.
2. Copy `config.example.yaml` to `config.yaml`. That file is ignored by git.
3. Set the connection values as environment variables (`ARIA_DWH_ODBC_DRIVER`, `ARIA_DWH_SERVER`, `ARIA_DWH_DATABASE`). Only Windows authentication is supported, so no password is stored in any file.
4. Use a database account with read permission only. The code sets `ApplicationIntent=ReadOnly` and opens the connection read-only. In addition, `sql_loader.py` refuses any SQL file that is not a single `SELECT`/`WITH` statement or that contains a write keyword.
5. Adapt the status-flag, milestone and appointment-status mappings to your local catalogues.
6. Test with a test patient and compare every section with the source system before relying on the output:

   ```bash
   PYTHONPATH=src python -m bcm_record export --config config.yaml --patient-id <PATIENT_ID>
   ```

Column names were checked against the schema export of one ARIA data-warehouse version. The published queries themselves have not been executed against a clinical database. Before use, check table and column names against your installation (for example with `INFORMATION_SCHEMA.COLUMNS`), as well as language suffixes such as `ENU`/`DEU` and dose units (cGy or Gy).

## Configuration mapping

| Key | Purpose |
|---|---|
| `database`, `document_database` | Connection placeholders, read from environment variables |
| `display.not_recorded`, `display.not_documented` | Labels for missing values |
| `status_flags` | Flag label, local status-icon descriptions, optional questionnaire pattern, symbol |
| `demographics.interpreter_flag_icons` | Status icons that indicate an interpreter need |
| `output.photo`, `output.photo_caption` | Photo field in section 1: placeholder (default), photo from ARIA, or none |
| `prescriptions.dose_unit_fallback` | Empty by default: a missing dose unit is reported, not guessed |
| `workflow_milestones` | Regular expressions for activity name and category, earliest or latest match |
| `appointment_status` | Status values treated as completed or open |
| `journal`, `questionnaires`, `upcoming_appointments`, `completed_treatments` | Row limits and truncation |
| `additional_information.local_items_file` | Optional JSON list of extra rows for section 7 (e.g. medication) |
| `document_appendix` | Optional document index, off by default |

## Storing the output

The PDF contains patient data. It is only useful if it can be opened when the hospital network, servers or normal login are unavailable. It must also be protected like any other clinical record:

* Store it encrypted, on a separate computer or drive and with a disconnected copy, as described in Supplement 1.
* Restrict access to authorised staff.
* Define how long copies are kept and how they are destroyed, including printouts. Agree this with information security and data protection.
* Keep keys, passwords and the PDF viewer available without the hospital domain.
* Do not commit generated records, real configurations or exports to version control. `.gitignore` excludes them.

## Repository layout

```
sql/                 read-only queries, one per section
src/bcm_record/      configuration, sources, mapping and FPDF renderer
fixtures/            synthetic demo data and demo configuration
tests/               build, read-only and missing-value tests
tools/leak_scan.py   scans the repository for site names, paths and credentials
docs/                example page image
```

## Citation

If you use or adapt this code, please cite the manuscript (citation to be added after publication) and the archived software:

> Grohmann M. rt-downtime-clinical-record: illustrative read-only ARIA queries and PDF renderer for a compact radiotherapy downtime record (version 1.0.0). Zenodo; 2026. https://doi.org/10.5281/zenodo.25833583

## License

MIT, see [LICENSE](LICENSE). See also [DISCLAIMER.md](DISCLAIMER.md).

The banner image was generated with an AI image model (GPT Image) and shows no real device, person or institution.
