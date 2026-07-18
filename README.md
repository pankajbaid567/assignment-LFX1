# AI-Assisted Extraction of Architectural Parameters from RISC-V Specifications

## LFX Mentorship Coding Challenge Submission

---

## Project Overview

This repository contains a submission for the LFX mentorship coding challenge on AI-assisted extraction of architectural parameters from RISC-V ISA specification text.

The task is to develop LLM prompts that identify **implementation-variable architectural parameters** from specification snippets — specifically, values that an implementer chooses rather than fixed constants mandated by the ISA. The challenge emphasizes parameters signaled by phrases such as "implementation-specific," "optional," and "may/might/should."

---

## Challenge Objective

> Develop prompts which extract the parameters from the snippets of text from the ISA Manual. Usually, usage of following words implies a parameter: "may/might/should," "optional/optionally" and "implementation defined" or "implementation specific".

Two specification snippets were provided:
- **§19.3.1** — Cache Management Operations (Privileged Spec)
- **§2.1** — CSR Address Space (Privileged Spec)

---

## Repository Structure

```
.
├── README.md                  # This file
├── report.md                  # Full engineering report (12 sections)
├── prompt.md                  # Prompt iteration documentation
├── results.yaml               # Extracted parameters in YAML (validated)
├── prompts/
│   ├── prompt_v1.md           # First prompt iteration
│   ├── prompt_v2.md           # Second prompt iteration
│   ├── final_prompt.md        # Production-quality final prompt
│   └── final_prompt_rev_b.md  # Revision B: full-section scale (signal tiers)
├── snippets/
│   ├── snippet_19_3_1.txt     # Source text: §19.3.1 (Cache/CMO)
│   ├── snippet_2_1.txt        # Source text: §2.1 excerpt (CSR Address Space)
│   └── snippet_2_1_full.txt   # Source text: §2.1 full section (linked page)
└── tools/
    ├── validate.py            # Mechanical check: every evidence quote is
    │                          #   verbatim in its source file; schema enums
    └── test_validate.py       # Negative test: tampered quotes are rejected
```

Verify the shipped results at any time:

```
python3 tools/validate.py       # 16 parameters, all quotes verbatim
python3 tools/test_validate.py  # proves a corrupted quote would fail
```

---

## LLM Details

| Field              | Phase 1 — challenge snippets      | Phase 2 — full-section scale test |
| ------------------ | --------------------------------- | --------------------------------- |
| Model              | Claude Opus 4.6 (Thinking)        | Fable 5 (`claude-fable-5`)        |
| Provider           | Anthropic                          | Anthropic                          |
| Context Length     | 200,000 tokens                     | 1,000,000 tokens                   |
| Interface          | Antigravity IDE                    | Claude Code CLI                    |
| Task Type          | Deterministic structured extraction | Deterministic structured extraction |

---

## Prompt Engineering Summary

The prompt was developed over **four iterations**, each addressing failure modes observed in the previous one:

| Version | Key Addition                        | Problem Solved                                        |
| ------- | ----------------------------------- | ----------------------------------------------------- |
| V1      | Baseline (no guidance)              | Established failure patterns                           |
| V2      | Signal words + YAML schema          | Reduced over-extraction; added source tracing          |
| Final   | Evidence field + constraint rules   | Eliminated hallucinations and false positives          |
| Rev B   | Signal tiers + subject rule + validator | Recall at full-section scale; software-vs-implementation "should"; machine-checked quotes |

The most impactful changes were:
1. **Defining "parameter" explicitly** — prevented extraction of fixed ISA constants.
2. **Requiring verbatim evidence** — eliminated hallucinated descriptions and values; Rev B makes this machine-checked (`tools/validate.py`).
3. **Allowing empty results** — prevented forced invention of parameters.
4. **Asking who holds the freedom** (Rev B) — a "should" aimed at software is guidance; a "should" aimed at implementations is a parameter.

Full prompt development history is in [prompt.md](prompt.md) and the [prompts/](prompts/) directory.

---

## Extraction Workflow

```
┌─────────────────┐
│ Specification    │
│ Snippet (Text)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Final Prompt     │  Signal-word gating, schema enforcement,
│ (Structured)     │  anti-hallucination rules, evidence requirement
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ LLM Processing   │  Claude Opus 4.6 (Thinking)
│ (Extraction)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Self-Review      │  5-question verification per parameter
│ (Validation)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ results.yaml     │  Validated YAML output
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ tools/validate.py│  Mechanical check: evidence quotes verbatim
│ (Verification)   │  in source files; schema enums; unique names
└─────────────────┘
```

---

## Summary of Extracted Parameters

### Snippet 1 — §19.3.1 (Cache Management Operations)

| Parameter            | Type    | Signal Phrase            | Key Constraints                                            |
| -------------------- | ------- | ------------------------ | ---------------------------------------------------------- |
| `cache_block_size`   | integer | "implementation-specific" | Power-of-two (NAPOT); naturally aligned; uniform system-wide |
| `cache_capacity`     | integer | "implementation-specific" | Discoverable by software                                    |
| `cache_organization` | string  | "implementation-specific" | Discoverable by software                                    |

**Evidence** (shared): *"The capacity and organization of a cache and the size of a cache block are both implementation-specific."*

### Snippet 2 — §2.1 (CSR Address Space, challenge excerpt)

**No implementation-variable parameters extracted.**

This excerpt contains only fixed ISA constants and encoding definitions. The full justification for the empty result is documented in [report.md](report.md), Section 8.2.

### Snippet 3 — §2.1 full section (positive control, Revision B)

The challenge excerpt links to the full §2.1 page on docs.riscv.org. Running Revision B on the complete section prose (§2.1–§2.1.7) extracts **13 parameters** (7 high / 6 medium confidence), including:

| Parameter | § | Signal |
| --------- | -- | ------ |
| `wlrl_illegal_write_exception` | 2.1.3.2 | "permitted but not required" |
| `warl_read_value_after_illegal_write` | 2.1.3.3 | "can return any legal value" |
| `csr_field_value_after_legal_set_change` | 2.1.4 | "UNSPECIFIED" |
| `csr_access_interception` | 2.1.1 | "might" |
| `implemented_csr_subset` | 2.1.2 | "not all registers are required" |

…plus 8 more (see [results.yaml](results.yaml)) and 7 documented rejected candidates. This acts as a **positive control**: the same pipeline that returns `[]` on the excerpt finds the section's genuine parameters, so the empty result reflects the excerpt's content, not a blind spot.

---

## Key Design Decisions

1. **Conservative extraction**: Only parameters explicitly flagged by signal words are extracted. Precision is prioritized over recall — with Revision B reporting weakly-signaled latitude at `confidence: medium` instead of dropping it silently.
2. **Constraints ≠ Parameters**: Restrictions such as "shall be uniform" are listed as constraints on existing parameters, not as separate entries.
3. **Empty results are valid**: When a snippet contains no implementation-variable parameters, returning an empty list is the correct output — and is backed by a positive control on the same section's full text.
4. **No outside knowledge**: All descriptions, constraints, and evidence come exclusively from the supplied specification text.
5. **Who holds the freedom**: A modal verb aimed at software ("Software should ignore…") is guidance, not a parameter; only implementation-held freedom is extracted.
6. **Trust, then verify**: Every evidence quote in `results.yaml` is mechanically checked against its source file by `tools/validate.py`.

---

## How to Read This Submission

1. Start with [results.yaml](results.yaml) for the extracted parameters.
2. Run `python3 tools/validate.py` to verify every evidence quote against the sources.
3. Read [report.md](report.md) for the full engineering analysis.
4. Review [prompt.md](prompt.md) for the prompt development process (V1 → V2 → Final → Rev B).
5. See [prompts/](prompts/) for individual prompt iteration files.
6. See [snippets/](snippets/) for the original specification text.
