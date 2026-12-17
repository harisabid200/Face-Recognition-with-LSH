# Complexity Model

Let:

- `n` = number of gallery face images;
- `d` = embedding dimension (=128);
- `K` = hyperplanes/bits per LSH table;
- `L` = number of independent LSH tables;
- `B` = total bucket entries visited for a query across all tables, including duplicates;
- `c` = unique candidate count after deduplication;
- `r` = requested number of ranked results.

## Index construction

Computing signatures for all n gallery embeddings costs `O(n * L * K * d)` dot-product work. Under D-031, each table uses separate chaining with a packed key of `ceil(K/8)` bytes. Hashing a key costs `O(K/8)`; expected insertion lookup is `O(K/8)` under a suitably distributed hash and bounded distinct-key load factor, while a chain containing all distinct keys has worst-case `O(u*K/8)` lookup cost for `u` keys. Bucket append is amortized O(1), with O(bucket size) growth. Hyperplane storage is `O(L*K*d)`; embeddings are `O(n*d)`; bucket entries are `O(n*L)` plus distinct-key bytes, slot arrays and node overhead. These are design bounds, not measurements.

## LSH query

Signature calculation: `O(L*K*d)`.

Bucket traversal: `O(B)` plus deduplication cost, which depends on the approved custom dedup structure.

Candidate cosine scoring: `O(c*d)`.

Heap ranking depends on the approved design. If all c scored candidates are bottom-up heapified in a Max Heap and r results are extracted, it is `O(c + r*log(c))`; repeated insertion and full extraction has a different bound. Do not state a single heap bound until the implementation is selected.

A useful high-level query expression is therefore:

`O(L*K*d + B + dedup(B) + c*d + heap(c,r))`.

The earlier slide-level shorthand `O(L*K*d + c + c*d + c log c)` is a rough upper-level expression, not a guaranteed implementation bound.

## Exact query

Cosine scoring against every gallery item costs `O(n*d)`. Ranking adds the selected heap cost, for example `O(n + r*log(n))` if bottom-up heapify plus r pops is used.

## Evaluation interpretation

The experiment should report measured query times and comparisons, not infer measured speed from Big-O alone. Exact search may be faster on a small subset due to LSH hashing, allocation and lookup overhead. This is a valid result and must be reported honestly.
