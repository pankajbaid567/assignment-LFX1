# Final Prompt — Production Quality

## Objective

Produce a reliable, hallucination-free extraction of implementation-variable architectural parameters from RISC-V specification snippets. This prompt combines signal-word guidance, strict anti-hallucination rules, schema enforcement, and explicit handling of edge cases (empty results, constraints vs. parameters).

## Prompt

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

## Key Design Decisions

### Why "implementation-variable" instead of "all parameters"

The challenge explicitly lists signal words associated with implementation choices: "implementation defined," "implementation specific," "optional," "may," "might," "should." The extraction scope must match what the challenge asks for, not what would be technically interesting.

### Why constraints are not separate parameters

A constraint like "shall be uniform throughout the system" restricts the value of `cache_block_size` — it does not introduce a new implementation choice. Extracting it as a separate parameter would inflate the parameter count with entries that represent mandatory requirements, not design freedoms.

### Why empty results are explicitly allowed

Forcing extraction from every snippet causes hallucination. When a snippet contains only fixed architectural definitions (as in §2.1), the correct output is an empty list. The prompt must explicitly allow this to prevent the model from inventing parameters to fill the output.

### Why evidence is mandatory

Requiring a verbatim quote for every parameter creates a traceability link to the source text. If the model cannot quote supporting text, the parameter should not be extracted. This is the single most effective anti-hallucination measure.
