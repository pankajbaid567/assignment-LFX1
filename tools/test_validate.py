#!/usr/bin/env python3
"""Negative test for tools/validate.py.

Confirms the verbatim-quote check rejects a tampered evidence quote
(the V1/V2 hallucination failure mode: a near-miss paraphrase).
Run from the repository root:

    python3 tools/test_validate.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import ROOT, squash

import yaml


def test_tampered_quote_is_rejected():
    data = yaml.safe_load((ROOT / "results.yaml").read_text(encoding="utf-8"))
    by_name = {p["name"]: p for p in data["parameters"]}
    p = by_name["privileged_architecture_feature_set"]

    src = squash((ROOT / p["source_file"]).read_text(encoding="utf-8"))
    good = squash(p["evidence"]).strip('"')
    bad = good.replace("Zicsr", "Zifence")  # simulated hallucinated quote

    assert good in src, "sanity: genuine quote must be verbatim in source"
    assert bad not in src, "tampered quote must NOT be found in source"
    print("PASS: genuine quote accepted, tampered quote rejected")


if __name__ == "__main__":
    test_tampered_quote_is_rejected()
