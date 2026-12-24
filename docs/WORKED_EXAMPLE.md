# Hand-checkable engine example

This is a synthetic fixture, not a measured dataset result. It mirrors the sign, candidate, cosine, tie and grouping rules tested in `tests/test_lsh_index.cpp`, `tests/test_search_lsh.cpp`, `tests/test_search_exact.cpp` and `tests/test_predicted_components.cpp`.

Use 128-D vectors with only the first two coordinates nonzero: gallery A=(1,0), B=(1,0), C=(0,1); query Q=(1,0). Gallery order is A,B,C. Test-inject one hyperplane per table, h1=(1,0), h2=(0,-1), so K=1,L=2. All omitted coordinates are zero. Production hyperplanes instead come from the approved Gaussian generator.

| Vector | dot h1 | table 1 bit | dot h2 | table 2 bit |
|---|---:|---:|---:|---:|
| A | 1 | 1 | 0 | 1 |
| B | 1 | 1 | 0 | 1 |
| C | 0 | 1 | -1 | 0 |
| Q | 1 | 1 | 0 | 1 |

Zero dot products set bit 1. Table 1's matching bucket is [A,B,C]; table 2's matching bucket is [A,B]. Five bucket entries are visited, but epoch stamps emit three unique candidates. Q and all gallery vectors have norm 1. Cosines are 1 for A, 1 for B and 0 for C. The custom Max Heap returns A,B,C; the A/B tie is broken by frozen gallery order. At r=2 the output is A,B, with three comparisons. Exact search also makes three comparisons and returns the same order on this fixture.

For grouping with an explicitly supplied synthetic tau=1, the co-bucket source proposes pairs A/B, A/C and B/C. Only A/B has cosine >=1. Union-by-size merges A/B (the smaller root index wins the initial size tie); C remains singleton. The top hit A selects the complete [A,B] component even if r=1. Q is never inserted or unioned. These are predicted components and do not establish a real identity. No tau=1 default is used in the application or dataset evaluation.

The separate chain-merge fixtures verify transitivity: accepted A/B and B/C edges put A,B,C in one component even when A/C was not accepted directly. This is why a component cannot be called a verified person without independent truth.
