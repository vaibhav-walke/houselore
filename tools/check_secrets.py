#!/usr/bin/env python3
"""Fail if anything that looks like a secret is about to be committed.

Runs as the git pre-commit hook and can be run by hand:
    python3 -I tools/check_secrets.py            # scan staged files
    python3 -I tools/check_secrets.py --all      # scan every tracked + untracked file
"""
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_VALUE = re.compile(r"^[\"']?(\{FRIGATE_[A-Z_]+\}|!secret\b.*|REDACTED.*|\{\{.*\}\}|null|~|)[\"']?$")

PATTERNS = [
    ("URL with credentials", re.compile(r"[a-z][a-z0-9+.-]*://(?!\{)[^\s/:@'\"]+:(?!\{)[^\s/@'\"]+@", re.I)),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")),
    ("JWT / long-lived token", re.compile(r"\beyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}")),
    ("AWS key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
]
KEY_VALUE = re.compile(r"""^\s*["']?(password|passwd|pass|token|access_token|api_key|apikey|secret|client_secret|local_key|localkey|encryption_key|webhook_id|psk)["']?\s*[:=]\s*(.+?)\s*,?$""", re.I)
FORBIDDEN_PATHS = re.compile(r"(^|/)(secrets\.yaml|\.storage/|.*\.db$|.*\.tar$|.*\.pem$|id_rsa|id_ed25519)")


def files(all_files: bool):
    if all_files:
        out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], capture_output=True, text=True, check=True).stdout
    else:
        out = subprocess.run(["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"], capture_output=True, text=True, check=True).stdout
    return [f for f in out.splitlines() if f]


def main():
    problems = []
    for f in files("--all" in sys.argv):
        if FORBIDDEN_PATHS.search(f):
            problems.append(f"{f}: file type must never be committed")
            continue
        p = Path(f)
        if not p.is_file():
            continue
        try:
            text = p.read_text(errors="ignore")
        except OSError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for name, rx in PATTERNS:
                if rx.search(line):
                    problems.append(f"{f}:{n}: {name}")
            m = KEY_VALUE.match(line)
            if m:
                val = m.group(2).strip().strip(",")
                if val and not ALLOWED_VALUE.match(val):
                    problems.append(f"{f}:{n}: value for '{m.group(1)}'")
    if problems:
        print("Possible secrets found (values not shown):")
        for p in problems:
            print("  -", p)
        print("Remove them (or replace with a placeholder) before committing.")
        sys.exit(1)
    print("No secrets found.")


if __name__ == "__main__":
    main()
