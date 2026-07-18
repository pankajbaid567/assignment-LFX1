# Prompt V1 — Naive Extraction

## Objective

Establish a baseline by using a minimal prompt to understand how the model behaves without guidance.

## Prompt

```text
Extract architectural parameters from the following RISC-V specification text.
Return them as YAML.

[Snippet text]
```

## Weaknesses

1. **No definition of "parameter"**: The model treated every technical fact as a parameter, including fixed ISA constants (e.g., "12-bit encoding space," "4,096 CSRs").
2. **No output schema**: The model produced inconsistent YAML structures across runs.
3. **Hallucinated values**: The model invented concrete values (e.g., "cache block size is typically 64 bytes") by drawing on general CPU knowledge rather than the supplied text.
4. **No distinction between implementation-variable and fixed**: Architectural constants and implementation choices were conflated.

## Improvements Needed

- Define what constitutes an extractable parameter.
- Provide explicit signal words to guide extraction.
- Enforce a consistent output schema.
- Add anti-hallucination guardrails.
