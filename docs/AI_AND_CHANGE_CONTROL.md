# AI Use and Change Control

## AI assistance

- Record significant AI use in planning, explanations, code generation, debugging, test design, documentation or evaluation interpretation according to course policy.
- The student must understand and be able to explain every submitted code path and algorithm.
- Independently review AI-suggested algorithms, complexity, data-structure behavior and citations.
- Do not claim code was manually written if AI generated or materially modified it.

## Change control

A proposed scope/design/dependency change must include:

1. Requirement motivating the change.
2. Current in-scope solution and why it is insufficient.
3. Alternatives and trade-offs.
4. Impact on code, tests, evaluation and timeline.
5. Explicit user decision.

After approval, create a new decision ID and update all affected Markdown files. Never silently alter the problem definition.

## Experiment integrity

- No invented or hand-edited measurements.
- Preserve raw outputs and run manifests.
- Clearly label synthetic/unit-test data.
- Do not cherry-pick a single favorable query/configuration as the overall result.
- Explain any excluded query, failed run or outlier and preserve the exclusion rule.
