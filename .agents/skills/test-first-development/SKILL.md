---
name: test-first-development
description: Define, implement and report deterministic unit, integration, boundary and evaluation tests before claiming project stages complete.
---

# Test-First Development Skill

- Read `docs/TEST_PLAN.md` and `docs/ACCEPTANCE_CRITERIA.md`.
- Add tests before or with implementation.
- Prefer small deterministic fixtures with hand-checkable expected results.
- Test invalid dimensions, NaN/infinity, empty data, collisions, duplicates, ties and failure paths.
- Verify evaluation metric formulas and aggregate tables independently.
- Preserve test IDs; report exact commands, pass/fail/skip counts and blockers.
- No code inspection alone is proof that a feature works.
