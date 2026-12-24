# DSA viva quick sheet

## My project in 30 seconds

"Python converts a face image into a pretrained 128-D descriptor. My C++ engine loads the gallery once, builds random-hyperplane LSH tables, retrieves and deduplicates candidates, computes cosine similarity and uses a custom Max Heap to return the highest-ranked gallery records. Exact search scans the full gallery as a baseline. Custom Union-Find supports predicted photo components from explicitly accepted similarity edges. Python displays actual returned images through a local interface. Identity truth is unavailable, so results remain unverified."

## Remember these distinctions

- Face ID = one image identifier; Person ID = verified identity metadata; array index = gallery position; signature = K similarity bits.
- LSH collision = same signature; ordinary table collision = different keys share one slot, resolved by chaining.
- Exact search = exhaustive cosine ranking; it does not mean certain identity.
- Candidate recall = exact Top-5 present anywhere in candidates; final recall = exact/LSH final Top-5 overlap.
- Cosine similarity is not probability. Predicted connected components are not verified people.
- Gallery embeddings persist on disk. The in-memory index rebuilds at worker startup and is reused across requests.

## Structures and code

| Structure | Key idea | File |
|---|---|---|
| Dynamic Array | Contiguous owned slots, doubling, size <= capacity | `templates/dynamic_array.hpp` |
| Hash Table | Packed keys, slot chains, custom array bucket per key | `templates/hash_table.hpp` |
| Max Heap | Greater cosine first; lower gallery index wins ties | `templates/max_heap.hpp` |
| Union-Find | Parent/root-size arrays, path compression, union-by-size | `templates/union_find.hpp` |

Search flow: `worker_main -> search_executor -> search_lsh/search_exact -> raw_group -> response_protocol`.

LSH flow: `dot signs -> packed signature -> table slot -> full-key comparison -> matching bucket -> epoch dedup -> cosine -> heap -> Top-r`.

## Formula sheet

```text
cosine(a,b) = sum(a[i]*b[i]) / (sqrt(sum(a[i]^2))*sqrt(sum(b[i]^2)))
bit j = 1 when dot(x,h_j) >= 0, otherwise 0
byte index = j/8; bit inside byte = j%8; key bytes = ceil(K/8)
heap children = 2*i+1, 2*i+2; parent = (i-1)/2
speedup = exact median / LSH median
Recall@5 = recovered exact Top-5 IDs / min(5,n)
```

K is hyperplanes/bits per table; L is independently generated tables. Larger K typically narrows matching buckets; larger L provides more collision opportunities. The reduced study changes both together and cannot isolate their individual effects.

## Complexity sheet

- Array append: O(1) amortized, O(n) growth; `get` O(1); clear retains capacity.
- Hash lookup: expected O(1) for fixed-width keys, O(u) chain worst case for u distinct keys; include key width if variable.
- LSH index signature work: O(n*L*K*d), d=128; plus table insertion costs.
- Dedup: O(B+c) traversal after O(n) stamp initialization; epoch wrap adds O(n).
- Cosine candidate scoring: O(c*d); exact scores n records, O(n*d).
- Max Heap build: O(c); each pop O(log c); r outputs O(min(r,c)*log(c+1)).
- Union-Find: O(alpha(n)) amortized find/union, O(n) arrays.
- Full grouping is not O(alpha(n)): pair bitmap and scan are O(n²), plus bucket and pair scoring work.

## Actual implementation choices

- Gallery buckets store indices, not copied vectors.
- Hash table starts at eight slots; grows beyond 75% distinct-key load.
- Epoch stamps deduplicate without clearing n slots for each normal query.
- Heap holds all candidate scores; this is not a size-r Min Heap.
- Union-by-size ties choose the smaller root index; duplicate union succeeds without reducing component count.
- Query vector is never inserted into the gallery's components.
- A temporary replacement is published only after success; failure preserves previous valid state.
- `std::move` enables the class's move transfer; it is not a deep copy.
- Placement `new` constructs an object in previously allocated storage.
- The custom array supports the project API and copy-constructible T, not every operation/type of a complete standard vector.
- No neighboring-bucket probing; normal Python service can explicitly request exact fallback for empty LSH. Raw benchmark LSH stays empty.
- stdout is protocol only; stderr is diagnostics. READY follows successful startup; QUIT/BYE stops cleanly.

## What the evaluation establishes

Full gallery 7,750; paired settings (4,1), (8,4), (16,16); seed 1; first 100 accepted queries per split; 20 warm-ups; three timed passes; r=5. Precomputed queries isolate engine work. Separate untimed census captures every candidate ID.

Fresh final validation results: (4,1) recall 0.594 / 11.000 ms; (8,4) 0.854 / 9.428 ms; (16,16) 0.848 / 5.999 ms. Use final CSV, not an older sample, for exact values. Validation frontier among these settings: (8,4) and (16,16). No universal best/default selected.

Do not claim person accuracy, calibrated unknown rejection, verified dataset clusters, full-grid coverage, seed variance or that both K and L independently caused a measured effect. Accounted capacity bytes are not process RAM. C++ search milliseconds exclude image inference and interface/IPC overhead.

## Before the viva

Be able to trace one array growth, one chain collision, one packed signature, one duplicate candidate, one sift-down/pop, one path compression, and one complete request. See [DSA_STUDY_NOTES.md](DSA_STUDY_NOTES.md) for explanations and exercises.
