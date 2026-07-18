# Prompt Engineering Documentation

## Overview

This document records the iterative development of a structured extraction prompt for identifying implementation-variable architectural parameters from RISC-V specification text. Three prompt iterations are described, each addressing specific failure modes observed in the previous version.

---

## Prompt V1 — Naive Baseline

### Objective

Establish a baseline to understand how the model behaves with minimal guidance.

### Prompt

```text
Extract architectural parameters from the following RISC-V specification text.
Return them as YAML.

[Snippet text]
```

### Observed Failures

1. **Over-extraction**: The model treated every technical fact as a parameter. Fixed constants such as "12-bit encoding space" and "4,096 CSRs" were extracted alongside genuinely implementation-specific values.
2. **Hallucinated values**: The model assigned concrete values not present in the text (e.g., "cache block size is typically 64 bytes"), drawing on general CPU knowledge.
3. **No output consistency**: YAML structure varied between runs — different field names, missing fields, inconsistent nesting.
4. **No implementation/fixed distinction**: The model made no distinction between values that an implementer chooses and values that the ISA mandates.

### Root Cause

Without a definition of "parameter," the model defaults to extracting all technical facts. Without a schema, the output is unstructured. Without anti-hallucination rules, the model fills gaps with training data.

---

## Prompt V2 — Signal-Word-Guided Extraction

### Objective

Reduce false positives by restricting extraction to parameters flagged by specific signal words, and enforce a consistent YAML output schema.

### Prompt

```text
You are a RISC-V specification analyst.

Extract ONLY implementation-defined or configurable architectural parameters
from the following specification snippet.

Look for phrases including:
  - "implementation-specific"
  - "implementation-defined"
  - "optional" / "optionally"
  - "may" / "might"
  - "should"

For each parameter, return YAML with the following fields:
  - name: snake_case identifier
  - description: what the parameter represents
  - type: integer, string, boolean, enum, or bitfield
  - constraints: restrictions stated in the text
  - signal_phrase: the exact words that indicate this is a parameter

If no implementation-variable parameters exist in the snippet,
return an empty list: []

Do NOT extract fixed architectural constants.
Do NOT invent values not stated in the text.

[Snippet text]
```

### Improvements Over V1

- Signal words restrict extraction scope, significantly reducing false positives.
- YAML schema enforces consistent output.
- The model correctly identifies `cache_block_size`, `cache_capacity`, and `cache_organization` as implementation-specific.
- The `signal_phrase` field forces the model to cite its reasoning.

### Observed Failures

1. **Constraints extracted as separate parameters**: "Shall be uniform throughout the system" was extracted as a boolean parameter `cache_block_uniformity` rather than listed as a constraint on `cache_block_size`.
2. **Residual hallucination in descriptions**: Descriptions included terms not in the supplied text (e.g., "such as direct-mapped or set-associative" appended to the description of `cache_organization`).
3. **Snippet 2 false positives**: The model still extracted `csr_address_width` from Snippet 2, despite the instruction to extract only implementation-defined values. The model treated "12-bit encoding space" as a parameter rather than a fixed constant.

### Root Cause

- No explicit rule distinguishing constraints from parameters.
- No rule restricting description language to the supplied text.
- The negative instruction ("Do NOT extract fixed constants") was insufficient without a positive definition of what DOES qualify.
- No `evidence` field to force verbatim source anchoring.

---

## Final Prompt — Production Quality

### Objective

Produce a reliable, hallucination-free extraction by combining all lessons learned: strict scope definition, constraint-handling rules, mandatory verbatim evidence, and explicit permission for empty results.

### Prompt

```text
ROLE:
You are a RISC-V ISA specification analyst performing structured information
extraction. You must extract ONLY implementation-variable architectural
parameters from the provided specification text.

DEFINITION:
An "implementation-variable architectural parameter" is a design choice that
the specification leaves to the implementer. It is NOT a fixed constant
defined by the ISA.

SIGNAL WORDS:
Extract a parameter ONLY if the text uses one of the following phrases to
describe it:
  - "implementation-specific"
  - "implementation-defined"
  - "implementation dependent"
  - "optional" / "optionally"
  - "may" / "might"
  - "should"

DO NOT EXTRACT:
  - Fixed architectural constants (e.g., bit widths, encoding definitions)
  - Mandatory ISA definitions
  - Descriptive or explanatory information
  - Derived quantities (e.g., 2^12 = 4096)

CONSTRAINT HANDLING:
  - If the text states a restriction on an implementation-specific parameter,
    list that restriction under the parameter's "constraints" field.
  - Do NOT create a separate parameter entry for a constraint.
  - Example: "shall be uniform throughout the system" is a CONSTRAINT on
    cache_block_size, not a separate parameter.

OUTPUT SCHEMA:
Return valid YAML using exactly this schema:

  parameters:
    - name: <snake_case identifier>
      description: <1-2 sentences using ONLY language from the supplied text>
      spec_section: <section number, e.g., "19.3.1">
      type: <integer | string | boolean | enum | bitfield>
      constraints:
        - "<constraint from text>"
      signal_phrase: "<exact phrase from the text that signals this parameter>"
      evidence: "<verbatim quote from the text supporting extraction>"

RULES:
1. Use ONLY information from the supplied text. Do NOT use outside knowledge.
2. Do NOT invent concrete values, defaults, ranges, or examples.
3. Do NOT elaborate descriptions beyond what the text states.
4. Every parameter must include a verbatim evidence quote.
5. If a snippet contains NO implementation-variable parameters, return:
     parameters: []
6. Each independently variable implementation choice must be a separate entry.
7. Prefer precision over recall. When uncertain, omit rather than invent.

INPUT:
Extract parameters from the following RISC-V specification snippets:

--- SNIPPET 1: Privileged Spec 19.3.1 ---
[snippet text]

--- SNIPPET 2: Privileged Spec 2.1 ---
[snippet text]
```

### Changes from V2 and Rationale

| Change | Rationale |
|--------|-----------|
| Added `DEFINITION` section | Explicitly defines what qualifies as an extractable parameter, addressing V2's false positives from Snippet 2. |
| Added `CONSTRAINT HANDLING` section | Directly addresses V2's failure of extracting constraints as separate parameters. |
| Added `evidence` field | Forces verbatim source anchoring, making unjustified extractions immediately visible. |
| Added `DO NOT EXTRACT` list | Strengthens the negative scope with specific examples of what to exclude. |
| Added Rule 3 (no elaboration) | Directly addresses V2's hallucinated description content. |
| Added Rule 7 (precision over recall) | Explicitly prioritizes correctness over completeness. |
| Allowed `parameters: []` | Prevents forced extraction from snippets with no implementation-variable content. |
| Added `ROLE` framing | Sets the model's operational context as a structured extraction task, not creative analysis. |

### Results

The final prompt produces:
- **3 parameters** from Snippet 1 (§19.3.1): `cache_block_size`, `cache_capacity`, `cache_organization`
- **0 parameters** from Snippet 2 (§2.1): all items are fixed ISA definitions, not implementation choices

All three extracted parameters:
- Are directly flagged by the signal phrase "implementation-specific" in the source text
- Include verbatim evidence quotes
- Include constraints stated in the text (not inferred from outside knowledge)
- Use descriptions derived only from the supplied text

---

## Revision B — Full-Section Scale Test

### Motivation

The final prompt was tuned on two short snippets. To test whether it holds up at realistic scale, it was applied to the **complete §2.1 section prose** from the docs.riscv.org page linked by the challenge snippet (`snippets/snippet_2_1_full.txt`, ~1,700 words spanning §2.1–§2.1.7). This text is parameter-rich — it defines WPRI/WLRL/WARL field behavior, UNSPECIFIED values, and multiple "implementations may/might/should" clauses — making it both a scale test and a **positive control** for the empty result on the challenge excerpt.

### Observed Failures of the Final Prompt at Scale

1. **Closed keyword list caps recall.** Genuine implementation freedoms in the full text are signaled by phrasings outside the list: *"permitted but not required"* (WLRL exception), *"can return arbitrary bit patterns"* / *"can return any legal value"* (WLRL/WARL reads after illegal writes), *"UNSPECIFIED"* (field modulation), *"not all registers are required"* (CSR subsetting), *"need only implement enough state bits"*. The final prompt missed all of them.
2. **Keyword gate has no subject test.** WPRI's *"Software should ignore the values read from these fields"* contains "should" and passes the gate — but it constrains **software**, not the implementation. The final prompt extracted it as a false positive.
3. **Granularity explosion.** WARL/WLRL freedoms recur for every such field. Without guidance the model wavered between one entry per register (explosion) and losing the recurrence entirely.

### Changes in Revision B

| Change | Failure addressed |
|--------|-------------------|
| Flat keyword list → three **signal tiers** (explicit / modal / implicit) | Failure 1 — recall on non-listed phrasings; tiers grade confidence instead of forcing include/omit |
| **SUBJECT RULE**: who holds the freedom? Software-directed "should" is guidance, not a parameter | Failure 2 — the WPRI false-positive class |
| `scope` field (`global` / `per-cache` / `per-csr` / `per-field`) | Failure 3 — recurring per-field choices become ONE entry |
| `confidence` field (`high` / `medium`) tied to tier | Weakly-signaled latitude ("typically raises…") reported instead of silently dropped |
| `source_file` field + machine-checked quotes | Evidence quotes now verified by `tools/validate.py` — the anti-hallucination rule became enforceable instead of aspirational |
| Conditional-mandate exclusion | "implementations that do not furnish these fields **must** make them read-only zero" is a fixed mandate, not freedom |
| Rule 7: post-extraction re-scan | Recovers signals skimmed past on the first pass |

Full prompt text: [prompts/final_prompt_rev_b.md](prompts/final_prompt_rev_b.md).

### Results

- **§19.3.1**: unchanged — same 3 parameters (backward compatible).
- **§2.1 challenge excerpt**: unchanged — still `parameters: []`.
- **§2.1 full section**: **13 parameters** (7 high, 6 medium confidence), plus 7 documented rejected candidates. See `results.yaml`.

Every evidence quote in `results.yaml` is verified verbatim against its source file by `tools/validate.py` (16/16 pass). This closes the loop on the final prompt's key insight: *requiring* a verbatim quote deters hallucination, but *mechanically checking* the quote catches it.
