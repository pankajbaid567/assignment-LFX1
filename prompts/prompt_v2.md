# Prompt V2 — Signal-Word-Guided Extraction with Schema

## Objective

Reduce false positives by restricting extraction to parameters flagged by specific signal words, and enforce a consistent YAML output schema.

## Prompt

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

## Weaknesses

1. **Constraint-as-parameter error**: The model sometimes extracted constraints as separate parameters. For example, "shall be uniform throughout the system" was extracted as a separate boolean parameter `cache_block_uniformity` instead of being attached as a constraint on `cache_block_size`.
2. **Residual hallucination in descriptions**: The model sometimes elaborated descriptions using outside knowledge (e.g., adding "such as direct-mapped or set-associative" to the description of `cache_organization`), even though these terms do not appear in the supplied text.
3. **Snippet 2 false positives**: The model still extracted `csr_address_width` and `csr_count` from Snippet 2, treating fixed ISA definitions as parameters despite the instruction to extract only implementation-defined values.

## Improvements Needed

- Add explicit instruction: constraints on a parameter should be listed under that parameter's `constraints` field, not as separate parameter entries.
- Add stronger anti-hallucination rule: descriptions must use only language from the supplied text.
- Add explicit instruction to return `[]` for snippets containing no implementation-variable parameters, and explain what does NOT qualify.
- Add an `evidence` field requiring a verbatim quote from the text.
