# Custom DSA Template Instructions

- All project-owned DSA structures belong under repository-root `templates/`.
- Required structures: Dynamic Array, Hash Table/bucket storage, Max Heap and Union-Find.
- Implement genuine structures; never wrap `std::vector`, `std::unordered_map`, `std::priority_queue`, `std::sort` or equivalent.
- Read `docs/DSA_DESIGN.md`; API, ownership, error policy, growth/collision behavior and complexity must be approved before implementation.
- Follow the exact approved C++ facility allowlist in D-029 and `docs/DSA_DESIGN.md`. Unlisted standard-library and C file/memory APIs require separate approval before use.
- Document invariants and test empty/singleton/boundary, resizing, collisions, duplicates, transitivity, ownership and stress cases.
- Follow the root `AGENTS.md` C++ writing style: clear interfaces, explicit steps and loops, separate-line braces and readable control flow. Treat the user's sample as a style guide, not a correctness or API specification.
