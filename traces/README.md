# Traces

Each `traces_*.jsonl` line is one trajectory. Its fields include arm, run, phase, task, attempts, tokens, retrieval metadata, the final SQL and its pass flags. Each `episodes_*.jsonl` line is one stored episode, written when it was acquired.

| Prefix | Run |
|---|---|
| `stage1_A0`, `stage1_A1` | Main study, primary contrast (Session 1 and Session 2) |
| `stage2_A2`, `stage2_A3`, `stage2_drift` | Generic memory, generate-and-select, drift split |
| `rep_A0`, `rep_A1`, `rep_A3` | Replication on Qwen2.5-Coder-32B. `rep_A3_starved` is the discarded first A3 run (Amendment A13), excluded from analysis |
| `abl_A0`, `abl_A1`, `fix_ctrl` | Amendment A14: verifier-off ablation and the undrifted drift control |
| `mvr_A1T` | Amendment A15 store transplant |
| `pathb_*` | Amendment A17 arms, sharded; `pathb_smoke` is its smoke run |
| `a18_s1_*`, `a18_s2_*`, `a18smoke_*` | Amendment A18: Session 1 for A1-SV, the six Session-2 arms, and the smoke run. `pilot_spend_a18.json` is the A18 ledger |
| `dry_run_traces*` | The four dry runs (§3.5) |

Development smoke runs from before the frozen study are left out. They remain in the history of the earlier artifact repository.
