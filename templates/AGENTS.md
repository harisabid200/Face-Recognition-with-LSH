# Custom DSA Template Instructions

- All project-owned DSA structures belong under repository-root `templates/`.
- Required structures: Dynamic Array, Hash Table/bucket storage, Max Heap and Union-Find.
- Implement genuine structures; never wrap `std::vector`, `std::unordered_map`, `std::priority_queue`, `std::sort` or equivalent.
- Read `docs/DSA_DESIGN.md`; API, ownership, error policy, growth/collision behavior and complexity must be approved before implementation.
- Do not assume all standard-library utilities are banned or allowed; follow the explicit allowlist in `docs/DECISIONS.md` once approved.
- Document invariants and test empty/singleton/boundary, resizing, collisions, duplicates, transitivity, ownership and stress cases.
