#!/usr/bin/env bash
# Reproduce the paper's numbers from the released traces.
#   ./reproduce.sh                                # tier 1 only: stored traces, no SQL execution
#   ./reproduce.sh /path/datasets                 # tiers 1-2: also re-executes stored SQL
#   ./reproduce.sh /path/datasets /path/fanout    # also the BIRD-FanOut cross-check (Appendix A.3)
# The datasets directory must contain bird/dev_20240627/ (dev.json, dev_databases/) and
# jin_corrected/text_to_sql_benchmarks/data/ (see data/README.md).
# Every output is written under run/ and compared with the committed copy in results/.
set -u
cd "$(dirname "$0")"
ROOT=$(pwd); RUN="$ROOT/run"
rm -rf "$RUN"; mkdir -p "$RUN"
for f in code/*.py data/* traces/*; do ln -s "$ROOT/$f" "$RUN/$(basename "$f")"; done
cp results/*.json "$RUN/"; touch -t 200001010000 "$RUN"/*.json   # inputs for later scripts; re-runs overwrite them
[ $# -ge 1 ] && ln -s "$(cd "$1" && pwd)" "$RUN/datasets"
[ $# -ge 2 ] && for f in "$2"/bird_fanout_*_subset.jsonl; do ln -s "$f" "$RUN/"; done
PY=${PYTHON:-python3}
run() { printf '%-40s' "$1"; if (cd "$RUN" && "$PY" "$1" > "logs_${1%.py}.txt" 2>&1); then echo ok; else echo "FAILED (see run/logs_${1%.py}.txt)"; fi; }
echo "== Tier 1: offline (stored traces only)"
for s in analysis_stage1.py analysis_stage2.py analysis_rep.py analysis_a14.py analysis_a15.py \
         mvr_analysis5_changed_gold.py analysis_b02_subset.py fanout_split.py \
         analysis_fixes.py analysis_narrative_numbers.py power_analysis.py \
         analysis_bootstrap_offline.py analysis_episode_precision.py analysis_retrieval_identity.py; do run "$s"; done
if ls "$RUN"/bird_fanout_*_subset.jsonl >/dev/null 2>&1; then run fanout_crosscheck.py
else echo "   (fanout_crosscheck.py skipped: needs Mahran's BIRD-FanOut lists, see data/README.md)"; fi
if [ -e "$RUN/datasets" ]; then
  echo "== Tier 2: re-executes stored SQL against BIRD dev and Jin et al.'s SQL-only corrections"
  for s in analysis_a16_sqlonly_repeated.py analysis_jin_full_diff.py analysis_a17_exec.py analysis_pathb.py \
           analysis_rev4.py analysis_a18.py; do run "$s"; done
else
  echo "== Tier 2 skipped (no datasets directory given)"
fi
echo "== Tier 3 skipped: analysis_a16_drift_p90.py and mvr_analysis6_rescore.py need the drifted databases,"
echo "   which are not in this release (see README, 'Known gaps')."
if "$PY" -c "import matplotlib" 2>/dev/null; then echo "== Figures"; run make_figures_a17.py; fi
echo "== Comparison with committed results/"
"$PY" - "$ROOT" <<'PYEOF'
import json, pathlib, sys
root = pathlib.Path(sys.argv[1]); run = root / "run"
VOLATILE = ("seconds", "latency", "spend")       # wall-clock timings and run-time ledger snapshots
def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if not any(w in k.lower() for w in VOLATILE)}
    if isinstance(x, list):
        return [strip(v) for v in x]
    return x
same = vol = diff = 0
for f in sorted((root / "results").glob("*.json")):
    r = run / f.name
    if r.stat().st_mtime < 1e9:
        continue                                   # still the stale copy: not regenerated in this run
    a, b = json.loads(f.read_text()), json.loads(r.read_text())
    if a == b:
        same += 1; print(f"  identical                         {f.name}")
    elif strip(a) == strip(b):
        vol += 1; print(f"  identical except timings/ledger   {f.name}")
    else:
        diff += 1; print(f"  DIFFERENT                         {f.name}")
print(f"regenerated: {same} identical, {vol} identical except timing/ledger fields, {diff} different")
PYEOF
