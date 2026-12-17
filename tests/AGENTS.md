# Test Agent Instructions

- Read root `AGENTS.md`, `docs/TEST_PLAN.md`, `docs/ACCEPTANCE_CRITERIA.md` and `docs/TRACEABILITY_MATRIX.md`.
- Preserve test IDs; add cases rather than silently renumbering.
- Synthetic fixtures must be deterministic and clearly distinguished from dataset-backed measurements.
- Test invalid dimensions/non-finite values, split leakage, exact comparison counts, custom DS invariants, LSH signatures, candidate dedup, heap ties, IPC framing/failure, API locality and Union-Find transitivity.
- Verify summary tables/charts can be regenerated from raw measurement records.
- Report exact commands, pass/fail/skip counts and evidence; skipped tests are not passed.
