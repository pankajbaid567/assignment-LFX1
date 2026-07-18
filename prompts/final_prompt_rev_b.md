# Final Prompt — Revision B (Full-Section Scale)

## Objective

Revision B extends the final prompt after applying it to the **complete §2.1 section text** (the page linked from the challenge snippet, `snippets/snippet_2_1_full.txt`) rather than only the 5-sentence challenge excerpt. The full section is parameter-rich, and running the final prompt's rules against it exposed two gaps:

1. **The keyword gate is too literal.** Genuine implementation-freedom sentences use phrasing outside the fixed list: *"permitted but not required"*, *"can return any/arbitrary…"*, *"UNSPECIFIED"*, *"not all registers are required"*, *"depends on"*, *"typically"*. A pure keyword filter misses all of these.
2. **The keyword gate has no subject test.** "should"/"may" also appear in sentences whose subject is **software** (e.g., WPRI: *"Software should ignore the values read from these fields"*). These are requirements on software, not implementation parameters, yet the keyword "should" would extract them.

Revision B replaces the flat keyword list with **semantic signal tiers plus a subject rule**, and adds `confidence` and `scope` fields so borderline items can be reported without polluting high-confidence results.

## Prompt

```text
ROLE:
You are a RISC-V ISA specification analyst performing structured information
extraction. You must extract ONLY implementation-variable architectural
parameters from the provided specification text.

DEFINITION:
An "implementation-variable architectural parameter" is a design choice that
the specification leaves to the implementer of the hardware (or execution
environment). It is NOT a fixed constant defined by the ISA, and NOT a
requirement placed on software.

SIGNAL TIERS:
Extract a parameter only if the text signals implementation freedom. Signals
are graded:

  Tier 1 — explicit (confidence: high):
    - "implementation-specific" / "implementation-defined" /
      "implementation dependent"
    - "permitted but not required"
    - "optional" / "optionally"
    - "UNSPECIFIED" (normative vocabulary: the value is an implementation
      choice within stated bounds)

  Tier 2 — modal, subject-gated (confidence: high):
    - "may" / "might" / "should" / "can"
    - ONLY when the grammatical subject is the implementation, the hardware,
      or an architectural unit's behavior (a CSR, a field, an access).

  Tier 3 — implicit variability (confidence: medium):
    - "not all ... are required"
    - "depends on ..."
    - "need only ..." (a mandated floor with freedom above it)
    - "typically" / "usually" describing hardware behavior
    - a stated discovery procedure implying the value varies
      (e.g., "the range of supported values can be determined by ...")

SUBJECT RULE (applies to every tier):
Ask: WHO holds the freedom? If the sentence constrains or advises SOFTWARE
("Software should ignore...", "Software should not write..."), it is NOT a
parameter — it is software guidance. Only freedoms held by the implementation
are parameters. A "should" directed at implementations IS a parameter
(a recommendation the implementation can deviate from), and the recommended
behavior goes in "constraints". If the variability is held by the standard's
per-CSR definitions rather than by the implementer (e.g., "Standard CSRs ...
may have side effects on writes" — the side effects are fixed by each CSR's
own specification), report it with confidence: medium.

DO NOT EXTRACT:
  - Fixed architectural constants (bit widths, encoding definitions)
  - Mandatory ISA definitions ("must", "shall", "will" with no alternative)
  - Requirements on software (see SUBJECT RULE)
  - Conditional mandates ("implementations that do X must do Y" — the mandate
    is fixed; extract only if choosing X is itself signaled as free)
  - Defaults that apply "unless otherwise specified" elsewhere
  - Derived quantities (e.g., 2^12 = 4096)
  - Specification drafting conventions ("is usually defined with the same
    name..." describes how the spec names things, not hardware freedom)

CONSTRAINT HANDLING:
  - Restrictions on a parameter go under its "constraints" field, never as
    separate entries.
  - A "should" attached to an implementation freedom (e.g., "...but the value
    returned should deterministically depend on...") is a constraint on that
    parameter, not a second parameter.

GRANULARITY:
  - One entry per independent implementation choice.
  - Choices that recur per CSR or per field (e.g., WARL field behavior) are
    ONE entry with scope "per-field" or "per-csr", not one entry per register.

OUTPUT SCHEMA:
Return valid YAML using exactly this schema:

  parameters:
    - name: <snake_case identifier>
      description: <1-2 sentences using ONLY language from the supplied text>
      spec_section: <section number, e.g., "2.1.3.2">
      source_file: <snippet filename the evidence quote must appear in>
      type: <integer | string | boolean | enum | bitfield | set | behavior>
      scope: <global | per-cache | per-csr | per-field>
      confidence: <high | medium>   # from the signal tier
      constraints:
        - "<constraint from text>"
      signal_phrase: "<exact phrase from the text that signals this parameter>"
      evidence: "<verbatim quote from the text supporting extraction>"

RULES:
1. Use ONLY information from the supplied text. Do NOT use outside knowledge.
2. Do NOT invent concrete values, defaults, ranges, or examples.
3. Do NOT elaborate descriptions beyond what the text states.
4. Every parameter must include a verbatim evidence quote; quotes are
   machine-checked against the source file, so copy them exactly.
5. If a snippet contains NO implementation-variable parameters, return:
     parameters: []
6. Prefer precision over recall at Tier 1-2; report Tier 3 items with
   confidence "medium" rather than omitting them silently.
7. After extraction, re-scan the text for the Tier 1/Tier 3 phrasings listed
   above and confirm none were missed.

INPUT:
Extract parameters from the following RISC-V specification text:

--- [snippet name and text] ---
```

## Changes from the Final Prompt and Rationale

| Change | Rationale |
|--------|-----------|
| Keyword list → three signal tiers | The full §2.1 text signals freedom with "permitted but not required", "UNSPECIFIED", "can return any…", "not all … are required" — none in the original list. A closed keyword list caps recall at whatever phrasings its author anticipated. |
| SUBJECT RULE | "Software should ignore the values read from these fields" (WPRI, §2.1.3.1) contains "should" and would pass the original keyword gate, but constrains software, not the implementation. The subject test removes this entire false-positive class. |
| `confidence` field | "typically raises an illegal-instruction exception" (§2.1.7) is real implementation latitude but weakly signaled. Tiering lets it be reported as medium instead of forcing an include/omit coin-flip. |
| `scope` field | WARL/WLRL behaviors repeat for every such field. Without a scope marker, the model either emits one entry per register (explosion) or loses the fact that the choice recurs. |
| `source_file` field + Rule 4 wording | Evidence quotes are now verified mechanically by `tools/validate.py`; the field tells the validator which file to check against. |
| Conditional-mandate exclusion | "implementations that do not furnish these fields must make them read-only zero" (WPRI) is a fixed mandate contingent on a choice made by future standard extensions, not by the implementer. |
| Rule 7 (re-scan pass) | Cheap self-check that recovers signals skimmed past on the first pass; costs nothing on short snippets. |

## Effect on the Original Challenge Snippets

Revision B is backward-compatible with the earlier results:

- **§19.3.1** — same 3 parameters (all Tier 1, "implementation-specific"), now with `scope`/`confidence` fields.
- **§2.1 challenge excerpt** (5 sentences) — still `parameters: []`. The excerpt contains no tiered signal; "by convention" describes a fixed allocation scheme.
- **§2.1 full section** — 13 parameters (7 high, 6 medium). See `results.yaml`. This acts as a **positive control**: it demonstrates the empty result on the excerpt reflects the excerpt's content, not a prompt that cannot find CSR-related parameters.
