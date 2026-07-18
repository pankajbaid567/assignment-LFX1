# AI-Assisted Extraction of Architectural Parameters from RISC-V Specifications

## Engineering Report

---

## 1. Introduction

This report documents the development of a structured prompt for extracting implementation-variable architectural parameters from RISC-V ISA specification text using a large language model. The work was conducted as part of an LFX (Linux Foundation) mentorship coding challenge.

The challenge requires:
1. Designing prompts that extract parameters from specification snippets, guided by signal words such as "implementation-specific," "optional," and "may/might/should."
2. Documenting the LLM used, the prompt development process, and how hallucinations were addressed.
3. Producing results formatted as YAML with fields for name, description, type, and constraints.

Two specification snippets were provided as input: one describing cache management operations (§19.3.1) and one describing CSR address space encoding (§2.1).

---

## 2. Problem Statement

RISC-V is a modular ISA where many architectural decisions are left to the implementer. The specification uses normative language to distinguish between mandatory requirements, recommended conventions, and implementation-specific choices.

The task is to build an LLM-based pipeline that:
- Reads a snippet of RISC-V specification text.
- Identifies architectural parameters that represent implementation choices (not fixed ISA constants).
- Outputs each parameter in a structured YAML format with supporting evidence from the text.

The key challenge is **precision**: the model must extract only what the text explicitly supports, without introducing outside RISC-V knowledge, inventing values, or conflating fixed constants with configurable parameters.

---

## 3. LLM Configuration

Two models were used across the project's phases:

| Field              | Phase 1 — challenge snippets                   | Phase 2 — full-section scale test              |
| ------------------ | ---------------------------------------------- | ---------------------------------------------- |
| Model Name         | Claude Opus 4.6 (Thinking)                     | Fable 5 (`claude-fable-5`)                     |
| Provider           | Anthropic                                       | Anthropic                                       |
| Context Length     | 200,000 tokens                                  | 1,000,000 tokens                                |
| Interface          | Antigravity IDE (agentic coding assistant)       | Claude Code CLI                                  |
| Temperature        | Default (deterministic extraction task)          | Default (deterministic extraction task)          |
| Prompt version     | V1 → V2 → Final                                 | Final → Revision B                               |

Using a second model for the scale test doubles as informal cross-model validation: the Revision B extraction reproduces the Final prompt's Phase 1 results exactly (3 parameters from §19.3.1, empty result on the §2.1 excerpt) before extending them.

### Model Selection Rationale

- **Extended Thinking**: The model reasons internally before producing output, which supports careful evaluation of whether a text fragment meets extraction criteria.
- **Instruction Following**: Strong adherence to structured output schemas and negative instructions ("do NOT extract...").
- **Source Fidelity**: The model demonstrates low hallucination rates when explicitly instructed to use only supplied text, which is critical for specification analysis.
- **Long context (Phase 2)**: Full specification sections plus the prompt fit comfortably, avoiding chunking artifacts at section boundaries.

---

## 4. Prompt Engineering Process

The prompt was developed iteratively over three versions, with each iteration addressing specific failure modes observed in the previous version. The development followed a structured cycle:

1. Run the prompt against both snippets.
2. Evaluate the output against the source text.
3. Identify failure categories (false positives, hallucinations, structural errors).
4. Modify the prompt to address each failure category.
5. Re-evaluate.

The guiding principle throughout was: **when uncertain, omit rather than invent.** This prioritizes precision over recall, which is appropriate for specification analysis where an incorrect extraction is more harmful than a missing one.

---

## 5. Prompt Iterations

### 5.1 Prompt V1 — Naive Baseline

**Prompt**: "Extract architectural parameters from the following RISC-V specification text. Return them as YAML."

**Failures observed**:

| Failure Category         | Example                                               |
| ----------------------- | ----------------------------------------------------- |
| Over-extraction         | "12-bit encoding space" extracted as a parameter       |
| Hallucinated values     | "Cache block size is typically 64 bytes"                |
| Inconsistent output     | Different YAML structures across runs                   |
| No implementation/fixed distinction | Fixed constants and implementation choices mixed |

**Root cause**: Without a definition of "parameter" or extraction criteria, the model defaulted to extracting all technical facts and filling gaps with training data.

### 5.2 Prompt V2 — Signal-Word-Guided Extraction

**Key additions**: Signal word list, YAML schema with `signal_phrase` field, instruction to return `[]` for snippets with no parameters, anti-hallucination rules.

**Improvements**: Correctly identified the three implementation-specific parameters from §19.3.1. Added source traceability via `signal_phrase`.

**Remaining failures**:

| Failure Category               | Example                                                   |
| ----------------------------- | --------------------------------------------------------- |
| Constraint-as-parameter       | "Shall be uniform" extracted as separate boolean parameter |
| Description hallucination     | "Such as direct-mapped or set-associative" added           |
| Snippet 2 false positives     | `csr_address_width` still extracted                        |

**Root cause**: No explicit constraint-handling rule; no restriction on description language; negative instruction alone was insufficient to prevent fixed-constant extraction.

### 5.3 Final Prompt — Production Quality

**Key additions**: Explicit `DEFINITION` of what qualifies as a parameter; `CONSTRAINT HANDLING` section; mandatory `evidence` field with verbatim quote; `DO NOT EXTRACT` list with specific examples; Rule 7 ("prefer precision over recall").

**Results**: 3 parameters from §19.3.1, 0 parameters from §2.1. Zero hallucinations. All outputs verified against source text.

The full prompt text is available in [final_prompt.md](prompts/final_prompt.md).

---

## 6. Hallucination Mitigation

### 6.1 Strategies

| Strategy                       | Mechanism                                                                                   |
| ------------------------------ | ------------------------------------------------------------------------------------------- |
| Mandatory evidence field       | Every parameter must include a verbatim quote. If the model cannot quote text, the parameter should not exist. |
| Signal-word gating             | Extraction is restricted to parameters flagged by specific normative phrases.                |
| Description language restriction | Descriptions must use only language from the supplied text. No elaboration or examples.     |
| Explicit empty-result permission | The prompt allows `parameters: []`, removing pressure to invent parameters.                |
| Constraint separation          | Constraints are attached to parameters, not extracted as independent entries.                |
| Precision-over-recall rule     | "When uncertain, omit rather than invent."                                                  |

### 6.2 Hallucinations Observed During Development

The following errors were observed during prompt iteration and corrected in subsequent versions:

| Hallucination                                      | Prompt Version | Correction Applied                                       |
| -------------------------------------------------- | -------------- | -------------------------------------------------------- |
| "Cache block size is typically 64 bytes"           | V1             | Added: "Do NOT invent concrete values"                   |
| "Such as direct-mapped or set-associative"         | V2             | Added: descriptions must use only text language           |
| `csr_address_width` extracted as parameter          | V2             | Added: explicit DEFINITION of extractable parameter      |
| `cache_block_uniformity` as separate parameter      | V2             | Added: CONSTRAINT HANDLING section                       |

### 6.3 Verification Method

For each parameter in the final output, the following checks were applied:

| Check                                            | Pass |
| ------------------------------------------------ | ---- |
| Is the parameter explicitly flagged by a signal word in the text? | ✔    |
| Does the evidence field contain a verbatim quote from the snippet? | ✔    |
| Does the description use only language from the snippet?           | ✔    |
| Are all constraints traceable to specific text in the snippet?     | ✔    |
| Is the parameter genuinely implementation-variable (not a fixed constant)? | ✔    |
| Is no outside RISC-V knowledge introduced?                         | ✔    |

---

## 7. Final Prompt

The complete final prompt is documented in [final_prompt.md](prompts/final_prompt.md) and [prompt.md](prompt.md).

The prompt's defining characteristics are:

1. **Strict scope**: Only parameters flagged by specified signal words are extracted.
2. **Source anchoring**: Every parameter requires a verbatim `evidence` quote.
3. **Constraint discipline**: Constraints on parameters are listed under the parameter, not as separate entries.
4. **Empty-result safety**: The prompt explicitly allows returning no parameters, preventing forced hallucination.
5. **Precision orientation**: The overriding instruction is to omit rather than invent.

---

## 8. Extraction Results

### 8.1 Snippet 1 — Privileged Specification §19.3.1

Three implementation-variable parameters were extracted. All three are flagged by the phrase "implementation-specific" in the source text.

| Parameter            | Type    | Signal Phrase            | Constraints from Text                                                                              |
| -------------------- | ------- | ------------------------ | -------------------------------------------------------------------------------------------------- |
| `cache_block_size`   | integer | "implementation-specific" | Power-of-two (NAPOT); naturally aligned; shall be uniform throughout the system; discoverable       |
| `cache_capacity`     | integer | "implementation-specific" | Discoverable by software via execution environment                                                  |
| `cache_organization` | string  | "implementation-specific" | Discoverable by software via execution environment                                                  |

**Evidence** (shared by all three parameters):

> "The capacity and organization of a cache and the size of a cache block are both implementation-specific."

**Additional constraints on `cache_block_size`**:

The text states two additional constraints on this parameter:
1. Cache blocks represent "a contiguous, naturally aligned power-of-two (or NAPOT) range of memory locations" — constraining the block size to be a power of two with natural alignment.
2. "In the initial set of CMO extensions, the size of a cache block shall be uniform throughout the system" — constraining the block size to be identical across all caches in a system.

These are mandatory requirements that restrict the implementer's choice of `cache_block_size`. They are listed as constraints on the parameter, not as separate parameters, because they do not represent independent implementation choices.

### 8.2 Snippet 2 — Privileged Specification §2.1

**No implementation-variable parameters were extracted.**

This snippet defines fixed architectural constants and a conventional encoding scheme:

| Item from Text                      | Classification          | Why Not a Parameter                                                           |
| ----------------------------------- | ----------------------- | ----------------------------------------------------------------------------- |
| "12-bit encoding space (csr[11:0])" | Fixed ISA constant      | The 12-bit width is mandated by the ISA. No implementation choice exists.      |
| "up to 4,096 CSRs"                  | Derived constant        | Follows directly from the 12-bit width (2^12 = 4096). Not variable.           |
| "By convention, the upper 4 bits…"  | Conventional encoding   | Describes a standard encoding scheme, not an implementation choice. "By convention" is not among the challenge's signal words. |
| "csr[11:10] indicate read/write…"   | Encoding definition     | Defines fixed bit semantics, not an implementation choice.                     |
| "csr[9:8] encode the lowest…"       | Encoding definition     | Defines fixed bit semantics, not an implementation choice.                     |

### 8.3 Note on "By Convention"

The phrase "by convention" in Snippet 2 merits discussion. It could be interpreted as indicating something that is not strictly mandatory, and therefore potentially an implementation choice. However:

1. The challenge's listed signal words are: "may/might/should," "optional/optionally," and "implementation defined/implementation specific." The phrase "by convention" does not appear in this list.
2. The text describes a fixed encoding scheme for the CSR address space. It does not describe a design choice that varies across implementations.
3. Extracting this as a parameter would conflate "an encoding standard that everyone follows" with "a value that an implementer chooses." These are fundamentally different.

The conservative decision is to not extract it. If the challenge intended "by convention" as a signal word, it would have been listed alongside the others.

### 8.4 Snippet 3 — Full §2.1 Section (Scale Test / Positive Control)

The challenge excerpt links to the full §2.1 page on docs.riscv.org. Applying the prompt to the complete section prose (`snippets/snippet_2_1_full.txt`, §2.1–§2.1.7) served two purposes:

1. **Scale test** — does the prompt survive contact with ~1,700 words of parameter-dense normative text?
2. **Positive control** — the empty result in §8.2 is only meaningful if the same pipeline finds parameters when they exist in the *same subject area*.

The Final prompt exhibited two new failure modes at this scale (closed keyword list missing "permitted but not required" / "UNSPECIFIED" / "not all … are required"; software-directed "should" passing the gate as a false positive). These drove **Revision B** (documented in [prompt.md](prompt.md) and [prompts/final_prompt_rev_b.md](prompts/final_prompt_rev_b.md)), which extracted **13 parameters** (7 high, 6 medium confidence):

| Parameter | §         | Tier signal                    | Confidence |
| --------- | --------- | ------------------------------ | :--------: |
| `privileged_architecture_feature_set` | 2.1 | "depends on" | medium |
| `additional_csrs` | 2.1 | "may" (implementation subject) | high |
| `csr_write_side_effects` | 2.1 | "may" (per-CSR definition) | medium |
| `csr_access_interception` | 2.1.1 | "might" | high |
| `machine_mode_debug_csr_access_behavior` | 2.1.1 | "should" (implementation subject) | high |
| `implemented_csr_subset` | 2.1.2 | "not all registers are required" | medium |
| `wlrl_illegal_write_exception` | 2.1.3.2 | "permitted but not required" | high |
| `wlrl_read_value_after_illegal_write` | 2.1.3.2 | "can" | high |
| `wlrl_state_bits` | 2.1.3.2 | "need only" | medium |
| `warl_field_supported_values` | 2.1.3.3 | discovery procedure | medium |
| `warl_read_value_after_illegal_write` | 2.1.3.3 | "can" | high |
| `csr_field_value_after_legal_set_change` | 2.1.4 | "UNSPECIFIED" | high |
| `rv64_high_half_csr_access_behavior` | 2.1.7 | "typically" | medium |

Notable classification calls:

- **WPRI (§2.1.3.1) yields no parameter.** Both "should" sentences constrain *software*; the implementation-side clause is a conditional **mandate** ("implementations that do not furnish these fields **must** make them read-only zero"). This section is the strongest justification for Revision B's SUBJECT RULE.
- **WARL/WLRL freedoms are `scope: per-field`** — one entry each, not one per register, per Revision B's granularity rule.
- **`csr_write_side_effects` is medium**, not high: the "may" grants variability to each CSR's own standard definition rather than directly to the implementer.

The 7 rejected candidates and their reasons are recorded as comments at the end of `results.yaml` and in §9.3.

---

## 9. Validation Methodology

### 9.1 Self-Review Checklist

Every extracted parameter was subjected to the following five-question review:

| Question                                                        | cache_block_size | cache_capacity | cache_organization |
| --------------------------------------------------------------- | :--------------: | :------------: | :----------------: |
| Is this explicitly supported by the supplied text?               | Yes              | Yes            | Yes                |
| Could this have come from outside knowledge?                     | No               | No             | No                 |
| Would another reviewer reach the same conclusion?                | Yes              | Yes            | Yes                |
| Is this genuinely an implementation-variable parameter?          | Yes              | Yes            | Yes                |
| Does the evidence directly support this extraction?              | Yes              | Yes            | Yes                |

### 9.2 Rejected Parameter Candidates

The following were considered during extraction and explicitly rejected:

| Candidate                    | Source      | Reason for Rejection                                                              |
| ---------------------------- | ----------- | --------------------------------------------------------------------------------- |
| `cache_block_uniformity`     | §19.3.1     | This is a constraint on `cache_block_size`, not a separate implementation choice. |
| `cache_block_alignment`      | §19.3.1     | "Naturally aligned" is a fixed requirement, not an implementation choice.          |
| `cache_discovery_mechanism`  | §19.3.1     | The text says a mechanism must exist, but does not flag the mechanism choice with any signal word. |
| `csr_address_width`          | §2.1        | Fixed ISA constant (12 bits). Not an implementation choice.                        |
| `max_csr_count`              | §2.1        | Derived from the fixed 12-bit width. Not an implementation choice.                 |
| `csr_rw_encoding`            | §2.1        | Fixed encoding definition. Not an implementation choice.                           |
| `csr_privilege_encoding`     | §2.1        | Fixed encoding definition. Not an implementation choice.                           |

### 9.3 Rejected Candidates — Full §2.1 Section (Revision B)

| Candidate                        | Source     | Reason for Rejection                                                                                     |
| -------------------------------- | ---------- | --------------------------------------------------------------------------------------------------------- |
| `wpri_software_read_behavior`    | §2.1.3.1   | SUBJECT RULE: "Software should ignore…" constrains software, not the implementation.                       |
| `wpri_unfurnished_field_value`   | §2.1.3.1   | Conditional mandate: unfurnished fields "**must** make them read-only zero" — the required value is fixed.  |
| `implicit_csr_read_value`        | §2.1.5     | Mandated to equal an explicit read; "unless otherwise specified" defers to other spec text, not implementers. |
| `csr_width_modulation_algorithm` | §2.1.6     | The conversion algorithm is fully specified; no freedom remains.                                            |
| `high_half_csr_naming`           | §2.1.7     | "…is **usually** defined with the same name" is a spec drafting convention, not hardware freedom.           |
| `read_only_bits_in_rw_csrs`      | §2.1.1     | Folded into WARL/WLRL field definitions; the "writes ignored" behavior itself is mandated.                  |
| `csr_trap_exception_type`        | §2.1.1     | Illegal- vs virtual-instruction exception is determined by Trap Cause Codes rules, not implementer choice.  |

### 9.4 Mechanical Validation — tools/validate.py

Self-review checklists (§9.1) depend on reviewer diligence. Revision B makes the core anti-hallucination invariant machine-checkable: `tools/validate.py` re-verifies the shipped `results.yaml` on every run.

Checks per parameter:

1. All schema fields present and non-empty (`constraints` may be `[]`).
2. Enum fields hold allowed values (`type`, `scope`, `confidence`).
3. **The `evidence` quote appears verbatim in its `source_file`** (whitespace-normalized to tolerate YAML line folding — no other edits tolerated).
4. The `signal_phrase` occurs in the evidence or source.
5. Parameter names are unique snake_case.

Result: **16/16 parameters pass** against 2 source files. A companion negative test (`tools/test_validate.py`) corrupts a quote ("Zicsr" → "Zifence") and asserts the tampered version is no longer found in the source — the near-miss-paraphrase failure mode observed in V1/V2 hallucinations.

```
$ python3 tools/validate.py
validate.py: 16 parameters checked against 2 source file(s)
All checks passed.
```

---

## 10. Discussion

### 10.1 Precision vs. Recall Trade-off

This extraction prioritizes precision over recall. A conservative approach was chosen because:

- The challenge emphasizes extraction of parameters indicated by specific signal words, not exhaustive architectural analysis.
- In specification analysis, a false positive (inventing a parameter that doesn't exist) is more damaging than a false negative (missing a borderline parameter).
- LLMs are prone to over-extraction when given broad extraction criteria, making precision-focused prompts essential.

### 10.2 Prompt Design as the Primary Tool

The most impactful improvements came from prompt modifications, not from model selection or post-processing. Specifically:

1. **Defining "parameter" explicitly** was the single most effective change for reducing false positives from Snippet 2.
2. **Requiring verbatim evidence** was the single most effective change for reducing hallucination.
3. **Allowing empty results** was the single most effective change for preventing forced invention.

These three changes together eliminated all hallucinations observed in V1 and V2.

### 10.3 The "By Convention" Edge Case

The most interesting analytical challenge was the phrase "by convention" in Snippet 2. It is reasonable to argue that a convention is not mandatory and therefore represents a latent implementation choice. However, the challenge's own signal word list does not include "by convention," and extracting it would require treating a fixed encoding scheme as a variable parameter. The conservative choice is to document the reasoning and not extract.

---

## 11. Limitations

1. **Three text units only**: The methodology was developed on the two challenge snippets and stress-tested on one full section (§2.1). Reliability across other chapters of the RISC-V specification — especially those dominated by tables or pseudocode — has not been evaluated.

2. **Limited cross-model validation**: Two models were used (Opus 4.6 for the challenge snippets, Fable 5 for the full-section pass), and the second reproduced the first's results before extending them. Systematic same-prompt/multi-model comparison remains future work.

3. **Semi-automated pipeline**: Extraction is interactive, but verification is now mechanical — `tools/validate.py` re-checks every shipped evidence quote against its source file. A fully scripted extract→validate loop (LLM API → YAML → validator gate) is the natural next step.

4. **Signal taxonomy is still open**: Revision B's three tiers cover the phrasings found in the tested text ("permitted but not required", "UNSPECIFIED", "need only", "not all … are required", discovery procedures), but other sections may use further patterns. The tier structure makes additions cheap; discovering them still requires reading failures.

5. **Single-snippet scope**: Each text unit is processed in isolation. Cross-references (e.g., §2.1.6 deferring to the mstatus chapter) are noted in constraints but not resolved. Table-only content (Tables 1-8) is deliberately out of scope for prose extraction.

6. **Tables carry parameters too**: "not all registers are required on all implementations" implies each CSR listing row is a presence/absence parameter. Revision B collapses this into one `implemented_csr_subset` parameter rather than enumerating ~300 per-CSR booleans; a production system would join the prose rule against the table rows.

---

## 12. Conclusion

This report documented the development of a structured extraction prompt for RISC-V architectural parameters, progressing through three iterations from a naive baseline to a production-quality prompt with zero observed hallucinations — then stress-testing that prompt on a full specification section and revising it (Revision B) to handle realistic scale.

### Summary of Results

| Text unit           | Section    | Prompt     | Parameters Extracted | Validation                  |
| ------------------- | ---------- | ---------- | -------------------- | --------------------------- |
| Challenge snippet 1 | §19.3.1    | Final      | 3                    | validate.py: quotes verbatim |
| Challenge snippet 2 | §2.1 (excerpt) | Final  | 0 (justified)        | n/a — empty result           |
| Full section        | §2.1–2.1.7 | Revision B | 13 (7 high, 6 medium) | validate.py: quotes verbatim |

### Key Findings

1. **Prompt engineering is the primary lever** for extraction quality. Schema enforcement, signal-word gating, mandatory evidence, and empty-result permission collectively eliminated all observed hallucinations.

2. **Conservative extraction is appropriate** for specification analysis. Every extracted parameter is directly supported by quoted source text. No outside knowledge was introduced.

3. **Not every snippet yields parameters.** The §2.1 excerpt contains only fixed ISA definitions; the full §2.1 section yields 13 parameters under the same pipeline. The pairing turns the empty result from an assertion into a controlled observation.

4. **Closed keyword lists cap recall.** At full-section scale, the highest-value signals were phrasings no keyword list anticipated: "permitted but not required", "UNSPECIFIED", "need only", "not all … are required". Semantic tiers with graded confidence recover them without sacrificing precision.

5. **Who holds the freedom matters as much as the signal word.** "Software should ignore…" and "Implementations should raise…" share a modal verb but differ in kind: only the latter is a parameter. The SUBJECT RULE is the cheapest high-yield filter added in any iteration.

6. **The mandatory `evidence` field is the strongest anti-hallucination measure — once it is machine-checked.** Requiring a quote deters invention; `tools/validate.py` verifying each quote verbatim against the source catches what deterrence misses.
