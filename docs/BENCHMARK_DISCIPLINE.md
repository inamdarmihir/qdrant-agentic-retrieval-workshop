# Benchmark & Evaluation Discipline

Coding agents write clean-looking benchmark scripts that fail quietly. Enforce these six rules in `AGENTS.md` and CI:

1. **No synthetic documents (`# A`):** Fake Zipfian/repeated text makes sparse tricks look artificially strong. Always benchmark on real corpora (or fixed workshop artifacts for schema drills).
2. **Wait for `CollectionStatus.GREEN` (`# B`):** Bulk upserts return HTTP 200 while segment optimisation and HNSW graph construction continue in the background. Timing before `GREEN` measures the optimiser queue, not search.
3. **Separate cold and warm passes (`# C`):** Disk-backed or `cold` memory-tier vectors pay OS page-cache faults on query 1. Run explicit warm-up passes and report cold vs. warm separately.
4. **Report server time + fixed-rate p50/p99 (`# D`):** A closed-loop client pauses while waiting for each response (coordinated omission), hiding tail stalls. Log Qdrant server-side time alongside client `p50` and `p99`.
5. **Enforce strict dev vs. held-out split (`# E`):** Tune fusion (`DBSF` / `RRF k`, candidate depths) on `dev.json` only. Freeze one winner and score `heldout.json` **once** beside dense-only and BM25-only baselines with paired bootstrap 95% confidence intervals (`qdrant_workshop.paired_interval`).
6. **Persist raw per-query rows (`# F`):** Save JSONL/CSV rows (`query_id`, `ndcg`, `client_ms`, `server_s`, `ids`) to `results/` so re-analysis never requires re-running experiments.

Further reading: [Can Your Agent Be Trusted On Benchmarks?](https://qdrant.tech/blog/agentic-benchmarking/) · [Agentic Benchmark Checklist (ABC), arXiv:2507.02825](https://arxiv.org/abs/2507.02825).
