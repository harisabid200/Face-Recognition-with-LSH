# Reduced Stage 8 evaluation

Three paired K/L settings, two image-disjoint query splits, seed 1; first 100 accepted queries per split. Full frozen gallery. 20 warm-ups and three timed passes. Exact baselines are reused. This limited comparison cannot isolate the independent effect of K or L or measure seed variation.

| K | L | split | Final Recall@5 | Candidate Recall@5 | Top-1 overlap | C++ ms | Exact ms | Speedup |
|---|---|---|---|---|---|---|---|---|
|4|1|validation|0.5940|0.5940|0.6400|11.000|16.001|1.455|
|4|1|test|0.5580|0.5580|0.6500|8.998|17.027|1.892|
|8|4|validation|0.8540|0.8540|0.8700|9.428|16.001|1.697|
|8|4|test|0.8380|0.8380|0.9000|9.999|17.027|1.703|
|16|16|validation|0.8480|0.8480|0.8900|5.999|16.001|2.667|
|16|16|test|0.8500|0.8500|0.9100|6.004|17.027|2.836|

Recall measures exact Face ID neighbour overlap, not person accuracy. All speedups, including any below one, are retained. The frontier is selected from validation only; no runtime default is selected. See summary.csv for p95, work counts and build/storage components.

Storage is accounted C++ capacity, excluding allocator/alignment overhead, opaque string allocations, process RAM and transient reallocations. Gallery, index and scratch are separate.

Identity accuracy, calibrated rejection and real group quality remain blocked without verified labels. Dataset grouping remains blocked by deferred tau (D-119). Synthetic Union-Find tests provide structural evidence only.
