"""Load the SQL files and make sure every statement is a read-only SELECT."""
from __future__ import annotations

import re
from pathlib import Path

SQL_DIR = Path(__file__).resolve().parents[2] / "sql"

# Query key -> SQL file. The order follows the sections of the record.
QUERY_FILES = {
    "resolve_patient": "00_resolve_patient.sql",
    "demographics": "01_demographics.sql",
    "status_flags": "01b_status_flags.sql",
    "photo": "01c_patient_photo_optional.sql",
    "diagnoses": "02_diagnoses.sql",
    "prescriptions": "03_prescriptions.sql",
    "treatment_status": "04_treatment_status.sql",
    "activities": "06_activities.sql",
    "performance_status": "07a_performance_status.sql",
    "allergies": "07b_allergies.sql",
    "toxicity": "07c_toxicity.sql",
    "treatment_records": "09_treatment_records.sql",
    "questionnaires": "10_questionnaires.sql",
    "journal": "11_journal.sql",
    "document_index": "12_document_index_optional.sql",
}

_FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|REVOKE|"
    r"DENY|BACKUP|RESTORE|INTO|OPENROWSET|OPENQUERY|BULK|SP_\w+|XP_\w+)\b",
    re.IGNORECASE,
)


class ReadOnlyViolation(ValueError):
    """Raised when a SQL file contains anything other than a single SELECT."""


def strip_sql_comments(sql: str) -> str:
    sql = re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)
    sql = re.sub(r"--[^\n]*", " ", sql)
    return sql


def assert_read_only(sql: str, name: str = "query") -> None:
    body = strip_sql_comments(sql)
    # remove string literals before keyword checks
    body_no_strings = re.sub(r"'(?:[^']|'')*'", "''", body)
    statements = [s for s in body_no_strings.split(";") if s.strip()]
    if len(statements) != 1:
        raise ReadOnlyViolation(f"{name}: exactly one statement expected, found {len(statements)}")
    head = statements[0].lstrip().split(None, 1)[0].upper()
    if head not in {"SELECT", "WITH"}:
        raise ReadOnlyViolation(f"{name}: statement must start with SELECT or WITH, not {head}")
    hit = _FORBIDDEN.search(body_no_strings)
    if hit:
        raise ReadOnlyViolation(f"{name}: forbidden keyword {hit.group(0)!r}")


def load_query(key: str) -> str:
    sql = (SQL_DIR / QUERY_FILES[key]).read_text(encoding="utf-8")
    assert_read_only(sql, QUERY_FILES[key])
    return sql


def placeholder_count(sql: str) -> int:
    body = re.sub(r"'(?:[^']|'')*'", "''", strip_sql_comments(sql))
    return body.count("?")
