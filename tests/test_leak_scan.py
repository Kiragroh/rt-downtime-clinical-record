import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_repository_contains_no_site_data():
    spec = importlib.util.spec_from_file_location("leak_scan", ROOT / "tools" / "leak_scan.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.scan() == []
