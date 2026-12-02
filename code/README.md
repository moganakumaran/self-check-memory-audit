# Code

Every script runs from the flat `run/` folder that `../reproduce.sh` builds. Section numbers refer to the manuscript.

## Harness and substrate
| File | Role |
|---|---|
| `pilot.py` | The base agent and every arm: A0–A4, the A14 verifier-off ablation, the A15 transplant (A1-T), A17 (A0c, A5, A6) and A18 (A0c2, A7, A0-NH, A1-NH, A0-SV, A1-SV) (§3.3) |
| `pilot_lib.py` | Model callers with budget ledgers, read-only SQL execution, the scorer `results_equal`, embeddings, and the `EpisodeStore` that enforces the no-gold acquisition rule (§3.4) |
| `build_manifest.py` | Task manifest and label status (§3.1) |
| `build_splits.py` | The structurally paired split (§3.2) |
| `build_drift.py`, `build_drift_lib.py`, `fix_drift_silent.py` | The drift split (§3.2). This needs `manifest_v1.csv`, which is not released (README, Known gaps) |
| `pathb_blocks.py` | The A17 injection blocks (`data/pathb_blocks.jsonl`) |
| `a18_pool.py` | The A18 example pool (`data/a18_examples.jsonl`), built from stored traces with no gold |
| `dry_run*.py` | The four dry runs behind the failure taxonomy and the power analysis base rates (§3.5, §4) |
| `power_analysis.py` | Simulation-based power analysis (§4) |

## Analyses (tier 1: stored traces only)
| File | Output | Paper |
|---|---|---|
| `analysis_stage1.py` | `pilot_stage1_results.json` | §5.1 primary contrast, tokens, acquisition |
| `analysis_stage2.py` | `pilot_stage2_results.json` | §5.4 generic memory, §5.5 generate-and-select, §5.6 drift arms |
| `analysis_rep.py` | `pilot_rep_results.json` | §5.7 replication |
| `analysis_a14.py` | `a14_results.json` | §5.2 verifier ablation, §5.6 undrifted control |
| `analysis_a15.py` | `mvr_a15.json` | §5.2 store transplant |
| `mvr_analysis5_changed_gold.py` | `mvr_analysis5.json` | §3.1 changed-gold accounting, §5.1 dilution check |
| `analysis_b02_subset.py` | `b02_subset_results.json` | §5.5 identical 49 tasks |
| `fanout_split.py`, `fanout_crosscheck.py` | `fanout_*_results.json` | Appendix A.3. The cross-check needs third-party lists |
| `analysis_fixes.py` | `fixes_results.json` | §5.8 pass^k, §5.4 fingerprint retrieval rates |
| `analysis_narrative_numbers.py` | `narrative_numbers_results.json` | Tertiles (§5.1), verifier-off retrieval counts (§5.2) |
| `analysis_bootstrap_offline.py` | `recompute.json` | Task, database-cluster and two-stage bootstraps (§4, §5.1, §5.3) |
| `analysis_episode_precision.py` | `episode_precision.json` | Store precision and Wilson intervals (§5.1, §7, Appendix A.4) |
| `analysis_retrieval_identity.py` | `retrieval_identity.json` | Partner-retrieval bounds (§7, Appendix A.4) |

## Analyses (tier 2: re-execute stored SQL)
| File | Output | Paper |
|---|---|---|
| `analysis_a16_sqlonly_repeated.py` | `a16_sqlonly_results.json`, `a16_sqlonly_golds.json` | All corrected-label contrasts (§5) |
| `analysis_jin_full_diff.py` | `jin_full_diff_results.json` | §3.1 counts (184 and 220) |
| `analysis_a17_exec.py` | `a17_exec_results.json` | Official evaluator (§4), the label difference-in-differences (§5.5), inverted episodes (§5.1) |
| `analysis_pathb.py` | `pathb_results.json` | §5.3 A17 arms |
| `analysis_rev4.py` | `rev4_stats.json` | Task-plus-runs bootstrap, exact sign-flip tests, Holm, cost per correct answer, rank table (§4, §5.1, Appendix A.4, A.6) |
| `analysis_a18.py` | `a18_results.json` | §5.3 A18 arms, A1-SV store precision |

## Tier 3 (not runnable from this release)
`analysis_a16_drift_p90.py` and `mvr_analysis6_rescore.py` re-score the drift split on the drifted databases (§5.6, Appendix A.1). Their outputs (`a16_analysis_drift.json`, `a16_drift_results.json`, `mvr_analysis6.json`) are committed.

## Figures
`make_figures_a17.py` writes `fig1-drift.png` and `fig2-forest.png` (Figures 1 and 2) from the result files.

## Release changes against the run-time code
- `analysis_a14.py`, `analysis_a15.py` and `analysis_rep.py` read run-time spend ledgers that were never released. They now report that, instead of failing.
- `analysis_rep.py` derives the replication cap from the traces when the cap file is absent. The value equals the recorded 1,614.
- The figure labels follow the manuscript's terms.

No change affects a reported number.
