# DSA study notes — your implemented face-search engine

Read this in order the first time. Keep the source file open beside each chapter. Excerpts marked **simplified** explain the algorithm; the production functions also perform validation, allocation checks and error handling. No code change is proposed by these notes.

## 1. What problem are we solving?

A user supplies a face photo. We want to retrieve similar gallery photos efficiently. A pretrained model represents each usable face as 128 numbers. The C++ engine searches these numeric representations; it never reads image pixels or a person's name.

**Embedding:** a numerical representation produced by the pretrained model. It is not 128 manually named attributes such as nose length or eye color. Individual coordinates are learned features without simple labels. The model was pretrained; this project does not train it.

**Gallery:** the stored images we search. **Query:** the image/vector we search with. **Candidate:** a gallery record selected for detailed scoring. **Neighbour:** a gallery vector close under our similarity measure.

We currently have 7,750 accepted gallery embeddings, 967 validation and 971 test embeddings. The final reduced evaluation uses the first 100 accepted queries in each query split. The API can accept a fresh image; it is not restricted to those 200 benchmark photos.

The system has no verified Person IDs or calibrated identity threshold. It therefore reports `UNVERIFIED` and shows closest candidates. A matching neighbour is not proof of identity. You can present the implemented retrieval engine confidently without claiming measured person-identification accuracy.

### The complete picture

```text
OFFLINE PREPROCESSING
photos -> Python/dlib -> gallery.csv + saved query vectors + image audit

WORKER STARTUP
gallery.csv -> custom array -> LSH normals/tables -> optional groups -> READY

EACH NORMAL QUERY
photo -> Python/dlib -> 128 numbers -> persistent C++ process
  -> LSH candidates OR exact scan -> cosine scores -> Max Heap
  -> ranked Face IDs + optional raw component -> Python photo URLs -> UI
```

Gallery vectors persist on disk, so we do not rerun gallery image inference at every launch. The LSH index itself is built in memory at worker startup and reused while that worker lives. Restarting the worker rebuilds the index from saved vectors; we have not implemented persistent serialized index files.

## 2. Python: the amount you need for the DSA presentation

| File | Responsibility | One sentence for your viva |
|---|---|---|
| `python/face_embedding.py` | dlib face detection, five landmarks, alignment and descriptor | Converts one usable face image into 128 finite numbers. |
| `python/embedding_artifacts.py` | Saved vector/audit validation | Ensures stored files, hashes, order and split metadata agree. |
| `python/gallery_catalog.py` | Face ID to contained image path | Finds the actual gallery photo for a returned Face ID. |
| `python/worker_client.py` | Starts worker, pipes, deadlines, response validation | Sends numeric requests to the same C++ process and checks replies. |
| `python/application_service.py` | Coordinates embedder, engine and response policy | Runs fresh query inference, calls C++ and marks unverified results honestly. |
| `python/api.py` | HTTP routes | Accepts uploads and serves results/photos through FastAPI. |
| `python/static/search_ui/` | Minimal visual page | Displays the photos returned by the existing API. |
| `evaluation/reduced_benchmark.py` | Experiment orchestration and summaries | Reuses saved query vectors and aggregates C++ results. |

For the model pipeline, know: decode image -> require exactly one detected face -> five-point alignment -> 150-pixel chip, padding 0.25 -> pretrained dlib ResNet descriptor, no random jitter -> validate 128 finite values. Images with no face, multiple faces or corrupt/invalid content are rejected with a reason.

You do not need to explain neural-network layers to explain the custom DSA engine. You should understand why the gallery and query must use the same pretrained model and processing: otherwise their coordinates are not comparable in the intended feature space.

## 3. Face ID, array index, signature and Person ID

These are four different things.

| Term | Example | Purpose |
|---|---|---|
| Face ID | 64 lowercase hexadecimal characters | Stable opaque identifier of one image record. |
| Gallery index | `0`, `1`, `2` | Position of that record in the frozen C++ gallery array. |
| LSH signature | K packed bits | Selects a table bucket based on the embedding direction. |
| Person ID | Verified annotation such as identity 27 | Optional truth for identity evaluation; currently unavailable. |

The Face ID uses a SHA-256-based source identifier in Python; it is not the similarity signature. C++ buckets store **gallery indices**, avoiding copies of 128-D embeddings and long Face ID strings. Python later maps returned Face IDs to paths. Two photos of one person have different Face IDs.

In `cpp/gallery_record.hpp`:

```cpp
struct GalleryRecord
{
    std::string face_id;
    double embedding[FACE_EMBEDDING_DIMENSION] = {};
};
```

`FACE_EMBEDDING_DIMENSION` is 128. `double` stores each coordinate. `= {}` initializes coordinates to zero when creating an empty record; valid search vectors must subsequently have a usable nonzero norm. Record-shape validation and cosine/index validation have separate jobs.

## 4. Vector math: dot product, norm and cosine

Read `cpp/cosine.hpp` and `cpp/cosine.cpp`.

For vectors a and b:

```text
dot(a,b) = sum over i of a[i] * b[i]
norm(a)  = sqrt(sum over i of a[i] * a[i])
cosine(a,b) = dot(a,b) / (norm(a) * norm(b))
```

Use two dimensions on the board, with the other 126 coordinates understood to be zero:

```text
Q = (1,0)
A = (1,0): cosine = 1
B = (1,1): cosine = 1/sqrt(2) = about 0.7071
C = (0,1): cosine = 0
D = (-1,0): cosine = -1
```

Cosine measures the angle/direction relationship. Multiplying a vector by a positive constant does not change the mathematical cosine: Q and (5,0) have cosine 1. A raw dot product would change with magnitude, so it is not generally interchangeable with cosine here. The implementation computes norms; do not claim every input is pre-normalized or that norms are cached.

Simplified scoring loop:

```cpp
double dot = 0.0;
for (std::size_t i = 0; i < 128; ++i)
{
    dot += first[i] * second[i];
}
```

Each of the 128 coordinate pairs contributes to the dot product. Full code also validates dimensions, pointers, finite coordinates, usable norms and finite intermediate results. A zero vector has no defined cosine denominator. NaN/infinity and numerical overflow/unusable underflow produce errors.

The implementation clamps a tiny roundoff excursion outside [-1,1] only within tolerance `1e-12`; larger violations fail. Its `volatile double` arithmetic stores address the approved 32-bit x87 toolchain's wider intermediates. This is numerical-boundary handling, not a threading mechanism.

**Cost:** O(d) per cosine comparison, where d=128. We retain d in analysis to show the work, even though it is fixed in this project. A score of 0.9 means cosine similarity 0.9; it does not mean a 90% identity probability.

## 5. Custom Dynamic Array

Read `templates/dynamic_array.hpp`.

### Why it is needed

The number of candidates or entries is not always known in advance. A fixed array cannot grow. Our custom array owns a contiguous allocation and grows when needed. It is used for gallery records, normals, bucket indices, candidate indices, scores, heap backing storage, stamps and Union-Find arrays.

### Size versus capacity

```text
append 10: size 1, capacity 1 -> [10]
append 20: size 2, capacity 2 -> [10,20]
append 30: size 3, capacity 4 -> [10,20,30, unused]
append 40: size 4, capacity 4 -> [10,20,30,40]
append 50: size 5, capacity 8 -> [10,20,30,40,50, unused...]
```

`size_` counts constructed elements. `capacity_` counts available element slots. Only [0,size) contains live objects. `get(i)` returns a pointer to an existing item or `nullptr` for an invalid index.

Actual growth decision in `push_back`:

```cpp
const std::size_t next_capacity = capacity_ == 0 ? 1 : capacity_ * 2;
```

The ternary means: use 1 for the first allocation; otherwise double. Overflow is checked before this multiplication is relied upon.

### What happens during growth?

1. Allocate new storage.
2. Copy-construct existing elements there.
3. Construct the appended value while old elements are still alive.
4. If anything fails, destroy only constructed new elements and release new storage.
5. On success, destroy old elements, free old allocation, and publish new pointers/counts.

Constructing the appended value before destroying old storage makes `array.push_back(*array.get(0))` safe during growth: the input may refer to an old element.

### Why placement `new` appears

```cpp
new (static_cast<void*>(at(next.data, built))) T(*at(data_, built));
```

Read it as: construct a copy of an existing T at a particular slot in already allocated storage. Ordinary allocation and object construction are separated. This avoids requiring every unused slot to contain a default-constructed object. The supported T must be copy-constructible and have a nonthrowing destructor; this is not a full implementation of every `std::vector` feature or arbitrary move-only support.

`raw_` keeps the original address that must be freed; `data_` is the aligned element-start address inside that allocation. They may differ because this implementation accommodates alignment on the old C++14 toolchain. `at(data,i)` computes the slot address by adding `i * sizeof(T)` bytes.

### Important operations

| Operation | Behavior | Cost |
|---|---|---|
| `get`, `size`, `capacity` | Inspect existing storage | O(1) |
| `push_back`, spare capacity | Construct one element | O(1), for fixed-cost element copy |
| `push_back`, growth | Allocate/copy existing items | O(n) worst case |
| `reserve(m)` | Grow to m if larger; never shrink | O(n) when reallocating |
| `clear()` | Destroy live elements, retain capacity | O(n) |
| Copy | Independent owned storage and copied objects | O(n) element work; allocation depends on capacity |
| Move | Transfer pointers/counts, empty source | O(1) |
| Destructor | Destroy live objects and free allocation | O(n) |

Why amortized O(1) append? Growth copies 1+2+4+... items. Before reaching n elements, the total copied is O(n). Spread over n appends, this is O(1) average work per append. This is an amortized bound, not a claim that every append is constant time. Element types such as strings can add their own copy costs.

## 6. Random-hyperplane LSH

Read `cpp/lsh_signature.hpp/.cpp` and `cpp/lsh_index.hpp/.cpp`.

### The purpose

Exact search scores all n gallery vectors. LSH tries to select a smaller candidate set likely to contain useful neighbours. It trades possible missed neighbours for less detailed scoring. The later cosine/heap stage still ranks the selected candidates accurately under the shared numerical policy.

### What is a hyperplane?

A plane through the origin divides vector space into two sides. Its normal vector h defines which side x is on using the sign of dot(x,h). In 2D it is a line; in 128D it is a 127-dimensional boundary. You only need the normal vector and dot product in code; no geometric drawing of 128 dimensions is required.

The project uses:

```text
dot(x,h) < 0 -> bit 0
dot(x,h) >= 0 -> bit 1
```

Nearby directions are more likely to lie on the same side of a random plane. One plane gives one bit. K planes produce a K-bit signature for one table. L independently generated sets of K planes produce L tables. A gallery record is inserted once per table, and a query probes one exact signature bucket in every table.

### K and L

| Change, holding the other fixed | Typical trade-off |
|---|---|
| Increase K | More conditions for a bucket match; fewer candidates, more risk of missing neighbours, more signature work. |
| Increase L | More chances to collide somewhere; usually more candidates/recall, more build/storage/query work. |

These are distribution-level intuitions, not a guaranteed monotonic outcome for independently rebuilt finite indexes. Our reduced experiment changes both K and L together and cannot isolate their separate effects.

Generation uses `std::mt19937_64` and `std::normal_distribution<double>(0,1)`. Every normal has 128 components. Normals are stored in table -> plane -> component order. Table t starts at offset `t * K` in the flattened array. The same generated normals must be used for gallery and query. The seed reproduces a run on the recorded toolchain/library; do not promise identical normal-distribution output across all standard-library implementations.

### Bit packing

Actual signature-building core, with validation omitted:

```cpp
if (dot >= 0.0)
{
    const std::uint8_t bit =
        static_cast<std::uint8_t>(1u << (plane_index % 8));
    *bytes.get(plane_index / 8) =
        static_cast<std::uint8_t>(*bytes.get(plane_index / 8) | bit);
}
```

For plane j, byte index is j/8 and bit position inside that byte is j%8. `1u << p` creates a mask with one set bit. Bitwise OR sets that bit without changing others. For plane signs [1,0,1,1], bit 0 is first, so the packed byte has value 13 (binary 00001101). A written left-to-right sign sequence is not automatically the same as conventional most-significant-bit-first binary notation. Storage is ceil(K/8) bytes per signature; unused high bits are zero.

### Optional mathematical intuition

For nonzero vectors separated by angle theta, one isotropic random hyperplane has same-side probability `p = 1 - theta/pi`. With K independent planes, same-table signature probability is `p^K`. With L independent tables, at least one collision has probability `1 - (1 - p^K)^L`. This explains the AND behavior within a table and OR behavior across tables. It describes random hyperplane collision, not the measured probability that two photos depict one person.

## 7. Custom Hash Table: how buckets are stored

Read `templates/hash_table.hpp`. This header defines both `SignatureKey` and `HashTable`.

There are two different hashing steps:

```text
128-D vector --LSH dot signs--> packed signature key
packed key --ordinary table hash/modulo--> physical slot
```

The table hash mixes the signature width and bytes using an FNV-style multiply/XOR loop. `hash(key) % slot_count_` selects a slot. A slot points to a linked chain of nodes. Each node has one full key, a custom array of gallery indices for that key, and `next`.

```text
slots[3] -> Node(key A, bucket [0,7,12]) -> Node(key B, bucket [2,5]) -> null
```

Key A and key B can map to the same physical slot without being equal. `find_node` traverses the chain and compares the complete signature width/bytes. It never assumes slot equality means key equality.

**LSH collision:** two vectors have the same signature; they intentionally share that signature's bucket. **Hash-table collision:** different signature keys map to the same slot; separate chaining keeps them distinct. Confusing these two is a common viva mistake.

### Insert and find

If a key exists, append the gallery index to its bucket. If it is new, create a node. The table starts with eight slots. Its load threshold is based on the number of distinct keys, not the total number of photos. Before adding a distinct key above 75% load, it doubles the slot array and relinks nodes into new chains.

Actual threshold:

```cpp
const std::size_t threshold = slot_count_ - slot_count_ / 4;
```

For eight slots the threshold is six keys. Inserting a seventh distinct key triggers rehashing. Rehashing changes physical slots, not LSH signatures or the gallery's meaning. Existing nodes are relinked; the implementation does not need to regenerate face embeddings.

`SignatureKey::assign` owns a copy of canonical packed bytes and validates width/byte count/padding. A borrowed byte pointer is not used as a key's identity.

For fixed key width and a suitable distribution, lookup is expected O(1). With u distinct keys in a degenerate chain, lookup can be O(u) key comparisons. For variable K, include O(ceil(K/8)) hashing/key comparison work. Bucket append is amortized O(1); table insertion has occasional rehash/growth costs. Do not claim guaranteed O(1) lookup.

## 8. Building the LSH index

`LshIndex::build_internal` in `cpp/lsh_index.cpp`:

1. Validate K/L and each gallery record/vector.
2. Create a temporary replacement index.
3. Generate L*K normals.
4. Allocate L custom Hash Tables.
5. For each table and each gallery record, compute the signature and insert its gallery index.
6. Mark the replacement ready and move it into the live index only on success.

Simplified central loop:

```cpp
for (std::size_t table = 0; table < l; ++table)
{
    const Hyperplane* first_normal = replacement.normals_.get(table * k);
    for (std::size_t record = 0; record < gallery.size(); ++record)
    {
        // Compute key from this record and this table's K normals.
        // Insert key -> record into replacement.tables_[table].
    }
}
```

The index owns normals/tables, while the caller owns the gallery. Buckets refer to gallery positions, so the gallery must remain unchanged and ordered for that index's lifetime. A failed rebuild preserves the previous index. During rebuilding, old and new index allocations can temporarily coexist.

Main signature work: O(n*L*K*d). Bucket index storage is O(n*L); normal storage is O(L*K*d), plus distinct key/node/slot capacities. Exact collision-chain and allocation costs are described in COMPLEXITY.md.

## 9. Candidate collection and epoch-stamp deduplication

Read `cpp/candidate_collector.hpp/.cpp`.

Suppose three matching buckets contain:

```text
table 0: [2,5,7]
table 1: [5,8]
table 2: [2,8,9]
```

We visit eight entries but have only five unique candidates: [2,5,7,8,9]. Scoring a duplicate wastes work and could repeat a photo in output.

The collector owns one integer stamp per gallery position. It increments `epoch_` for each collection. A record is new in the current query if its stamp differs from this epoch.

Simplified core:

```cpp
if (*stamps_.get(record_index) != epoch_)
{
    replacement.push_back(record_index);
    *stamps_.get(record_index) = epoch_;
}
```

Production code checks append success before updating the stamp. In query epoch 7, seeing record 5 sets stamp[5]=7. Seeing 5 again skips it. In epoch 8, stamp[5]=7 means it is unseen in the new query; no full array clear is needed.

Initialization is O(n). Normal per-query bucket traversal/dedup is O(B+c), apart from signature/hash lookup, using O(n) reusable stamps and O(c) candidate storage. B includes duplicates and c is unique candidates. Epoch overflow explicitly clears stamps and restarts at 1, making that rare query pay O(n). A failed query abandons its epoch; it cannot poison the next query's marks.

This avoids an O(n) visited-array reset for every query. We also avoid using an STL set as our custom structure.

## 10. Search and the custom Max Heap

Read `cpp/search.cpp` and `templates/max_heap.hpp`.

`search_lsh` obtains candidate indices, computes one cosine score per unique candidate, stores `ScoreEntry {score,record_index}`, builds a heap, and pops up to r entries. The comparison count is c, not n. It still scores all candidates when r=0; r limits output, not candidate scoring.

### What a Max Heap guarantees

Every parent has higher priority than its children. Therefore the root is the best remaining entry. The whole array is not sorted.

```text
array index: parent i, left child 2*i+1, right child 2*i+2
parent of non-root child i: (i-1)/2
```

Actual priority function:

```cpp
if (a.score > b.score)
{
    return true;
}
if (a.score < b.score)
{
    return false;
}
return a.record_index < b.record_index;
```

Higher similarity wins. An exactly equal score uses smaller gallery index. This deterministic tie rule is shared by LSH and exact search.

### Building and extracting

`MaxHeap::build` copies the input score array and sifts down each internal node from the last parent toward the root. Its bottom-up construction is O(c), not O(c log c). Most nodes are near the leaves and move little; summing work by height yields O(c).

`pop` copies the root to the output, moves the last active entry into the root position, reduces active `heap_size_`, then sifts down toward the higher-priority child. Each pop costs O(log c). Popping min(r,c) gives O(min(r,c)*log(c+1)) after heap construction.

The heap's active size differs from the backing array's constructed size/capacity. `pop` does not shrink the Dynamic Array; later pushes can reuse inactive slots. `sift_down` stops when no child outranks its parent. `push` restores the invariant by sifting up.

**Your implementation builds a Max Heap containing all c candidates.** Do not explain it as a bounded size-r Min Heap. That would be another design, not the implemented one. Scored array and copied heap coexist, so their memory both count. A full sort would order every candidate, while our heap extracts only the requested best entries.

## 11. Exact search: what 'exact' means

`search_exact` in `cpp/search.cpp` scans every accepted gallery vector, computes cosine with the same shared helper, builds the same Max Heap and returns the best r. It does not hash, search names or compare image pixels. It does not mean exact equality of face photos or certainty of identity.

With n=7,750, one valid exact query makes 7,750 cosine comparisons. LSH's count depends on its unique candidates. Exact gives the reference ranked Face IDs against which approximate retrieval is evaluated.

Exact cost: O(n*d+n+min(r,n)*log(n+1)), with O(n) score/heap storage plus output. It can outperform LSH when candidate volume is high or hashing overhead dominates; there is no universal speed guarantee.

Both paths use temporary result objects. Failed searches preserve the caller's previous result instead of publishing a partially ranked array. The raw C++ LSH path can return zero candidates. For normal application queries only, Python can then send a separate EXACT request and mark it `EXACT_FALLBACK`.

## 12. Union-Find: the grouping structure

Read `templates/union_find.hpp` first, then `cpp/co_bucket_pairs.cpp`, `cpp/predicted_components.cpp` and `cpp/raw_group.cpp`.

### What Union-Find solves

Maintain disjoint sets and efficiently answer which set an item belongs to and merge two sets. A set corresponds to a connected component of accepted photo-pair links. It does not calculate cosine or decide which links are trustworthy; those are separate steps.

Initially five elements have:

```text
parent:    [0,1,2,3,4]
root_size: [1,1,1,1,1]
components: 5
```

`unite(0,1)` attaches root 1 to root 0. `unite(2,3)` attaches 3 to 2. `unite(1,3)` finds roots 0 and 2 and merges their size-2 sets; equal sizes choose smaller root 0. Component count becomes 2: {0,1,2,3} and {4}. Root size is meaningful at roots; a nonroot's old size slot is not the current component size.

### Find and path compression

The first loop in `find` follows parents until it reaches a root where parent[root]==root. The second loop points every visited node directly to that root:

```cpp
const std::size_t next = *parent_.get(current);
*parent_.get(current) = result;
current = next;
```

Save the old parent before overwriting it, so traversal can continue. Example: 3->2->0 becomes 3->0 after find(3). Sets do not change; paths become shorter.

### Union-by-size

Find both roots. If equal, they are already connected: `unite` returns true without decreasing component count. Otherwise attach the smaller set to the larger. Equal sizes select the smaller root index. This limits tree height; compression shortens later traversals further.

Reset is O(n). Operations are amortized O(alpha(n)); inverse Ackermann alpha grows extremely slowly, but this is not a strict O(1) worst-case claim. A pre-compression find has O(log n) worst-case depth under union-by-size. Two arrays use O(n) space.

### Where do grouping edges come from?

1. Enumerate gallery pairs that share at least one bucket in the built LSH index.
2. Canonicalize as i<j and deduplicate across tables/buckets.
3. Score each unique pair once with cosine.
4. Accept an edge only if score >= explicit tau.
5. Union endpoints of accepted edges.

The pair-dedup helper uses a packed triangular bitmap: one bit for each possible unordered pair. For pair (i,j), bit position is `row_starts[i]+(j-i-1)`. A set bit means that pair has already been proposed. This is separate from the per-query epoch stamps.

**Important cost:** pair bitmap space and final scan are O(n²), even though only co-bucket pairs are scored. This implementation is not automatically suitable for arbitrary million-photo grouping. The complete build includes index/bucket lookup, raw pair visits, bitmap scanning, pair cosine scoring and Union-Find costs. Quoting only alpha(n) for the entire clustering pipeline is incorrect.

### Group selection and transitivity

After search, the raw group is the component containing the top-ranked gallery record. `resolve_raw_group` scans gallery order and returns each matching member once. The query is never inserted or unioned. A component may contain more photos than r; r controls ranked results, not complete component expansion.

If A/B and B/C edges pass tau, all three are connected even if A/C would fail. Union-Find represents transitive connectivity, not all-pairs similarity. Wrong edges can therefore cause chain merges. Photos that never connect through co-bucket accepted edges remain separate even if they depict the same person.

Changing gallery, K, L, seed or tau invalidates components and requires a fresh build. A replacement is published only when complete. No dataset tau is currently approved: grouping mechanics are implemented/tested, but current dataset search runs without real groups. Missing labels block identity-quality validation; no component is converted into a fabricated Person ID.

## 13. The persistent C++ worker: actual call chain

Start with `cpp/worker_main.cpp`, then follow its calls.

```text
main
  parse startup flags (--gallery, --k, --l, --seed; optional tau/key)
  import_gallery                         cpp/gallery_import.cpp
  index.build                            cpp/lsh_index.cpp
  optional components.build              cpp/predicted_components.cpp
  collector.initialize                   cpp/candidate_collector.cpp
  binary stdin setup, optional benchmark sidecar, send READY
  request loop:
    read bounded physical line
    QUIT? -> BYE and exit
    parse_search_request                 cpp/search_request.cpp
    execute_search_request               cpp/search_executor.cpp
      search_lsh OR search_exact         cpp/search.cpp
      resolve_raw_group                  cpp/raw_group.cpp
      encode_result                      cpp/response_protocol.cpp
    write complete response, flush
```

The importer validates the versioned gallery header, each opaque Face ID, 128 numeric fields, duplicate IDs and complete input before replacing the gallery. The duplicate-ID check reuses our custom hash structure; it is not person grouping.

Python launches the executable once and keeps its pipes open. Stdin carries requests; stdout carries protocol only. Diagnostics go to stderr so a debug print cannot corrupt protocol parsing. `flush` makes buffered responses available promptly. One outstanding request avoids interleaved frames.

Conceptual messages (the real SEARCH contains exactly 128 values):

```text
C++ -> Python: READY,1,7750
Python -> C++: SEARCH,1,LSH,5,<128 decimal values>
C++ -> Python: RESULT,...,<ranked_count>,<group_count>
               MATCH,<Face ID>,<cosine>
               ... counted MATCH/PHOTO lines ...
               END,1
Python -> C++: QUIT
C++ -> Python: BYE,1
```

Request IDs correlate replies. Counts and END detect incomplete responses. The worker enforces a 4,096-byte physical request-line cap and sequential IDs. Python validates IDs, counts, gallery membership, finite scores and framing. Configurable defaults are 300 seconds startup and 60 seconds search. A failed query is not silently retried; recovery may start a new worker before a later request. Invalid inputs are controlled errors, not nearest-neighbour results.

Runtime image bytes, names, paths and query Person IDs never cross the C++ search pipe. Offline gallery file loading is separate. The optional benchmark sidecar contains build/storage and scratch measurements without changing normal stdout SEARCH/RESULT framing.

## 14. C++ syntax and ownership you should be able to explain

| Syntax/pattern | Meaning in this project |
|---|---|
| `template<typename T>` | Generate the custom array for different element types. Definitions stay in headers so instantiation can see them. |
| `std::size_t` | Unsigned type used for sizes/indices; arithmetic still needs overflow checks. |
| `const GalleryRecord& record` | Borrow a record without copying its vector/string, and do not modify it through this reference. |
| `T*` | Pointer to an object or first storage location; may be null depending on contract. |
| `get(i)` | Returns a pointer; `*get(i)` dereferences it; `get(i)->field` accesses a member. Validate indices first. |
| `double* score` and `&score` | Function receives the caller's variable address so it can write an output. A separate bool reports success. |
| `const DynamicArray<size_t>** bucket` | Output address of a pointer to a borrowed read-only bucket; lookup sets it, possibly null on a miss. |
| `nullptr` | No valid object/address. Test before dereferencing a possibly missing bucket. |
| `std::move(replacement)` | Allows move ownership transfer. It does not by itself copy/move bytes; the move constructor/assignment implements that behavior. |
| Destructor / RAII | Owned arrays/nodes are freed when their owner leaves scope, including failure paths. |
| Deleted copy operations | Prevent accidental duplicated ownership of an index/heap/Union-Find where copying is unsupported. |
| `noexcept` | Function promises not to let exceptions escape; it does not mean an operation cannot fail by returning false. |
| `try/catch (...)` | Clean up a failed allocation/copy and return the approved failure indication. |
| `enum class ...Error` | Typed reason for failure instead of an ambiguous magic integer. |
| `#ifdef SFR_*_TEST_ACCESS` | Compile extra deterministic test hooks only in selected test builds. |

**Transactional replacement pattern:** build temporary state, validate/finish it, then move into the live owner. Before that final step, the previous valid state survives failures. You see this in Dynamic Array reserve/copy, gallery import, signatures, indexes, candidates, searches and components. It adds some temporary memory but prevents half-built published state.

The project permits selected standard facilities such as string, streams, math, random number generation, clocks and move utilities. The required data structures are manually implemented. Do not claim the entire C++ standard library was forbidden or that every facility was written from scratch.

## 15. Complexity sheet

Let n=gallery count, d=128, K=bits/table, L=tables, B=visited bucket entries, c=unique candidates and r=requested ranks.

| Part | Time | Main additional/owned space |
|---|---|---|
| One cosine | O(d) | O(1) |
| One table signature | O(K*d) | O(ceil(K/8)) temporary key bytes |
| LSH index signature work | O(n*L*K*d), plus hash insertion work | O(L*K*d+n*L), plus nodes/keys/slots |
| Candidate collector initialization | O(n) | O(n) stamps |
| Normal candidate traversal/dedup | O(B+c), plus signatures/hash lookup | O(c) candidates; stamps reused |
| Score candidates | O(c*d) | O(c) score entries |
| Build Max Heap | O(c) | O(c) heap copy |
| Extract best r | O(min(r,c)*log(c+1)) | O(min(r,c)) returned entries |
| Raw LSH search | Expected O(L*K*d+B+c*d+c+min(r,c)*log(c+1)) | O(n+c+min(r,c)) including reusable stamps |
| Exact search | O(n*d+n+min(r,n)*log(n+1)) | O(n+min(r,n)) |
| Union-Find find/union | Amortized O(alpha(n)) | O(n) parent/size storage for the structure |
| Pair bitmap | O(n²) initialization/scan, plus bucket/pair work | O(n²) bits plus offsets |
| Raw group expansion | Amortized O(n*alpha(n)) | O(g) member output, g=group size |

Expected LSH time assumes suitable hash behavior; include chain worst cases when asked. Variable key width contributes hashing/comparison cost. Epoch wrap adds O(n) to a rare query. These are algorithm bounds, not promises about real milliseconds.

## 16. Understanding the experiment

The reduced final experiment: full 7,750-gallery vectors; (K,L)=(4,1),(8,4),(16,16); seed 1; 100 queries per split; 20 warm-ups; three timed passes; r=5. Exact baselines use the same queries/gallery. Precomputed query embeddings keep image/model time out of the algorithm comparison.

For one query, suppose exact Top-5 = [A,B,C,D,E], LSH candidates = [A,C,E,F,G,H], and LSH Top-5 = [A,C,E,F,G]. Candidate Recall@5=3/5; Final Neighbour Recall@5=3/5. Top-1 overlap=1 because both first hits are A. These are Face ID neighbour metrics, not person accuracy. With fewer than five gallery images the denominator is min(5,n).

Candidate recall needs the full candidate set; returning five ranks plus only a candidate count is insufficient. The benchmark therefore sends one additional **untimed** LSH request with r equal to candidate count, preserving the whole census separately. Census ranking cost is excluded from timed r=5 search samples.

Each query has three C++ times. Take that query's median, then the split median and nearest-rank p95 across query medians. Speedup=exact split median/LSH split median. Greater than 1 means LSH was faster; below 1 means slower; zero denominator makes the ratio unavailable.

Final measured validation rows (rounded; see CSV for exact values):

| K,L | Final Recall@5 | C++ median ms | Speedup |
|---|---:|---:|---:|
|4,1|0.594|11.000|1.455x|
|8,4|0.854|9.428|1.697x|
|16,16|0.848|5.999|2.667x|

The last setting was faster in this run but had slightly lower validation neighbour recall than (8,4). Neither dominates the other on both axes. Those two form the validation frontier among the three measured settings. We did not automatically choose a runtime default. Test results assess outcomes and must not select/tune a configuration. Limited pairs, one seed and 100-query splits do not establish independent K/L trends or universal scaling.

Index build time is recorded separately. Accounted storage is owned capacity bytes for normals/tables/slots/nodes/key/bucket arrays; gallery slots and query scratch are separate. This is not OS process RAM. C++ algorithm time also excludes HTTP, inference, pipe transfers, formatting and group expansion; a 6 ms C++ search does not imply a 6 ms photo-upload response.

## 17. Recommended code-reading route

1. `cpp/gallery_record.hpp`: understand one image record.
2. `cpp/cosine.cpp`: work through (1,0) versus (1,1) by hand.
3. `templates/dynamic_array.hpp`: fields, get, reserve, push_back, destructor, then copy/move.
4. `templates/hash_table.hpp`: SignatureKey, Node, insert, find_node, rehash.
5. `cpp/lsh_signature.cpp`: generate normals, dot signs and bit packing.
6. `cpp/lsh_index.cpp`: nested build loop and one-table bucket lookup.
7. `cpp/candidate_collector.cpp`: epoch stamps and unique output.
8. `templates/max_heap.hpp`: comparator, build, sift_down, pop, push.
9. `cpp/search.cpp`: collect/score/heap/output; compare exact path.
10. `templates/union_find.hpp`: reset, find and unite, then grouping integration files.
11. `cpp/search_executor.cpp`, `cpp/worker_main.cpp`: end-to-end call chain.
12. Request/response parsing and evaluation/storage helpers last; they support correctness/measurement rather than define the core retrieval algorithm.

For every function ask: What does it own/borrow? What input must be valid? What changes on success? What survives failure? What loops determine time? What arrays determine space? Which test exercises its invariant?

## 18. Viva questions with short answers

**Why use LSH?** To reduce cosine comparisons by retrieving likely neighbours from matching signatures, accepting possible recall loss.

**Does the hash table recognize a face?** No. LSH signatures select candidates; cosine scores rank them. Identity confidence requires separately validated truth/policy.

**Why several tables?** Each independently generated table gives another chance for similar vectors to share a bucket.

**Why not compare names?** The query has only a vector. Names/verified identity annotations are not engine inputs.

**Are LSH signatures unique IDs?** No. Many photos intentionally share a signature; that is how candidate buckets form.

**Can different signatures share one physical slot?** Yes; chaining and complete-key comparison resolve ordinary hash-table collisions.

**Why not simply use std::vector or unordered_map?** The course project requires implementing and explaining those structure mechanics ourselves. Selected non-container standard facilities remain permitted.

**Why store indices in buckets?** They compactly reference one immutable gallery, avoiding vector copies and supporting O(1) epoch-stamp access.

**Why Max Heap?** The highest-score remaining candidate is at the root; bottom-up build plus r pops avoids fully sorting all results.

**Is heap build O(n log n)?** Repeated insertion would have that upper bound. Our build uses bottom-up sift-down in O(n).

**Does an exact hit prove the person?** Exact refers to exhaustive numeric ranking, not identity certainty or pixel equality.

**Why can the same query return the same candidates repeatedly?** Same vectors, index normals and deterministic tie rule reproduce the ranking; timing may differ.

**Does r=5 mean only five vectors are compared?** No. All c LSH candidates or all n exact records are scored; only five ranks are returned.

**Is a whole pipeline O(1) because d=128?** No. Scoring n records still grows with n. Keep n, c, K, L and d explicit when explaining work.

**Why Union-Find?** It efficiently maintains components when accepted photo-pair edges are added, with path compression and union-by-size.

**Does Union-Find choose the similarity threshold?** No. It merges accepted edges. Tau is an explicit separately approved input; the current dataset has no supplied tau.

**Can all photos in one component be mutually dissimilar?** Some endpoints can fall below tau because accepted links are transitive. Connectivity does not imply every pair meets the threshold.

**Is grouping already proven correct on this dataset?** Its data-structure/integration mechanics are tested synthetically. Dataset person/group quality remains unverified without labels and explicit tau.

**What does persistent mean?** The process, imported gallery and in-memory index live across requests; the application avoids rebuilding them for each photo.

**What if the worker crashes?** Fail the current query explicitly; Python can start a fresh worker before a later request. Do not silently retry the failed query.

**Why return UNVERIFIED for a near-identical match?** A high cosine or rank does not provide a validated identity decision. Missing identity truth prevents calibrated confidence claims.

**What does 0.854 recall mean?** On the measured validation queries, the average fraction of exact Top-5 gallery Face IDs recovered was 0.854. It does not mean 85.4% person recognition accuracy.

**What is the biggest limitation?** Missing identity truth/calibration; additionally approximate bucket misses, paired/single-seed reduced evaluation, and quadratic pair-bitmap grouping costs.

## 19. Practice exercises

1. Trace size/capacity for nine appends starting from an empty Dynamic Array. Answer: size 9, capacity 16.
2. For signs [0,1,0,1], calculate the packed byte. Answer: 10, because bits 1 and 3 are set.
3. Buckets [0,2,4] and [2,3,4] visit how many entries and yield how many unique candidates? Answer: six visits, four candidates [0,2,4,3].
4. Scores A=0.9, B=0.7, C=0.9 with indices 0,1,2: output first two? Answer: A,C; smaller index wins the tie.
5. After unite(0,1), unite(2,3), unite(1,3), find(3), sketch parent links. Answer: roots merge into 0; find compresses 3 directly to 0.
6. Exact Top-5 [A,B,C,D,E], LSH Top-5 [B,C,F,G,H]: final recall? Answer: 2/5=0.4; Top-1 overlap is zero.
7. Exact median 18 ms, LSH median 12 ms: speedup? Answer: 1.5x. If LSH takes 24 ms instead, 0.75x means slower.
8. Explain why resetting a visited array per query costs O(n), and how epochs avoid that normal reset.
9. Explain why returning r=1 can still produce a predicted group containing 15 photos, when components have been explicitly built.
10. Trace the complete example in [WORKED_EXAMPLE.md](WORKED_EXAMPLE.md) aloud without looking at the answer table.

## 20. A presentation sequence you can rehearse

1. Explain gallery/query and 128-D representations in plain language.
2. Draw Python -> persistent C++ -> photo UI and state responsibilities.
3. Introduce the four custom structures and where they are used.
4. Draw two 2D hyperplanes, calculate bits, show two signature buckets.
5. Trace duplicate candidate indices, epoch marks, cosine scores and heap pops.
6. Contrast LSH candidate scoring with exhaustive exact scoring.
7. Show Union-Find parents, one union and one compression; explain the explicit-tau and transitivity limits.
8. Give complexity from actual loops, then show the measured six-row study/charts.
9. End with the honest current outcome: efficient neighbour retrieval, real image display, tested grouping mechanics, identity validation still blocked.

Use [DSA_VIVA_QUICK_SHEET.md](DSA_VIVA_QUICK_SHEET.md) for revision, [WORKED_EXAMPLE.md](WORKED_EXAMPLE.md) for the board example, [DEMO_GUIDE.md](DEMO_GUIDE.md) for live commands, and the final stage gates for measured evidence. These notes explain the implementation; they do not replace reading and tracing the source yourself.
