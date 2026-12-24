# Requirements, Non-functional Requirements and Slide Traceability

**Final review (2026-12-24, D-123/D-124):** Final evaluation coverage is the approved six-row reduced experiment, not the historical 60-index plan referenced below. EVAL-37 and `STAGE8_GATE.md` provide measured evidence. `STAGE9_GATE.md` reviews implemented FR/NFR/Phase 2 coverage, real Swagger/visual upload and explicit blockers; `FINAL_REPORT.md`, `WORKED_EXAMPLE.md`, `DEMO_GUIDE.md` provide final report/demo materials. FINAL-01 verifies accepted photographs after quarantine. Identity criteria remain blocked rather than marked passed. Original full-grid synthetic fixtures remain historical tests.

Every requirement must map to at least one test or review acceptance item. A missing test is a documentation defect and blocks final delivery.

## Functional requirements -> tests

| Requirement | Coverage |
|---|---|
| FR-01/02 Dataset source, Face ID and Person ID integrity | DSDATA-01 to DSDATA-08, DATA-01 to DATA-10, REC-01..05, IMP-01..09 |
| FR-03/04 Gallery preprocessing and 128-D embeddings | PY-01 to PY-08, AC-4-01..04 |
| FR-05 Query uses same pipeline | PY-01, PY-06, E2E-01 |
| FR-06 Offline data exchange | DATA-08, IMP-01..09, IPC-01, IPC-02 |
| FR-07 Custom DSA | DA-01..DA-08, HASH-01..06, HEAP-01..HEAP-07, UF-01..UF-12, DS-01..DS-08 |
| FR-08/09 LSH construction/signature | LSH-01..11, INDEX-01..05 |
| FR-10 Candidate retrieval/dedup | CAND-01..06, COL-01..04 |
| FR-11 Cosine + Max Heap ranking | COS-01..07, HEAP-01..07, QUERY-01..08, RANK-01..03 |
| FR-12 Exact baseline | QUERY-03..06, EXACT-01..02, EVAL-01..17 |
| FR-13/14 Union-Find group output | UF-01..UF-12, CLUST-01..21, COMP-01, GROUP-01..08, RESOLVE-01..02, ENGINE-01, API-08..09, E2E-02/06 |
| FR-15/16 K/L sweep | EVAL-01..17, EVAL-21..40, DOC-06..DOC-08 |
| FR-17 Metrics | EVAL-02..03, EVAL-07..16, EVAL-25..26, EVAL-33..40, AC-8-03..07 |
| FR-18 Results display | EVAL-13..17, DOC-09..10, AC-8-05..07 |
| FR-19 Persistent IPC | IPC-01..06 |
| FR-20 Python service | SERVICE-01..SERVICE-08 |
| FR-21 FastAPI/Swagger/visual page | API-01..API-09, E2E-01..03/06, AC-7-08 |
| FR-22 Local-only | API-05..06/09, NFR-11 review |
| FR-23 Error handling | PY-02..05, COS-04..07, CAND-04..05, CLUST-20, IPC-04..06, API-03..05, API-07 |
| FR-24 Unknown-person rejection | DSDATA-10, EVAL-18..20, GROUP-06, SERVICE-07..08, E2E-04..05, AC-6-05, AC-7-07, AC-8-10 |
| FR-25 Fresh runtime embedding / fixed benchmark vectors | SERVICE-06, PY-01, EVAL-01, AC-4-02, AC-4-08..09, AC-8-01 |

## NFR -> tests/reviews

| NFR | Coverage |
|---|---|
| NFR-01 Explainability | DOC-01..DOC-05; viva walkthrough; algorithm/design review |
| NFR-02 Reproducibility | EVAL-04..17, EVAL-23..40; DATA-08..10; run-manifest review |
| NFR-03 Fair comparison | EVAL-01, EVAL-07..10 |
| NFR-04 Data integrity | DATA-01..08, REC-01..05, IMP-01..09, IPC-02, SERVICE-02 |
| NFR-05 No leakage | DATA-09..10, PY-08, EVAL-03, UF-09 |
| NFR-06 Custom DSA | DS-01..DS-08; DA/HASH/HEAP/UF structure tests |
| NFR-07 Evidence | all test logs, raw run outputs, DOC-06..DOC-08 |
| NFR-08 Scope control | scope review before each stage; DOC-09 |
| NFR-09 Maintainability | DOC-09; Markdown update check after each stage |
| NFR-10 Runtime robustness | IPC-01..06, API-01..05, API-07, SERVICE-01..08, CLUST-20 |
| NFR-11 Locality/privacy | API-06; check bind address/network listeners |
| NFR-12 Result traceability | GROUP-01..05, SERVICE-03..05, API-04, API-07..08 |
| NFR-13 Open-set validation | DSDATA-10, EVAL-18..20, DATA-09..10, AC-8-10 |
| NFR-14 Label boundary | DATA-01, DATA-05, PY-07, EVAL-03, EVAL-20..21, AC-4-04, AC-4-09..10, AC-8-03 |
| NFR-15 Dataset-independent search contract | DATA-11, DATA-12, DATA-10, UF-09, AC-1-09, AC-5-06 |
| Stage 1 toolchain and C++ facility boundary (AC-1-01/02) | TOOL-01, TOOL-02, DS-08 |

## Phase 2 slide requirements -> verification

| Slide / content | Verification |
|---|---|
| 1 Cover and project identity | DOC-01 names/title/team metadata consistent across final report and repository docs. |
| 2 Problem recap and scope | DOC-02 every feature is traceable to the original problem statement or approved decision. |
| 3 Requirements and constraints | DOC-03 all FR/NFR have test or explicit reason why not testable. |
| 4 Input/output and dataset | DATA-01..10; manifest and identity label coverage audit. |
| 5 High-level architecture | DOC-04 diagram matches actual Python/C++/FastAPI/IPC boundaries. |
| 6 Data model/representation | DOC-05 records/embedding/signature/bucket/result schema matches code and data contract. |
| 7 Data structure selection/justification | each custom structure has rationale, alternatives rejected and complexity supported by tests/code. |
| 8 ADT specification | APIs/invariants in DSA docs match public headers and structure tests. |
| 9 Offline LSH index construction | LSH unit tests and dry-run fixture match implementation. |
| 10 Query/candidate/ranking algorithm | CAND/COS/HEAP/QUERY tests and trace-through match implementation. |
| 11 Complexity analysis | complexity review derived from actual loops, custom containers, dedup and heap operations; no copied unsupported formula. |
| 12 Worked example — build index | DOC-10 recompute all signatures/buckets by hand or independent test; toy fixture clearly labeled. |
| 13 Worked example — query/ranking | DOC-10 independently recompute candidate set, cosine scores and heap order; toy fixture not a dataset result. |
| 14 Edge cases, failure handling, risks | PY/COS/CAND/IPC/API/UF boundary tests; all known risks documented. |
| 15 Evaluation/test plan | EVAL-01..17; charts derive from actual raw data and test IDs are listed. |
| 16 Implementation plan/timeline/task division | DOC-11 approved stage plan and owner allocations; no invented completion dates. |
| 17 AI use declaration/references | DOC-12 actual AI assistance declared per course rules; citations/weights/software sources checked. |

## Documentation review tests

| ID | Test/review | Expected |
|---|---|---|
| DOC-01 | Project metadata consistency | Title, members and repository names consistent with approved source. |
| DOC-02 | Scope trace | Every implemented feature maps to a requirement/decision; no scope drift. |
| DOC-03 | FR/NFR coverage | No requirement lacks test/verification or documented rationale. |
| DOC-04 | Architecture consistency | Diagrams/docs accurately reflect code/process/API boundaries. |
| DOC-05 | Data model consistency | Field types, dimensions, IDs and protocol agree across Python/C++/docs. |
| DOC-06 | Algorithm/DSA justification | Chosen structures and pseudocode accurately match implementation. |
| DOC-07 | Complexity verification | Complexity expressions derived from actual operations. |
| DOC-08 | Worked-example verification | Signatures, candidate bucket, scores and heap output independently reproduced. |
| DOC-09 | Markdown/project record | Progress, decision, question, tests and file index updates complete. |
| DOC-10 | Test evidence quality | Toy/synthetic and dataset experiments labeled separately; no invented output. |
| DOC-11 | Timeline/ownership | Dates and task ownership only included if approved/known. |
| DOC-12 | AI/reference declaration | AI use and sources honestly declared and independently verified. |

If the final project/report reuses the Phase 2 slide deck, every relevant slide check above must be signed off before submission.
