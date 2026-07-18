#!/usr/bin/env python3
"""Mechanical validator for results.yaml.

Checks, for every extracted parameter:
  1. Required fields are present and non-empty.
  2. Enum fields (type, scope, confidence) hold allowed values.
  3. The `evidence` quote appears VERBATIM in the file named by `source_file`
     (whitespace-normalized: the YAML folds line breaks, the source wraps
     differently, so runs of whitespace compare equal).
  4. The `signal_phrase` appears (case-insensitively) inside the evidence
     quote or the source file.
  5. Parameter names are unique and snake_case.

Exit status 0 = all checks pass. Any failure prints the parameter and reason
and exits 1. Run from the repository root:

    python3 tools/validate.py
"""

import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # graceful fallback: minimal parse is not attempted
    sys.exit("PyYAML is required: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results.yaml"

REQUIRED_FIELDS = [
    "name", "description", "spec_section", "source_file",
    "type", "scope", "confidence", "constraints", "signal_phrase", "evidence",
]
ALLOWED_TYPE = {"integer", "string", "boolean", "enum", "bitfield", "set", "behavior"}
ALLOWED_SCOPE = {"global", "per-cache", "per-csr", "per-field"}
ALLOWED_CONFIDENCE = {"high", "medium"}
NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def squash(text: str) -> str:
    """Whitespace-normalize for verbatim comparison across line wrapping."""
    return re.sub(r"\s+", " ", text).strip()


def main() -> int:
    data = yaml.safe_load(RESULTS.read_text(encoding="utf-8"))
    params = data.get("parameters") or []
    failures = []
    seen_names = set()
    source_cache = {}

    for p in params:
        label = p.get("name", "<unnamed>")

        for field in REQUIRED_FIELDS:
            if field not in p:
                failures.append(f"{label}: missing field '{field}'")
            elif field != "constraints" and not str(p[field]).strip():
                failures.append(f"{label}: empty field '{field}'")

        name = p.get("name", "")
        if name in seen_names:
            failures.append(f"{label}: duplicate name")
        seen_names.add(name)
        if name and not NAME_RE.match(name):
            failures.append(f"{label}: name is not snake_case")

        if p.get("type") not in ALLOWED_TYPE:
            failures.append(f"{label}: type '{p.get('type')}' not in {sorted(ALLOWED_TYPE)}")
        if p.get("scope") not in ALLOWED_SCOPE:
            failures.append(f"{label}: scope '{p.get('scope')}' not in {sorted(ALLOWED_SCOPE)}")
        if p.get("confidence") not in ALLOWED_CONFIDENCE:
            failures.append(f"{label}: confidence '{p.get('confidence')}' not allowed")
        if not isinstance(p.get("constraints"), list):
            failures.append(f"{label}: constraints must be a list (use [] when none)")

        src_rel = p.get("source_file")
        if src_rel:
            src_path = ROOT / src_rel
            if src_path not in source_cache:
                try:
                    source_cache[src_path] = squash(src_path.read_text(encoding="utf-8"))
                except OSError as exc:
                    source_cache[src_path] = None
                    failures.append(f"{label}: cannot read source_file '{src_rel}': {exc}")
            source = source_cache[src_path]
            if source is not None:
                evidence = squash(str(p.get("evidence", "")))
                # The original challenge snippets quote with surrounding
                # quotation marks; strip a symmetric pair before comparing.
                evidence = evidence.strip('"')
                if evidence and evidence not in source:
                    failures.append(f"{label}: evidence quote NOT verbatim in {src_rel}")

                signal = str(p.get("signal_phrase", "")).lower()
                if signal and signal not in evidence.lower() and signal not in source.lower():
                    failures.append(f"{label}: signal_phrase '{signal}' not found in evidence or source")

    print(f"validate.py: {len(params)} parameters checked against {len(source_cache)} source file(s)")
    if failures:
        print(f"\n{len(failures)} FAILURE(S):")
        for f in failures:
            print(f"  ✗ {f}")
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
