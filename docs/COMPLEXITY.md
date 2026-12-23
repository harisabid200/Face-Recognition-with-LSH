# Complexity Model

Let:

- `n` = number of gallery face images;
- `d` = embedding dimension (=128);
- `K` = hyperplanes/bits per LSH table;
- `L` = number of independent LSH tables;
- `B` = total bucket entries visited for a query across all tables, including duplicates;
- `c` = unique candidate count after deduplication;
- `r` = requested number of ranked results.

## Gallery record (Stage 3 Task 1)

One `GalleryRecord` stores 128 binary64 values and an opaque Face ID string. Record-level validation scans 64 ID characters and 128 coordinates, so it is O(128) time and O(1) additional storage; it performs no CSV parsing or duplicate-ID check. A custom Dynamic Array of n records owns O(n * 128) embedding storage plus Face ID string storage and array capacity overhead. These are design bounds, not measured memory values.

Stage 8's `accounted_gallery_storage()` measures the custom array's record-slot capacity in O(n) time due to its separate logical Face ID character count. Its embedding-slot and remaining in-record metadata components sum to slot bytes; opaque string heap allocations and allocator/alignment overhead are excluded. The logical character count is not added to the byte total. Query scratch and index storage are separate.

The D-060 importer parses 128 decimal fields and validates one 64-hex ID per row. With a suitably distributed custom Hash Table, duplicate lookup is expected O(32) per row and the total import is expected O(n * 128) plus file I/O. A degenerate collision chain can make duplicate lookup O(n * 32) per row and O(n² * 32) overall. Temporary storage includes the n-record custom gallery and a 256-bit-key Hash Table with n bucket indices; the largest input line and stream/string allocations add further storage. This is an offline cost, excluded from D-043 query and index-build timing.

## Index construction

D-061 hyperplane generation draws and stores `L*K*128` doubles in O(L*K*128) time and O(L*K*128) owned storage, with temporary storage until publication. One table's packed signature scans K normals and 128 coordinates in O(K*128) time and uses O(ceil(K/8)) temporary key bytes; the caller supplies at least K contiguous normals. These are standalone primitive costs, before hash-table indexing.

Computing signatures for all n gallery embeddings costs `O(n * L * K * d)` dot-product work. Under D-031, each table uses separate chaining with a packed key of `ceil(K/8)` bytes. Hashing a key costs `O(K/8)`; expected insertion lookup is `O(K/8)` under a suitably distributed hash and bounded distinct-key load factor, while a chain containing all distinct keys has worst-case `O(u*K/8)` lookup cost for `u` keys. Bucket append is amortized O(1), with O(bucket size) growth. Hyperplane storage is `O(L*K*d)`; embeddings are `O(n*d)`; bucket entries are `O(n*L)` plus distinct-key bytes, slot arrays and node overhead. These are design bounds, not measurements.

D-062 builds a complete replacement before publishing it, so a rebuild can temporarily hold the old and new index at once. The index owns normals and table/bucket storage but borrows the immutable gallery; gallery storage is accounted separately. Exact-bucket lookup for one table costs O(K*d) signature work plus expected O(ceil(K/8)) custom hash lookup, with collision-chain worst case O(u*ceil(K/8)) for u distinct signatures in that table. It returns a borrowed bucket without copying entries.

## LSH query

Signature calculation: `O(L*K*d)`.

Bucket traversal and D-063 epoch-stamp deduplication: `O(B+c)` per query after `O(n)` collector initialization, excluding signature/hash lookup work. The custom stamp array costs `O(n)` storage and the output costs `O(c)`. Epoch wrap adds an `O(n)` reset on that query. B counts duplicate bucket entries; c counts unique indices.

Candidate cosine scoring: `O(c*d)`.

D-064's shared cosine validator and scorer each scan exactly `d=128` coordinates and use O(1) additional storage. Index build validates each gallery vector once in O(n*d) before signature insertion; each raw bucket lookup validates the query in O(d) before computing its table signature. These costs are already within the displayed `O(L*K*d)` query term and index build bound.

Under D-032, all c scored candidates are bottom-up heapified in the custom Max Heap in `O(c)` time. Popping `min(r,c)` results costs `O(min(r,c) * log(c+1))`; ranking storage is `O(c)`. The numeric value of r remains an application/evaluation decision.

D-065's raw ranked LSH function implements this sequence directly. It holds O(c) candidate indices, O(c) scored entries, O(c) heap entries and O(min(r,c)) output, while the reusable collector owns O(n) stamps. It performs exactly c cosine comparisons even when r=0.

A useful high-level query expression is therefore:

`O(L*K*d + B + c*d + c + min(r,c)*log(c+1))` in the expected hash-lookup case, after initialization and except an epoch-wrap reset.

The earlier slide-level shorthand `O(L*K*d + c + c*d + c log c)` is a rough upper-level expression, not a guaranteed implementation bound.

## Exact query

D-066's exact implementation validates the query in O(d), scores n records in O(n*d), bottom-up heapifies n entries in O(n), and pops min(r,n) in O(min(r,n)*log(n+1)). It stores O(n) scored and heap entries plus O(min(r,n)) output. It performs exactly n cosine comparisons even when r=0.

These are implementation bounds, not measured latency or memory figures.

## Union-Find primitive

D-067 pair generation performs one exact-bucket lookup per gallery record per L table: O(L*n*K*d) signature work plus expected hash lookup, then O(P_raw) bucket-entry visits. It allocates O(n) row offsets and ceil(n*(n-1)/2/8) packed bytes, with checked limits; streaming all marked pairs scans O(n²) bit positions in ascending index order. At n=8,000 the 31,996,000 possible pairs require 3,999,500 bitmap bytes before Dynamic Array capacity/alignment and row-offset storage. This is a design calculation, not measured memory. Pair-source coverage is limited to shared buckets.

D-068 scores each of the P_unique marked pairs once in O(P_unique*d) and performs at most P_unique Union-Find operations at amortized O(alpha(n)) each. It builds a fresh O(n) parent/size state and O(n) size histogram. The complete build also pays D-067's O(n²) bitmap scan. No same-person quality follows from this complexity bound.

D-069 resolves one top-hit component by scanning all n gallery records and finding each root, costing O(n*alpha(n)) amortized time and O(g) output Face ID strings for a component of size g. No-hit and missing-tau cases return without a gallery scan. The search function's algorithm timing boundary excludes this member expansion under D-043.

For n gallery records, D-034's custom parent and root-size arrays use O(n) space. Reset and clear take O(n); element/component counts take O(1). Path-compressed find, union-by-size and component-size lookup take amortized O(alpha(n)) time, with O(log n) worst-case parent depth before compression. Enumerating one component by checking every gallery index takes O(n * alpha(n)) amortized time. Pair generation, cosine verification and grouping timing are separate, still-open algorithm costs.

## Evaluation interpretation

The experiment should report measured query times and comparisons, not infer measured speed from Big-O alone. Exact search may be faster on a small subset due to LSH hashing, allocation and lookup overhead. This is a valid result and must be reported honestly.
