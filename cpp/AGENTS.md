# C++ Agent Instructions

- Read root `AGENTS.md`, `docs/DSA_DESIGN.md`, `docs/ALGORITHMS.md` and `docs/COMPLEXITY.md` first.
- C++ owns all identification/search/clustering logic: custom data storage, random-hyperplane LSH, bucket lookup, candidate deduplication, cosine scoring, custom Max Heap, exact baseline and Union-Find grouping.
- Consume approved stable Face ID + 128-D embedding records independently of CelebA filenames/CSV columns. Person ID is optional evaluation metadata and must not influence search or predicted Union-Find groups. The selected project dataset remains CelebA.
- Implement required structures under root `templates/`; never use STL containers/algorithms as substitutes.
- The wider standard-library allowlist is still a blocking question. Do not use ambiguous facilities until approved.
- Keep the C++ engine independently buildable/testable without Python/FastAPI.
- For runtime, implement the approved persistent stdin/stdout process protocol only after framing/lifecycle contract is approved. stdout is protocol-only; diagnostics go to stderr.
- Validate 128 finite values; never accept query ground-truth Person ID.
- Do not invent hyperplane distribution; `N(0,I_128)` is proposed and awaits approval.
- Use deterministic fixtures for signatures, bucket retrieval, ranking, exact baseline and Union-Find behavior.
- Update tests, complexity and Markdown evidence before claiming a stage pass.
