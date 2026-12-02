#!/usr/bin/env python3
"""Episode precision re-derived offline (stdlib, read-only).
An episode's remediation_sql is the acquiring Session-1 trajectory's answer_sql
(pilot.py run_task: remediation_sql=answer_sql), so 'remediation reproduces its own
task's gold result under the study scorer' == that trajectory's recorded pass flag.
Also: the descriptive downstream split (S2 task whose paired S1 episode is correct /
incorrect, same run), and the verifier-reject 'failed SQL' sub-question cannot be
answered offline (failed_sql was never scored)."""
import csv, json, glob, pathlib, collections, statistics, random
REPO = pathlib.Path(__file__).resolve().parent.parent; T = REPO / "traces"
OUT = REPO / "run"; OUT.mkdir(parents=True, exist_ok=True)
def rows(g, **f):
    out = []
    for p in sorted(glob.glob(str(T / g))):
        for l in open(p):
            if l.strip():
                t = json.loads(l)
                if all(t.get(k) == v for k, v in f.items()): out.append(t)
    return out
s1 = [t for t in rows("traces_stage1_A1_run*.jsonl", arm="A1", phase="S1") if t["acquired_episode"]]
R = {"episodes": len(s1),
     "precision_original": sum(t["pass_original"] for t in s1),
     "with_corrected_label(full-file basis, run-time)": sum(t["pass_corrected"] is not None for t in s1),
     "precision_corrected_fullbasis": sum(bool(t["pass_corrected"]) for t in s1 if t["pass_corrected"] is not None),
     "precision_original_on_corrected_subset": sum(t["pass_original"] for t in s1 if t["pass_corrected"] is not None)}
# episode kind x correctness
kind = collections.Counter()
for t in s1:
    first_fail = next(a for a in t["attempts"] if a["exec_error"] or a["verdict"] == "revise")
    k = "verifier-reject" if first_fail["exec_error"] is None else "exec-error"
    kind[(k, bool(t["pass_original"]))] += 1
R["kind_x_correct_original"] = {f"{k}|{'correct' if c else 'incorrect'}": n for (k, c), n in kind.items()}
# downstream: S2 task paired with an S1 task that acquired an episode in the same run
pairs = {int(p["session2_qid"]): int(p["session1_qid"]) for p in csv.DictReader(open(REPO / "data/splits_repeated.csv"))}
recall = {850, 1326, 1479}
ep = {(t["run_id"], t["qid"]): bool(t["pass_original"]) for t in s1}
a1 = {(t["run_id"], t["qid"]): t for t in rows("traces_stage1_A1_run*.jsonl", arm="A1", phase="S2")}
a0 = {(t["run_id"], t["qid"]): t for t in rows("traces_stage1_A0_run*.jsonl", arm="A0", phase="S2")}
for label, want in (("paired_episode_correct", True), ("paired_episode_incorrect", False)):
    keys = [(r, q) for (r, q) in a1 if q not in recall and ep.get((r, pairs[q])) is want]
    R[label] = {"trajectories": len(keys), "tasks": len({q for _r, q in keys}),
                "A1_pass": statistics.mean(a1[k]["pass_original"] for k in keys),
                "A0_pass_same_run": statistics.mean(a0[k]["pass_original"] for k in keys)}
(OUT / "episode_precision.json").write_text(json.dumps(R, indent=1))
print(json.dumps(R, indent=1))
