"""Configuration loading with defaults and environment-variable expansion."""
from __future__ import annotations

import copy
import json
import os
import re
from pathlib import Path
from typing import Any

DEFAULTS: dict[str, Any] = {
    "database": {
        "driver": "", "server": "", "database": "", "trusted_connection": True,
        "read_only_intent": True, "encrypt": True, "query_timeout_seconds": 60,
    },
    "document_database": {"enabled": False},
    "output": {
        "directory": "output",
        "filename_pattern": "{patient_key}_downtime_record.pdf",
        "record_label": "Downtime clinical record",
        "footer_label": "BCM downtime record",
        "photo": "placeholder",          # placeholder | aria | none
        "photo_caption": "Photo placeholder",
        "font_path": "",
    },
    "display": {
        "date_format": "%d %b %Y",
        "datetime_format": "%d %b %Y %H:%M",
        "not_recorded": "Not recorded",
        "not_documented": "Not documented",
        "watermark": "",
    },
    "demographics": {"interpreter_flag_icons": []},
    "status_flags": [],
    "prescriptions": {"dose_unit_fallback": "cGy"},
    "workflow_milestones": [],
    "appointment_status": {
        "completed": ["Completed", "Manually Completed"],
        "open": ["Open", "In Progress", "In Progress (Manually Set)"],
    },
    "upcoming_appointments": {"max_rows": 6},
    "completed_treatments": {"max_rows": 10},
    "questionnaires": {"max_rows": 12, "show_unanswered": True},
    "journal": {"max_rows": 6, "max_characters_per_entry": 600, "include_superseded": True},
    "additional_information": {"local_items_file": ""},
    "document_appendix": {"enabled": False, "document_types": [], "max_rows": 20},
}

_ENV = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


def _expand(value: Any) -> Any:
    if isinstance(value, str):
        return _ENV.sub(lambda m: os.environ.get(m.group(1), ""), value)
    if isinstance(value, list):
        return [_expand(v) for v in value]
    if isinstance(value, dict):
        return {k: _expand(v) for k, v in value.items()}
    return value


def _merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load_config(path: str | Path | None) -> dict:
    """Load a YAML or JSON configuration file and merge it with the defaults."""
    data: dict = {}
    if path:
        p = Path(path)
        text = p.read_text(encoding="utf-8")
        if p.suffix.lower() in {".yaml", ".yml"}:
            import yaml  # PyYAML
            data = yaml.safe_load(text) or {}
        else:
            data = json.loads(text)
        data["_base_dir"] = str(p.resolve().parent)
    cfg = _merge(DEFAULTS, data)
    return _expand(cfg)
