# C++ Agent Instructions

- Read root `AGENTS.md`, `docs/DSA_DESIGN.md`, `docs/ALGORITHMS.md` and `docs/COMPLEXITY.md` first.
- C++ owns all identification/search/clustering logic: custom data storage, random-hyperplane LSH, bucket lookup, candidate deduplication, cosine scoring, custom Max Heap, exact baseline and Union-Find grouping.
- Consume approved stable Face ID + 128-D embedding records independently of CelebA filenames/CSV columns. Person ID is optional evaluation metadata and must not influence search or predicted Union-Find groups. The selected project dataset remains CelebA.
- Follow D-041 for independent Gaussian hyperplanes, caller-supplied 64-bit seed, table/hyperplane/component draw order and packed-bit mapping. `<random>` is allowed only for the named engine/distribution; no STL container/algorithm substitution is allowed.
- D-051 fixes the shared 128-D double cosine and invalid-score policy. If explicitly requested D-049 grouping fails, do not send `READY` or publish partial components. D-052 confidence and empty-candidate exact fallback belong to the Python service; C++ still provides raw LSH and exact modes.
- Implement required structures under root `templates/`; never use STL containers/algorithms as substitutes.
- Follow the exact C++ facility allowlist in D-029 and `docs/DSA_DESIGN.md`; unlisted standard-library and C file/memory APIs require separate approval. D-028 selects C++14 with the installed MinGW.org toolchain for initial independent builds.
- D-060 permits only `<locale>`'s `std::locale::classic()` for D-038 gallery decimal parsing. Reuse the custom Hash Table for duplicate Face IDs; the gallery import must be all-or-nothing.
- Keep the C++ engine independently buildable/testable without Python/FastAPI.
- For runtime, implement the D-039 counted ASCII stdin/stdout protocol at its approved stage. Python owns D-040 startup/search deadlines and later-request worker restarts. stdout is protocol-only; diagnostics go to stderr. No query Person ID is accepted.
- D-092 explicitly permits only Windows CRT binary stdin mode (`_setmode(_fileno(stdin), _O_BINARY)`) to count physical request bytes before `READY`; it does not approve other C file APIs.
- Validate 128 finite values; never accept query ground-truth Person ID.
- Use D-041's approved `N(0,I_128)` hyperplane distribution and generator with D-042 benchmark seeds {1,2,3}. Do not invent a different distribution or silently change the grid.
- Use deterministic fixtures for signatures, bucket retrieval, ranking, exact baseline and Union-Find behavior.
- Update tests, complexity and Markdown evidence before claiming a stage pass.
