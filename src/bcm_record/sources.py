"""Data sources: the ARIA data warehouse (read-only) and a synthetic JSON fixture."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .sql_loader import load_query, placeholder_count

PATIENT_QUERIES = [
    "demographics", "status_flags", "diagnoses", "prescriptions", "treatment_status",
    "activities", "performance_status", "allergies", "toxicity", "treatment_records",
    "questionnaires", "journal",
]


class FixtureSource:
    """Returns rows from a JSON file shaped like the query results. No database needed."""

    def __init__(self, path: str | Path):
        self.data = json.loads(Path(path).read_text(encoding="utf-8"))

    def snapshot(self) -> datetime:
        return datetime.fromisoformat(self.data["snapshot"])

    def fetch_all(self, patient_id: str, include_documents: bool = False) -> dict[str, list[dict]]:
        rows = self.data["patients"].get(patient_id)
        if rows is None:
            raise KeyError(f"patient {patient_id!r} not in fixture")
        out = {k: list(rows.get(k, [])) for k in PATIENT_QUERIES}
        out["patient_key"] = patient_id
        out["local_items"] = rows.get("local_items", [])
        out["photo"] = None  # the synthetic demo always uses the placeholder
        out["document_index"] = rows.get("document_index", []) if include_documents else []
        return out


def _connection_string(db: dict) -> str:
    missing = [k for k in ("driver", "server", "database") if not db.get(k)]
    if missing:
        raise ValueError("database settings missing: " + ", ".join(missing)
                         + " (set them via environment variables, see config.example.yaml)")
    parts = [f"DRIVER={{{db['driver']}}}", f"SERVER={db['server']}", f"DATABASE={db['database']}"]
    if db.get("trusted_connection", True):
        parts.append("Trusted_Connection=yes")
    else:
        raise ValueError("Only Windows authentication (trusted_connection: true) is supported in "
                         "this example, so that no password is stored in a configuration file.")
    if db.get("read_only_intent", True):
        parts.append("ApplicationIntent=ReadOnly")
    parts.append("Encrypt=yes" if db.get("encrypt", True) else "Encrypt=no")
    return ";".join(parts)


class AriaSource:
    """Runs the read-only SQL files against the ARIA data warehouse via pyodbc."""

    def __init__(self, config: dict):
        self.config = config

    def snapshot(self) -> datetime:
        return datetime.now().replace(second=0, microsecond=0)

    def _run(self, conn, key: str, param: Any) -> list[dict]:
        sql = load_query(key)
        cur = conn.cursor()
        cur.execute(sql, [param] * placeholder_count(sql))
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def fetch_all(self, patient_id: str, include_documents: bool = False) -> dict[str, list[dict]]:
        import pyodbc  # optional dependency, see requirements-aria.txt

        db = self.config["database"]
        conn = pyodbc.connect(_connection_string(db), autocommit=True, readonly=True,
                              timeout=int(db.get("query_timeout_seconds", 60)))
        try:
            found = self._run(conn, "resolve_patient", patient_id)
            if len(found) != 1:
                raise LookupError(f"patient identifier resolved to {len(found)} records")
            key = found[0]["DimPatientID"]
            out = {k: self._run(conn, k, key) for k in PATIENT_QUERIES}
            out["photo"] = None
            if self.config["output"].get("photo") == "aria":
                pic = self._run(conn, "photo", key)
                out["photo"] = bytes(pic[0]["Picture"]) if pic else None
        finally:
            conn.close()
        out["patient_key"] = patient_id
        out["local_items"] = self._local_items()
        out["document_index"] = self._documents(patient_id) if include_documents else []
        return out

    def _local_items(self) -> list[dict]:
        path = self.config.get("additional_information", {}).get("local_items_file")
        if not path:
            return []
        p = Path(path)
        if not p.is_absolute():
            p = Path(self.config.get("_base_dir", ".")) / p
        return json.loads(p.read_text(encoding="utf-8"))

    def _documents(self, patient_id: str) -> list[dict]:
        import pyodbc

        db = self.config.get("document_database", {})
        if not db.get("enabled"):
            return []
        conn = pyodbc.connect(_connection_string(db), autocommit=True, readonly=True)
        try:
            return self._run(conn, "document_index", patient_id)
        finally:
            conn.close()
