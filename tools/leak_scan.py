"""Scan the repository for material that must not be published.

Checks every text file for site or institution names, internal host names, UNC and
drive paths, IP addresses, e-mail addresses outside example domains, credentials,
connection strings with passwords and real-looking patient identifiers.
Exit code 1 if anything is found. Extend BLOCKLIST with names from your own site
before publishing an adapted copy.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "output"}
TEXT_SUFFIXES = {".py", ".sql", ".md", ".yaml", ".yml", ".json", ".txt", ".cff", ".toml", ".cfg", ".ini", ""}

# Generic institution keywords. Site-specific names (your hospital, city, servers, staff)
# belong in a local file, one regular expression per line, so that the list itself is
# never published.
BLOCKLIST = [r"universit\w*s?klinik\w*", r"uniklinik\w*", r"\bklinikum\b", r"\bhospital of\b"]
# Keep the local list OUTSIDE the repository (web uploads ignore .gitignore) and point to it
# with the environment variable LEAK_SCAN_BLOCKLIST; tools/blocklist.local.txt also works.
import os
LOCAL_BLOCKLIST = Path(os.environ.get("LEAK_SCAN_BLOCKLIST", ROOT / "tools" / "blocklist.local.txt"))
if LOCAL_BLOCKLIST.exists():
    BLOCKLIST += [l.strip() for l in LOCAL_BLOCKLIST.read_text(encoding="utf-8").splitlines()
                  if l.strip() and not l.startswith("#")]

PATTERNS = {
    "UNC path": r"\\\\[A-Za-z0-9_.-]+\\[A-Za-z0-9_$.-]+",
    "drive path": r"(?<![A-Za-z])[A-Za-z]:\\(?:Users|Shares|Archiv|Data)\\",
    "IPv4 address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "password assignment": r"(?i)\b(pwd|password|passwd|secret|token|api[_-]?key)\s*[=:]\s*['\"]?[^\s'\"$<{]{3,}",
    "user id in connection string": r"(?i)\bUID\s*=\s*[^;\s{$]+",
    "internal host name": r"(?i)\b[a-z0-9-]+\.(?:local|intern|internal|corp|lan)\b",
    "e-mail outside example domains": r"[A-Za-z0-9._%+-]+@(?!example\.(?:invalid|org|com)\b)[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "7-10 digit patient-like number": r"(?<![\w.:/-])\d{7,10}(?![\w.-])",
}
ALLOW_NUMBERS = {"20260728", "00000000"}  # synthetic date key in the fixture; empty-date sentinel
ALLOW_HOSTS = {"config.local", "blocklist.local"}  # git-ignored file names, not hosts


def scan() -> list[str]:
    findings = []
    for path in sorted(ROOT.rglob("*")):
        if path.is_dir() or any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES or path.name in {"leak_scan.py", "blocklist.local.txt"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(ROOT)
        for word in BLOCKLIST:
            for m in re.finditer(word, text, re.I):
                findings.append(f"{rel}: blocked word {m.group(0)!r}")
        for name, rx in PATTERNS.items():
            for m in re.finditer(rx, text):
                if name.startswith("7-10") and m.group(0) in ALLOW_NUMBERS:
                    continue
                if name == "internal host name" and m.group(0).lower() in ALLOW_HOSTS:
                    continue
                findings.append(f"{rel}: {name}: {m.group(0)!r}")
    return findings


if __name__ == "__main__":
    found = scan()
    for f in found:
        print(f)
    print(f"{len(found)} finding(s)")
    sys.exit(1 if found else 0)
