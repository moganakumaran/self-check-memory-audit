# Data

| File | Contents |
|---|---|
| `splits_repeated.csv` | The structurally paired split: 100 Session-1/Session-2 pairs with distances. The 3 recall-control pairs are excluded from the primary metric |
| `drift_spec.csv` | The 60 drift tasks: operator, silent or overt, drifted database path, drift-adjusted gold SQL |
| `manifest_v2.csv` | The frozen task manifest with label status and split assignment. It quotes BIRD questions and gold SQL, and Jin et al.'s corrected SQL |
| `a16_drift_adjusted_sqlonly_golds.jsonl` | Jin et al.'s SQL-only corrected golds for the drift tasks, adjusted to each drifted schema. This is the scoring basis of §5.6 |
| `mvr_drift_adjusted_corrected_golds.jsonl` | The earlier adjustment from the full-corrections file, kept for Appendix A.1 |
| `pathb_blocks.jsonl` | The A17 injection blocks (sha256 in the protocol). A5 blocks contain BIRD gold SQL by design |
| `a18_examples.jsonl` | The A18 example pool: question and SQL the agent itself accepted (no gold; sha256 in the protocol) |

## Third-party sources
- **BIRD** (Li et al., 2023), dev split `dev_20240627`. Download `dev.zip` from bird-bench.github.io (SHA256 `cdd6d19faeb45a23970b98d3ef6c40a87987c95459c2cf12076897a60cf5a630`) and unpack it to `datasets/bird/dev_20240627/`, so that `dev.json` and `dev_databases/` sit there.
- **Corrected labels** (Jin et al., 2026, arXiv:2601.08778), released under CC BY-SA 4.0. Place their repository's `data/` folder at `datasets/jin_corrected/text_to_sql_benchmarks/data/`. The paper uses the SQL-only file `arcwise_plat_sql_only_with_diff.json`. `analysis_jin_full_diff.py` also reads `arcwise_plat_full_with_diff.json`.
- **BIRD-FanOut lists** (Mahran, 2026). These are needed only for `fanout_crosscheck.py`, which expects `bird_fanout_june2024_subset.jsonl` and `bird_fanout_dev20251106_subset.jsonl`.

The files above that quote BIRD or Jin et al. text are shared under CC BY-SA 4.0 with attribution to those sources. The BIRD databases are not redistributed.
