"""QA loop, round 2: watch -> sort -> explain -> prove -> learn -> forget. One function per stage.
Recorded runs stand in for live runs and reruns. Only prove() reads pass/fail.
usage: python3 -B loop.py [runs2.pkl] [sums.json]      (demo case, then old loop against new loop)"""
import collections, itertools, json, os, pickle, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prove import table, _prepare, _decide

KINDS = ("model", "instructions", "way of working"); SEE = ("slow", "many calls", "repeats itself", "tool errors", "context bloat", "gives up")
TRANSFER, LAM, TOP, RERUNS, ORDERS = "transfer_to_human_agents", 1.0, 22, 48, 200   # not tuned

def numbers(r):
    ag = [c for c in r["calls"] if c[0] == "assistant"]; err = sum(x[2] for x in r["results"]); give = sum(c[1] == TRANSFER for c in ag)
    r["see"] = [r["seconds"], len(ag), len(ag) - len({c[1:] for c in ag}), err, r["context"], give]
    r["num"] = [r["seconds"], len(ag), len(r["calls"]) - len(ag), len(r["calls"]) - len(set(r["calls"])), err, r["context"], give]
    r["tools"] = {c[1] for c in r["calls"]}; r["n"] = collections.Counter(c[1] for c in r["calls"])

def watch(before, after):
    """Flag a run when it is worse than 95% of the runs before the update. Returns (runs x categories) for both sides."""
    cut = np.maximum(np.percentile([r["see"] for r in before], 95, axis=0), 0); cut[5] = 0
    f = lambda R: np.array([r["see"] for r in R]) > cut
    return f(before), f(after)

def sort(before, after, flags):
    """Name = the step this run lacks that >=80% of normal runs do. Normal = same job, BEFORE the update, no transfer.
    Returns one name per after run: a tool, 'unknown' (flagged, no name) or None (nothing found)."""
    N = collections.defaultdict(list)
    for r in before:
        if TRANSFER not in r["tools"]: N[r["job"]].append(r["tools"])
    share = {j: collections.Counter(t for s in v for t in s) for j, v in N.items()}
    def name(r, flagged):
        c = [(k / len(N[r["job"]]), t) for t, k in share.get(r["job"], {}).items() if k / len(N[r["job"]]) >= .8 and t not in r["tools"]]
        return max(c)[1] if c else "unknown" if flagged else None
    return [name(r, f) for r, f in zip(after, flags.any(1))]

def rows(sums, before, runs):
    """What the model sees: each run's numbers and tool shares, minus the same job before the update, plus a constant."""
    feat = lambda r: r["num"] + [r["n"][t] / max(len(r["calls"]), 1) for t in sums["tools"]]
    base = collections.defaultdict(list)
    for r in before: base[r["job"]].append(feat(r))
    base = {j: np.mean(v, 0) for j, v in base.items()}
    x = (np.array([feat(r) - base[r["job"]] for r in runs])) / sums["scale"]
    return np.c_[x, np.ones(len(x))]

def new_sums(runs):
    """Empty memory. Tool list and scale are fixed once, from unlabelled runs."""
    tools = [t for t, _ in collections.Counter(c[1] for r in runs for c in r["calls"]).most_common(TOP)]
    X = np.array([r["num"] + [r["n"][t] / max(len(r["calls"]), 1) for t in tools] for r in runs], float); d = X.shape[1] + 1
    return dict(tools=tools, scale=X.std(0) + 1e-9, G=np.zeros((d, d)), C=np.zeros((d, 3)), learned=0)

def explain(sums, seen, suspects):
    """Order the suspects by the running-sums model. seen = mean row of the flagged runs. No stored runs. Ties keep the given order."""
    s = seen @ np.linalg.solve(sums["G"] + LAM * np.eye(len(seen)), sums["C"])
    return sorted(suspects, key=lambda k: -s[KINDS.index(k)])

def prove(A, B, C, jobs, rng):
    """Undo 1 change on 48 jobs, 1 rerun each. A/B/C = pass tables before / after / undone. Returns verdict and the jobs the undo helped."""
    order, a, b, y = _prepare(A, B, C, rng); u = order[:RERUNS]
    v = _decide(y[u] - b[u], (a[u] - b[u]).mean(), 1.645)[0] or "not enough evidence"
    return v, {jobs[i] for i in u if y[i] > b[i]}

def lesson(sums, before, after, proved):
    """What 1 proved case adds: after runs of the helped jobs = that kind, before runs of those jobs = nothing."""
    k, helped = proved; y = np.eye(3)[KINDS.index(k)]
    xa = rows(sums, before, [r for r in before if r["job"] in helped]); xb = rows(sums, before, [r for r in after if r["job"] in helped])
    return xa.T @ xa + xb.T @ xb, np.outer(xb.sum(0), y)

def learn(sums, add):
    sums["G"] += add[0]; sums["C"] += add[1]; sums["learned"] += 1

def forget(sums, path, runs):
    """The only thing written. Holds tool names and numbers, nothing else."""
    out = {k: v.tolist() if hasattr(v, "tolist") else v for k, v in sums.items()}; text = json.dumps(out)
    strings = lambda o: [o] if isinstance(o, str) else [s for x in (o.values() if isinstance(o, dict) else o) for s in strings(x)] if isinstance(o, (list, dict)) else []
    names = {c[1] for r in runs for c in r["calls"]}
    assert set(strings(out)) <= names, "a string that is not a tool name"
    private = {r["job"] for r in runs} | {str(v) for r in runs for c in r["calls"] for v in json.loads(c[2]).values()} | {x[3] for r in runs for x in r["results"]}
    rest = json.dumps({k: v for k, v in out.items() if k != "tools"})   # tool names are checked above
    leak = [p for p in private if len(p) >= 6 and p in rest]
    assert not leak, f"job id, argument or message text in the sums file: {leak[:5]}"
    open(path, "w").write(text); return len(text)

# ---- recorded runs standing in for the live system ----
def load(path):
    D = collections.defaultdict(list)
    for r in pickle.load(open(path, "rb")):
        numbers(r)
        if not r["fresh"]: D[r["model"], r["instr"], r["way"]].append(r)
    return D

def cases_of(D, JOBS):
    """The bad updates: 2+ changes and pass rate down 8 points or more. truth = full undo on all runs (the first loop's proof)."""
    rate = lambda c: np.mean([r["ok"] for r in D[c]]); per = {c: np.array([np.mean([r["ok"] for r in D[c] if r["job"] == j]) for j in JOBS]) for c in D}
    tab = {c: table(D, c, JOBS) for c in D}; out = []
    for a, b in itertools.permutations(D, 2):
        S = [k for i, k in enumerate(KINDS) if a[i] != b[i]]
        if len(S) < 2 or rate(a) - rate(b) < .08: continue
        undo = {k: tuple(a[i] if KINDS[i] == k else b[i] for i in range(3)) for k in S}; truth = []
        for k in S:
            d = per[undo[k]] - per[b]; lo = np.percentile(d[np.random.default_rng(0).integers(0, len(d), (1000, len(d)))].mean(1), 5)
            if lo > 0 and d.mean() >= .5 * (rate(a) - rate(b)): truth.append(k)
        fb, fa = watch(D[a], D[b])
        out.append(dict(a=a, b=b, S=S, undo=undo, truth=truth, flags=fa, sig=fa.mean(0) - fb.mean(0),
                        exact={k: (k, a[KINDS.index(k)], b[KINDS.index(k)]) for k in S}, mixes={a, b, *undo.values()}, tab={k: (tab[a], tab[b], tab[undo[k]]) for k in S}))
    return out

def seen_row(sums, D, c):
    x = rows(sums, D[c["a"]], D[c["b"]]); f = c["flags"].any(1)
    return x[f if f.any() else slice(None)].mean(0)

# ---- suspect orders: model (new), vote (old loop), history of the exact change (a table) ----
def vote(lessons, c):
    near = sorted(lessons, key=lambda l: np.linalg.norm(l["sig"] - c["sig"]))[:5]; v = collections.Counter(k for l in near for k in l["guilty"])
    return sorted(c["S"], key=lambda k: -v[k])

def history(lessons, c):
    def score(k):
        hit = [k in l["guilty"] for l in lessons if c["exact"][k] in l["exact"].values()]
        return (sum(hit) + 1) / (len(hit) + 2)
    return sorted(c["S"], key=lambda k: -score(k))

def compare(D, C, JOBS, start):
    res = {}
    for method in ("old: vote, full undo", "new: model, 48 reruns", "table: exact change, 48 reruns", "usual kind, 48 reruns"):
        rng = np.random.default_rng(0); proved, wrong, reruns, first, strict, verdicts = [], [], [], [], [], collections.Counter()
        for _ in range(ORDERS):
            sums = dict(start, G=start["G"] * 0, C=start["C"] * 0, learned=0); lessons = []
            def order_of(c, i, L, s):
                S = [c["S"][j] for j in rng.permutation(len(c["S"]))]; c2 = dict(c, S=S)
                if method[0] == "o": return vote(L, c2)
                if method[0] == "t": return history(L, c2)
                if method[0] == "u": n_ = collections.Counter(k for l in L for k in l["guilty"]); return sorted(S, key=lambda k: -n_[k])
                return explain(s, SEEN[i], S)
            for i in rng.permutation(len(C)):
                c = C[i]; order = order_of(c, i, lessons, sums); found = None
                if len(lessons) >= 10 and c["truth"]: first.append(order[0] in c["truth"])
                n, seen_v = 0, []
                for k in order:
                    if method[0] == "o": v, helped, cost = "guilty" if k in c["truth"] else "innocent", None, 456
                    else: (v, helped), cost = prove(*c["tab"][k], JOBS, rng), RERUNS
                    n += cost; seen_v.append(v)
                    if v == "guilty": found = k; break
                reruns.append(n); wrong.append(found is not None and found not in c["truth"])
                if c["truth"]: proved.append(found in c["truth"])
                verdicts["guilty" if found else "depends on another change" if "part of it" in seen_v else "not enough evidence"] += 1
                if found:
                    l = dict(i=i, sig=c["sig"], guilty=[found], exact=c["exact"], mixes=c["mixes"])
                    if method[0] == "o": l["guilty"] = c["truth"]
                    if method[0] == "n" and helped:
                        l["add"] = lesson(sums, D[c["a"]], D[c["b"]], (found, helped)); learn(sums, l["add"])
                    lessons.append(l)
            # strict: first suspect with 10 solved cases that share no mix with the case (experiment only; the product keeps no lessons)
            for i, c in enumerate(C):
                L = [l for l in lessons if not l["mixes"] & {c["a"], c["b"]}][:10]
                if not c["truth"] or len(L) < 10: continue
                s = dict(sums, G=sum((l["add"][0] for l in L if "add" in l), start["G"] * 0), C=sum((l["add"][1] for l in L if "add" in l), start["C"] * 0)) if method[0] == "n" else None
                strict.append(order_of(c, i, L, s)[0] in c["truth"])
        res[method] = (np.mean(proved), np.mean(wrong), np.mean(first), np.mean(strict) if strict else float("nan"), np.median(reruns), np.mean(reruns),
                       {k: v / sum(verdicts.values()) for k, v in verdicts.items()}, len(strict))
    return res

def demo(D, C, JOBS, start, path, runs, rng):
    a, b = ("gpt-4.1", "steps", "default"), ("o4-mini", "manual", "default"); i = next(i for i, c in enumerate(C) if (c["a"], c["b"]) == (a, b)); c = C[i]
    sums = dict(start, G=start["G"] * 0, C=start["C"] * 0, learned=0)
    for o in C:   # earlier life of the loop: other bad updates that use neither of these 2 setups
        if o["mixes"] & {a, b}: continue
        for k in explain(sums, seen_row(sums, D, o), o["S"]):
            v, helped = prove(*o["tab"][k], JOBS, rng)
            if v == "guilty": learn(sums, lesson(sums, D[o["a"]], D[o["b"]], (k, helped))); break
    print(f"DEMO: {'/'.join(a)} -> {'/'.join(b)}. Passed {np.mean([r['ok'] for r in D[a]]):.0%} -> {np.mean([r['ok'] for r in D[b]]):.0%}. Changed: {', '.join(c['S'])}.")
    fb, fa = watch(D[a], D[b])
    print("1 WATCH   share of runs flagged, before -> after: " + ", ".join(f"{k} {x:.0%}->{y:.0%}" for k, x, y in zip(SEE, fb.mean(0), fa.mean(0))) + f". Any flag: {fb.any(1).sum()} -> {fa.any(1).sum()} of {len(D[b])}.")
    nb, na = sort(D[a], D[a], fb), sort(D[a], D[b], fa); cb, ca = collections.Counter(nb), collections.Counter(na)
    print("2 SORT    biggest groups (missing step), runs before -> after:")
    for g, _ in collections.Counter({k: v for k, v in (ca + cb).items() if k not in (None, "unknown")}).most_common():
        if g in [k for k, _ in ca.most_common() if k not in (None, "unknown")][:5]: print(f"            {g}: {cb[g]} -> {ca[g]}")
    print(f"            unknown: {cb['unknown']} -> {ca['unknown']}; nothing found: {cb[None]} -> {ca[None]}")
    order = explain(sums, seen_row(sums, D, c), c["S"]); print(f"3 EXPLAIN having learned {sums['learned']} other cases, look first at: {', then '.join(order)}.")
    total, found, seen_v = 0, None, []
    for k in order:
        v, helped = prove(*c["tab"][k], JOBS, rng); total += RERUNS; seen_v.append(v); print(f"4 PROVE   undo {k}, rerun {RERUNS} jobs: {v} (the undo helped {len(helped)} jobs).")
        if v == "guilty": found = k; break
    if found: learn(sums, lesson(sums, D[a], D[b], (found, helped))); print(f"5 LEARN   {total} reruns. Answer: {found}. Added to the sums ({sums['learned']} cases). Full undo says: {', '.join(c['truth'])}.")
    else: print(f"5 LEARN   no single undo is guilty: {'depends on another change' if 'part of it' in seen_v else 'not enough evidence'}. Nothing learned.")
    print(f"6 FORGET  wrote {forget(sums, path, runs)} bytes: tool names and numbers only (checked).")

if __name__ == "__main__":
    D = load(sys.argv[1] if len(sys.argv) > 1 else "data/runs2.pkl"); runs = [r for R in D.values() for r in R]
    JOBS = sorted({r["job"] for r in D["gpt-4.1", "steps", "default"]}); C = cases_of(D, JOBS); start = new_sums(runs)
    SEEN = [seen_row(start, D, c) for c in C]
    assert len(C) == 64 and sort(D["gpt-4.1", "steps", "default"], [], np.zeros((0, 6), bool)) == []
    demo(D, C, JOBS, start, sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__)) + "/sums.json", runs, np.random.default_rng(0))
    print(f"\n64 bad updates ({sum(bool(c['truth']) for c in C)} have a guilty change), {ORDERS} random orders")
    for m, (p, w, f, s, med, mean, v, ns) in compare(D, C, JOBS, start).items():
        print(f"{m:32s} proved {p:.1%} | wrong blame {w:.1%} | first suspect after 10: {f:.1%}, strict {s:.1%} (n={ns}) | reruns med {med:.0f} mean {mean:.0f} | " + ", ".join(f"{k} {x:.1%}" for k, x in v.items()))
