# When the Self-Check Writes the Memory

**An Attempt-Matched, Dual-Label Audit of Episodic Repair Memory for a Text-to-SQL Agent**

Mogana Kumaran Sivaraman, Independent Researcher, San Francisco, CA, USA

This is the reproducibility package for the paper, which is prepared for PVLDB Vol. 20 (Experiment, Analysis & Benchmark track). It holds the manuscript, the frozen protocol with its dated amendments (A1–A18), the harness, the task splits, every run trace, and the analysis code that produces each reported number.

## What the study shows

An LLM agent answers BIRD Dev questions in SQL. It stores its own repairs: the ones that executed and passed its own self-verifier, with no gold or human check. That memory is compared with a no-memory baseline. The comparison is attempt-matched, with full token accounting, on original and corrected labels (Jin et al.).

| Finding | Number |
|---|---|
| Who wrote the store | 85 of 100 episodes came from the self-verifier, which sees no schema |
| How good the store is (post-hoc audit) | 24 of 100 episodes reproduce their own task's gold result. In 21, a correct query was stored as the "failure" with a wrong "fix" (4 the other way) |
| Primary contrast: memory − no memory (gpt-5-mini, 97 tasks, 4 runs) | −1.8 points (95% CI −5.7…+2.1). The two-stage upper limit is +3.4 |
| Paired-neighbour gold SQL injected (A17) | +2.6 (−0.8…+6.4) |
| Irrelevant episodes injected (A17 placebo) | +2.1 (−0.8…+5.2) |
| Self-accepted question–SQL examples (A18) | 0.0 (−5.2…+5.2) |
| Memory without the evidence hint (A18) | +1.0 (−5.2…+6.7) |
| Memory written by a schema-aware verifier (A18) | −3.1 (−7.2…+1.0). That store is 19% correct (6 of 31) |
| The self-verifier itself | Lowers accuracy by 8.5 points (post hoc). With the schema, it raises accuracy by 9.3 (A18) |
| Generate-and-select's apparent win | +9.8 points, but only +1.3 against a verifier-matched baseline (post hoc) |
| Open-model replication (Qwen2.5-Coder-32B) | 0.0 (−4.6…+4.6) |
| Drift (frozen 60-task analysis) | −8.3 points, not significant. On 51 valid tasks (post hoc), −11.3, Holm p = 0.11 |

These results bound memory written by this self-verifier. They do not show that memory cannot help.

## Layout

| Folder | Contents |
|---|---|
| `paper/` | `manuscript.docx`, the submitted manuscript |
| `protocol/` | The frozen protocol with amendments A1–A18, the substrate specification and the power analysis |
| `code/` | The harness (`pilot.py`, `pilot_lib.py`), split and drift builders, arm-block builders, dry runs and all analysis scripts. `code/README.md` maps each file to the paper |
| `data/` | Frozen splits, the task manifest, the A17 and A18 injection blocks and pools, and the drift-adjusted gold SQL. See `data/README.md` |
| `traces/` | Every trajectory and episode journal behind the paper (about 12 MB of JSON Lines) |
| `results/` | The analysis outputs the paper quotes, as JSON |

## Reproducing the numbers

```
./reproduce.sh                              # tier 1: stored traces only, standard-library Python
./reproduce.sh /path/to/datasets            # tier 2: also re-executes stored SQL (BIRD dev + Jin et al.)
./reproduce.sh /path/to/datasets /path/to/fanout   # also the BIRD-FanOut cross-check (Appendix A.3)
```

The script builds a flat working folder, `run/`, in the layout the harness expects. It runs every analysis and compares each regenerated output with the committed copy in `results/`. Install `matplotlib` to regenerate the figures too; Figure 2 regenerates byte-identical to the manuscript's.

- **Tier 1** needs only Python 3. It covers the primary contrast and all bootstraps (task, database-cluster, two-stage). It also covers the verifier ablation, the store transplant, the replication, pass^k, store precision, the retrieval-rank bounds and the power analysis.
- **Tier 2** needs the BIRD dev databases and Jin et al.'s corrections, laid out as `data/README.md` describes. It covers every corrected-label contrast, the official-evaluator check, the A17 and A18 arms, exact tests, Holm adjustment and cost per correct answer.
- **Expected result:** on the author's machine, all outputs regenerated identically. Four differ only in wall-clock timings or in run-time spend-ledger snapshots, and the comparison reports those separately.

Re-running the experiments themselves needs API access to `gpt-5-mini-2025-08-07` (OpenAI) and `Qwen2.5-Coder-32B-Instruct` (OpenRouter). It also needs the BIRD databases. Every run used a pre-set budget cap, recorded in the protocol amendments. The A17 and A18 runs use `pilot_lib.call_openai_direct` and `call_openai_direct_a18`, which read `OPENAI_API_KEY` from the environment.

## Known gaps

These are disclosed in the paper (§3, §7 and Artifact availability) and repeated here.

1. **Drifted databases are not released.** `build_drift.py` needs an earlier manifest (`manifest_v1.csv`) that is not included. So the two drift re-scoring scripts (`analysis_a16_drift_p90.py`, `mvr_analysis6_rescore.py`) cannot be re-run. Their outputs are committed in `results/`.
2. **The main-study generate-and-select code was superseded.** The released `run_task_a3` is the later version with a whole-trajectory cap (Amendments A10 and A13).
3. **The embedding backend for the main-study runs was not logged.** It was a local embedding model or a hashed term-frequency fallback. The A18 runs pin and record the fallback (`embed_mode` in each trace).
4. **Hand-coded failure-class labels are not released.** These are the labels behind the §3.5 taxonomy and the §3.2 recurrence coding (25.4% against 17.5% chance), so those two numbers cannot be recomputed here.
5. **Run-time spend-ledger snapshots are not released.** The spend values are recorded in the committed results JSONs, and the paper reports the costs.
6. **Third-party lists are not redistributed.** Mahran's BIRD-FanOut lists are needed only for `fanout_crosscheck.py`.
7. **Scoring uses wall-clock limits.** One generate-and-select margin (q356) is sensitive to machine load (Appendix A.2).

## Licenses

Code is MIT (see `LICENSE`). The manuscript, protocol and figures are © the author, released for scholarly use with attribution. BIRD and Jin et al.'s corrected labels are third-party works; their databases are not redistributed here. Several derived files in `data/` and `results/` quote BIRD questions and gold SQL, or Jin et al.'s corrected SQL. These are shared under CC BY-SA 4.0 with attribution to those sources (see `data/README.md`).

## Citation

See `CITATION.cff`.
