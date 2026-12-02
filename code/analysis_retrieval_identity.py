#!/usr/bin/env python3
"""Which episode did a trajectory retrieve?  (offline, stdlib, read-only)

Traces record only (fingerprint, class) per retrieved episode. Episode journals
record the episode but not its source qid. Within one run, the harness appends an
episode to the journal exactly when a trace has acquired_episode=True, in trace
order (pilot.py journal_new after each emit), so the k-th acquiring trace of a
(run, phase) maps to the k-th journal episode of that (run, phase). This script
rebuilds episode -> source qid by that ordering (checked by count equality), then,
for each retrieving trajectory, bounds whether the episode of a target qid was
retrieved:
  lower = a retrieved fingerprint that is UNIQUE in the run's store belongs to target
  upper = some episode sharing a retrieved fingerprint belongs to target
Targets: A4 drift -> the same qid (its own pre-drift episode);
         A1 S2 repeated -> the paired Session-1 qid.
"""
import csv, glob, json, collections, pathlib
REPO = pathlib.Path(__file__).resolve().parent.parent
T = REPO / "traces"
OUT = REPO / "run"; OUT.mkdir(parents=True, exist_ok=True)

def rows(path_glob, **flt):
    out = []
    for f in sorted(glob.glob(str(T / path_glob))):
        for l in open(f):
            if l.strip():
                t = json.loads(l)
                if all(t.get(k) == v for k, v in flt.items()):
                    out.append(t)
    return out

def episode_qids(trace_glob, journal_glob, arm, phase):
    acq = collections.defaultdict(list)
    for t in rows(trace_glob, arm=arm, phase=phase):
        if t["acquired_episode"]:
            acq[t["run_id"]].append(t["qid"])
    eps = collections.defaultdict(list)
    for f in sorted(glob.glob(str(T / journal_glob))):
        for l in open(f):
            if l.strip():
                e = json.loads(l)
                if e["arm"] == arm and e["phase"] == phase:
                    eps[e["run_id"]].append(e["episode"])
    store = {}
    for r in eps:
        assert len(eps[r]) == len(acq[r]), (r, len(eps[r]), len(acq[r]))
        store[r] = list(zip(acq[r], eps[r]))
    return store

def bound(trajs, store, target_of):
    res = collections.Counter()
    eligible_ids = []
    for t in trajs:
        st = store[t["run_id"]]
        tgt = target_of(t["qid"])
        if tgt is None or tgt not in {q for q, _e in st}:
            continue                       # target has no episode in this run's store
        res["eligible"] += 1
        fps = [r["fp"] for r in t.get("retrieved", [])]
        owners = collections.defaultdict(set)
        for q, e in st:
            owners[e["fingerprint"]].add(q)
        hit_upper = any(tgt in owners[fp] for fp in fps)
        hit_lower = any(owners[fp] == {tgt} for fp in fps)
        first = bool(fps) and tgt in owners[fps[0]]
        res["upper"] += hit_upper; res["lower"] += hit_lower; res["first_upper"] += first
    return dict(res)

R = {}
pre = episode_qids("traces_stage2_drift_run*.jsonl", "episodes_stage2_drift_run*.jsonl", "A4", "pre")
R["A4_store_sizes"] = {r: len(v) for r, v in pre.items()}
R["A4_store_distinct_qids"] = {r: len({q for q, _ in v}) for r, v in pre.items()}
dA4 = rows("traces_stage2_drift_run*.jsonl", arm="A4", phase="drift")
R["A4_same_task_retrieval"] = bound(dA4, pre, lambda q: q)
# outcome split: drift tasks whose own pre-drift episode exists in that run vs not
drift = {int(r["qid"]): r for r in csv.DictReader(open(REPO / "data/drift_spec.csv"))}
DEFECT9 = {1025, 1030, 1032, 846, 847, 1157, 862, 1471, 98}
dA0 = {(t["run_id"], t["qid"]): t for t in rows("traces_stage2_drift_run*.jsonl", arm="A0", phase="drift")}
split = collections.defaultdict(lambda: [0, 0, 0])   # n, A4 pass, A0 pass
for t in dA4:
    if t["qid"] in DEFECT9:
        continue
    has = t["qid"] in {q for q, _ in pre[t["run_id"]]}
    s = split["own_episode_in_store" if has else "no_own_episode"]
    s[0] += 1; s[1] += t["pass_original"]; s[2] += dA0[(t["run_id"], t["qid"])]["pass_original"]
R["A4_clean51_by_own_episode (traj, A4 pass, A0 pass)"] = {k: v for k, v in split.items()}

s1 = episode_qids("traces_stage1_A1_run*.jsonl", "episodes_stage1_A1_run*.jsonl", "A1", "S1")
pairs = {int(p["session2_qid"]): int(p["session1_qid"])
         for p in csv.DictReader(open(REPO / "data/splits_repeated.csv"))}
recall = {850, 1326, 1479}
a1s2 = [t for t in rows("traces_stage1_A1_run*.jsonl", arm="A1", phase="S2")]
R["A1_partner_retrieval_all100pairs"] = bound(a1s2, s1, lambda q: pairs[q])
R["A1_partner_retrieval_primary"] = bound([t for t in a1s2 if t["qid"] not in recall], s1, lambda q: pairs[q])
(OUT / "retrieval_identity.json").write_text(json.dumps(R, indent=1))
print(json.dumps(R, indent=1))
