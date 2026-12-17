---
name: custom-dsa-structures
description: Design, implement and verify the project's own C++ Dynamic Array, Hash Table, Max Heap and selected Union-Find under templates/ without silently using STL structures.
---

# Custom DSA Structures Skill

1. Read root `AGENTS.md` and `docs/DSA_DESIGN.md`.
2. Verify the user's approved standard-library boundary in `docs/DECISIONS.md`; if ambiguous, stop and ask.
3. Define invariants, API, ownership, errors and complexity before coding.
4. Implement genuine custom structures under root `templates/`; never wrap `std::vector`, `std::unordered_map`, `std::priority_queue`, `std::sort` or equivalent to claim custom implementation.
5. Test empty/singleton/boundary, resize, collision, duplicate, copy/move, ties and stress behavior as relevant.
6. Report measured test output and update docs.
