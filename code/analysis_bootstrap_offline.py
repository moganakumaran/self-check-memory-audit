#!/usr/bin/env python3
"""Independent offline recomputation from the stored traces (review audit).

Reads ONLY files in this repository. Executes no SQL,
calls no model, writes only to run/. Stdlib only. Deterministic.

Run:  python3 -I code/analysis_bootstrap_offline.py   (from the repository root)
"""
import csv, glob, json, math, random, statistics, sys, pathlib, collections

REPO = pathlib.Path(__file__).resolve().parent.parent
OUT = REPO / "run"; OUT.mkdir(parents=True, exist_ok=True)
T = REPO / "traces"
SEED = 20261122
NB = 10000

# ---------------------------------------------------------------- loading
def load(pattern, **flt):
    rows = []
    for f in sorted(glob.glob(str(T / pattern))):
        if "starved" in f or "smoke" in f:
            continue
        for line in open(f):
            if not line.strip():
                continue
            t = json.loads(line)
            if all(t.get(k) == v for k, v in flt.items()):
                t["_file"] = pathlib.Path(f).name
                rows.append(t)
    return rows

pairs = list(csv.DictReader(open(REPO / "data/splits_repeated.csv")))
S2 = {int(p["session2_qid"]): p for p in pairs}
RECALL = {q for q, p in S2.items() if float(p["pair_distance"]) < 0.10}
PRIMARY = sorted(q for q in S2 if q not in RECALL)
DB = {int(p["session2_qid"]): p["database"] for p in pairs}
DIST = {q: float(p["pair_distance"]) for q, p in S2.items()}
drift = list(csv.DictReader(open(REPO / "data/drift_spec.csv")))
DRIFT_DB = {int(r["qid"]): r["database"] for r in drift}
DRIFT_SILENT = {int(r["qid"]) for r in drift if r["drift_type"] == "silent"}
DEFECT9 = {1025, 1030, 1032, 846, 847, 1157, 862, 1471, 98}
CLEAN51 = sorted(set(DRIFT_DB) - DEFECT9)

ARMS = {
    "A0": load("traces_stage1_A0_run*.jsonl", arm="A0", phase="S2"),
    "A1": load("traces_stage1_A1_run*.jsonl", arm="A1", phase="S2"),
    "A2": load("traces_stage2_A2_run*.jsonl", arm="A2", phase="S2"),
    "A3": load("traces_stage2_A3_run*.jsonl", arm="A3", phase="S2"),
    "A0NV": load("traces_abl_A0_run*.jsonl", arm="A0", phase="S2"),
    "A1NV": load("traces_abl_A1_run*.jsonl", arm="A1", phase="S2"),
    "A1T": load("traces_mvr_A1T_run*.jsonl", arm="A1-T", phase="S2"),
    "rA0": load("traces_rep_A0_run*.jsonl", arm="A0", phase="S2"),
    "rA1": load("traces_rep_A1_run*.jsonl", arm="A1", phase="S2"),
    "rA3": load("traces_rep_A3_run*.jsonl", arm="A3", phase="S2"),
    "dA0": load("traces_stage2_drift_run*.jsonl", arm="A0", phase="drift"),
    "dA1": load("traces_stage2_drift_run*.jsonl", arm="A1", phase="drift"),
    "dA4": load("traces_stage2_drift_run*.jsonl", arm="A4", phase="drift"),
    "uA0": load("traces_fix_ctrl_run*.jsonl", arm="A0", phase="undrifted"),
}
S1 = {
    "A1": load("traces_stage1_A1_run*.jsonl", arm="A1", phase="S1"),
    "A0": load("traces_stage1_A0_run*.jsonl", arm="A0", phase="S1"),
    "A2": load("traces_stage2_A2_run*.jsonl", arm="A2", phase="S1"),
    "A1NV": load("traces_abl_A1_run*.jsonl", arm="A1", phase="S1"),
    "rA1": load("traces_rep_A1_run*.jsonl", arm="A1", phase="S1"),
    "A4pre": load("traces_stage2_drift_run*.jsonl", arm="A4", phase="pre"),
}

def per_task_runs(rows, key="pass_original"):
    d = collections.defaultdict(list)
    for t in rows:
        if t.get(key) is not None:
            d[t["qid"]].append(1 if t[key] else 0)
    return d

def runmean(rows, key="pass_original"):
    return {q: sum(v) / len(v) for q, v in per_task_runs(rows, key).items()}

# ---------------------------------------------------------------- bootstraps
def pct(sorted_vals, p):
    return sorted_vals[int(p * len(sorted_vals))]

def boot_task(diffs, seed=SEED):
    """Their convention: reseed per contrast, 10k resamples, percentile index int(p*n)."""
    random.seed(seed)
    m = len(diffs)
    means = sorted(sum(diffs[random.randrange(m)] for _ in range(m)) / m for _ in range(NB))
    return pct(means, 0.025), pct(means, 0.975)

def boot_cluster(diff_by_q, db_of, seed=SEED, two_stage=False):
    """Database-cluster bootstrap: resample databases; optionally resample tasks
    within each drawn database (two-stage). Estimate = mean over pooled tasks."""
    rnd = random.Random(seed)
    groups = collections.defaultdict(list)
    for q, d in diff_by_q.items():
        groups[db_of[q]].append(d)
    keys = sorted(groups)
    means = []
    for _ in range(NB):
        pool = []
        for _g in keys:
            g = groups[keys[rnd.randrange(len(keys))]]
            if two_stage:
                pool.extend(g[rnd.randrange(len(g))] for _ in g)
            else:
                pool.extend(g)
        means.append(sum(pool) / len(pool))
    means.sort()
    return pct(means, 0.025), pct(means, 0.975)

def boot_task_and_runs(ra, rb, qs, seed=SEED):
    """Resample tasks, then runs within each task independently per arm: adds the
    within-task run-sampling noise that the task bootstrap conditions on."""
    rnd = random.Random(seed)
    means = []
    for _ in range(NB):
        tot = 0.0
        for _i in qs:
            q = qs[rnd.randrange(len(qs))]
            a, b = ra[q], rb[q]
            ma = sum(a[rnd.randrange(len(a))] for _ in a) / len(a)
            mb = sum(b[rnd.randrange(len(b))] for _ in b) / len(b)
            tot += mb - ma
        means.append(tot / len(qs))
    means.sort()
    return pct(means, 0.025), pct(means, 0.975)

def contrast(xa, xb, qs, key="pass_original", db_of=DB, extra=False):
    """b - a, paired by task over qs."""
    ra, rb = per_task_runs(ARMS[xa], key), per_task_runs(ARMS[xb], key)
    qs = [q for q in qs if q in ra and q in rb]
    diffs = [sum(rb[q]) / len(rb[q]) - sum(ra[q]) / len(ra[q]) for q in qs]
    est = statistics.mean(diffs)
    lo, hi = boot_task(diffs)
    out = {"n_tasks": len(qs), "a": round(statistics.mean(sum(ra[q]) / len(ra[q]) for q in qs), 6),
           "b": round(statistics.mean(sum(rb[q]) / len(rb[q]) for q in qs), 6),
           "diff": est, "ci_task": [lo, hi],
           "runs_per_task": sorted(collections.Counter(len(ra[q]) for q in qs).items()) +
                            sorted(collections.Counter(len(rb[q]) for q in qs).items())}
    if extra:
        dq = dict(zip(qs, diffs))
        out["ci_db_cluster"] = list(boot_cluster(dq, db_of))
        out["ci_db_two_stage"] = list(boot_cluster(dq, db_of, two_stage=True))
        out["ci_task_plus_runs"] = list(boot_task_and_runs(ra, rb, qs))
        out["n_db"] = len({db_of[q] for q in qs})
        # sign test style descriptive: tasks with positive / negative / zero diffs
        out["tasks_pos_neg_zero"] = [sum(d > 0 for d in diffs), sum(d < 0 for d in diffs),
                                     sum(d == 0 for d in diffs)]
    return out

# ---------------------------------------------------------------- pass^k
def passk_contrast(xa, xb, qs, k):
    ra, rb = per_task_runs(ARMS[xa]), per_task_runs(ARMS[xb])
    qs = [q for q in qs if q in ra and q in rb and len(ra[q]) >= k and len(rb[q]) >= k]
    f = lambda r: math.comb(sum(r), k) / math.comb(len(r), k)
    diffs = [f(rb[q]) - f(ra[q]) for q in qs]
    lo, hi = boot_task(diffs)
    return {"n_tasks": len(qs), "diff": statistics.mean(diffs), "ci_task": [lo, hi],
            "a_level": statistics.mean(f(ra[q]) for q in qs), "b_level": statistics.mean(f(rb[q]) for q in qs)}

# ---------------------------------------------------------------- trajectory stats
def traj_stats(rows, qs=None):
    rows = [t for t in rows if qs is None or t["qid"] in qs]
    retrieved_any = sum(1 for t in rows if t.get("retrieved"))
    fp_traj = sum(1 for t in rows if any("stale" in r for r in t.get("retrieved", [])))
    fp_eps = sum(sum(1 for r in t.get("retrieved", []) if "stale" in r) for t in rows)
    eps = sum(len(t.get("retrieved", [])) for t in rows)
    stale_true = sum(sum(1 for r in t.get("retrieved", []) if r.get("stale")) for t in rows)
    empty_sql = sum(1 for t in rows if not (t.get("answer_sql") or "").strip(" ;\n"))
    return {"n": len(rows),
            "mean_tokens": statistics.mean(t["tokens_in"] + t["tokens_out"] for t in rows),
            "mean_tokens_in": statistics.mean(t["tokens_in"] for t in rows),
            "mean_tokens_out": statistics.mean(t["tokens_out"] for t in rows),
            "mean_attempts": statistics.mean(t["n_attempts"] for t in rows),
            "traj_with_retrieval": retrieved_any, "episodes_retrieved": eps,
            "fp_path_traj": fp_traj, "fp_path_episodes": fp_eps, "stale_flag_true": stale_true,
            "empty_or_degenerate_answer_sql": empty_sql,
            "accepted_false": sum(1 for t in rows if not t.get("accepted")),
            "cap_fallback": sum(1 for t in rows if t.get("cap_fallback")),
            "cap_mercy": sum(1 for t in rows if t.get("cap_mercy")),
            "full_3_candidates": sum(1 for t in rows if t["arm"] == "A3" and t["n_attempts"] == 3)}

def acquisition(rows):
    acq = sum(1 for t in rows if t["acquired_episode"])
    unres = sum(1 for t in rows if t["unresolved_failure"])
    # failure EVENTS (exec errors + verifier rejects) vs failing trajectories
    events = sum(sum(1 for a in t["attempts"] if a.get("exec_error") or a.get("verdict") == "revise")
                 for t in rows)
    return {"trajectories": len(rows), "acquired": acq, "unresolved": unres,
            "rate_per_failing_traj": acq / (acq + unres) if acq + unres else None,
            "failure_events": events, "rate_per_failure_event": acq / events if events else None,
            "s1_traj_with_retrieval": sum(1 for t in rows if t.get("retrieved"))}

def episode_journal(pattern, phase):
    cls, sig, per_run = collections.Counter(), collections.Counter(), collections.Counter()
    eps = []
    for f in sorted(glob.glob(str(T / pattern))):
        for line in open(f):
            if not line.strip():
                continue
            e = json.loads(line)
            if e["phase"] != phase:
                continue
            ep = e["episode"]; eps.append((e["run_id"], ep))
            cls[ep["failure_class"]] += 1
            s = ep["error_signature"]
            sig["verifier-reject (sentinel string)" if s.startswith("verifier rejected") else
                ("timeout ('interrupted')" if s == "interrupted" else "other exec error: " + s[:40])] += 1
            per_run[e["run_id"]] += 1
            versions = ep.get("schema_version")
    return {"n": len(eps), "failure_class": dict(cls), "signature_kind": dict(sig),
            "per_run": dict(sorted(per_run.items())),
            "schema_versions": dict(collections.Counter(ep.get("schema_version") for _r, ep in eps))}, eps

# ---------------------------------------------------------------- run
R = {"provenance": {"repo_commit": "10c9888cab60e5925e9e01aea0253563cd6903b1", "seed": SEED,
                    "resamples": NB, "python": sys.version.split()[0]}}
R["denominators"] = {"pairs": len(pairs), "recall_control": sorted(RECALL), "primary": len(PRIMARY),
                     "drift": len(DRIFT_DB), "drift_silent": len(DRIFT_SILENT),
                     "clean51": len(CLEAN51), "clean_silent": len(DRIFT_SILENT & set(CLEAN51)),
                     "trajectories": {k: len(v) for k, v in ARMS.items()},
                     "primary_trajectories": {k: sum(1 for t in v if t["qid"] in set(PRIMARY))
                                              for k, v in ARMS.items() if not k.startswith(("d", "u"))}}
C = R["contrasts_original"] = {}
for a, b, ex in [("A0", "A1", True), ("A0", "A2", True), ("A1", "A2", False), ("A0", "A3", True),
                 ("A1", "A3", False), ("A0NV", "A3", True), ("A0NV", "A0", True), ("A1NV", "A1", False),
                 ("A0NV", "A1NV", True), ("A0NV", "A1T", True), ("A1NV", "A1T", False),
                 ("rA0", "rA1", True), ("rA0", "rA3", False), ("rA1", "rA3", False)]:
    C[f"{b}-{a}"] = contrast(a, b, PRIMARY, extra=ex)
# distance tertiles (their cut convention)
ds = sorted(DIST[q] for q in PRIMARY); t1, t2 = ds[len(ds) // 3], ds[2 * len(ds) // 3]
R["tertiles"] = {"cuts": [t1, t2]}
for name, sel in [("near", lambda d: d <= t1), ("mid", lambda d: t1 < d <= t2), ("far", lambda d: d > t2)]:
    R["tertiles"][name] = contrast("A0", "A1", [q for q in PRIMARY if sel(DIST[q])])
# drift (original labels as recorded at run time, 10 s limit -- NOT the A16 90 s rescoring)
D = R["drift_original_as_recorded"] = {}
for qs_name, qs in [("all60", sorted(DRIFT_DB)), ("clean51", CLEAN51),
                    ("clean_silent", sorted(DRIFT_SILENT & set(CLEAN51)))]:
    for a, b in [("uA0", "dA0"), ("dA0", "dA1"), ("dA0", "dA4"), ("dA1", "dA4")]:
        D[f"{qs_name}:{b}-{a}"] = contrast(a, b, qs, db_of=DRIFT_DB)
# pass^k
P = R["passk_original"] = {}
for a, b, qs in [("A0", "A1", PRIMARY), ("rA0", "rA1", PRIMARY), ("dA0", "dA4", CLEAN51)]:
    for k in (2, 4):
        P[f"{b}-{a}:k{k}"] = passk_contrast(a, b, qs, k)
# trajectory-level stats
R["trajectory_stats_all400"] = {k: traj_stats(v) for k, v in ARMS.items()}
R["trajectory_stats_primary"] = {k: traj_stats(v, set(PRIMARY)) for k, v in ARMS.items()
                                 if not k.startswith(("d", "u"))}
R["acquisition"] = {k: acquisition(v) for k, v in S1.items()}
R["journal_A1_S1"], A1eps = episode_journal("episodes_stage1_A1_run*.jsonl", "S1")
R["journal_A2_S1"], _ = episode_journal("episodes_stage2_A2_run*.jsonl", "S1")
R["journal_rep_A1_S1"], _ = episode_journal("episodes_rep_A1_run*.jsonl", "S1")
R["journal_A4_pre"], A4eps = episode_journal("episodes_stage2_drift_run*.jsonl", "pre")
R["journal_A1_drift"], _ = episode_journal("episodes_stage2_drift_run*.jsonl", "drift")
# A4: is the stale store made of the SAME drift tasks? (intent == drift-task question)
q_of = {}
for t in S1["A4pre"]:
    pass
dev_q = {}
for t in ARMS["dA4"]:
    dev_q.setdefault(t["qid"], None)
R["A4_store_same_task_note"] = ("A4 'pre' phase runs the 60 drift tasks themselves on the original DBs "
                                "(pilot.py drift branch); the frozen store therefore holds episodes of "
                                "the identical questions later asked on the drifted DBs.")
R["A4_pre_qids_equal_drift_qids"] = sorted({t["qid"] for t in S1["A4pre"]}) == sorted(DRIFT_DB)
# Wilson for episode precision 24/100 and 21/62
def wilson(k, n, z=1.959964):
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [c - h, c + h]
R["wilson"] = {"24/100": wilson(24, 100), "21/62": wilson(21, 62), "18/62": 18 / 62, "21/62": 21 / 62}

def r6(o):
    if isinstance(o, float): return round(o, 6)
    if isinstance(o, dict): return {k: r6(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [r6(v) for v in o]
    return o
(OUT / "recompute.json").write_text(json.dumps(r6(R), indent=1))
print("wrote", OUT / "recompute.json")
