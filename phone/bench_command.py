"""Does the command itself reach the numbers of E21? Writes the public web shop and airline runs as normal logs, and ranks them with unsaid.check().
First build the data, see README.md. usage: cd phone && python bench_command.py"""
import io, contextlib, os, sys, tempfile
sys.path.insert(0, ".."); src = open("ask_again.py", encoding="utf-8").read().split("def beh(r)")[0]; exec(src)     # the same runs and labels as the other benchmarks
import unsaid
unsaid.ACTIONS.update(c[1] for r in D for c in r["calls"] if WRITE.match(c[1])); box = tempfile.mkdtemp(); os.chdir(box); models = sorted({r["model"] for r in D}); by = co.defaultdict(list); [by[r["model"], r["job"]].append(r) for r in D]
def write(m, t):
    p = f"{box}/{m.replace('/', '_')}.{t}.jsonl"
    with open(p, "w") as f:
        for (n, j), rs in by.items():
            if n != m or t >= len(rs): continue
            q = co.defaultdict(list); [q[w, k].append(e) for w, k, e, _ in rs[t]["results"]]
            for w, k, a in rs[t]["calls"]:
                if w == "assistant": f.write(json.dumps(dict(job=j, tool=k, args=json.loads(a), error=bool(q[w, k].pop(0)) if q[w, k] else False)) + "\n")
            f.write(json.dumps(dict(job=j, tool="answer", args=["done"])) + "\n")
    return p
P = {(m, t): write(m, t) for m in models for t in range(4)}; rows = []
def rank():
    out = {}
    for m in models:
        for t in range(4):
            own = [P[m, (t + i) % 4] for i in (1, 2, 3)]; r = unsaid.check(own[0], P[m, t], [("a", own[1]), ("b", own[2])], also=[P[n, i] for n in models if n != m for i in range(4)])
            for j in r["risk"]:
                x = by[m, j][t]
                if x["clean"]: out[id(x)] = (r["risk"][j], r["signals"](j), not x["ok"], j)
    return list(out.values())
A = rank(); s, X, bad, jb = (np.array(v) for v in zip(*A)); print(len(A), "finished runs,", int(bad.sum()), "silent failures"); res = co.defaultdict(list)
for seed in range(20):
    g = np.random.default_rng(seed); J = g.permutation(sorted(set(jb))); test = set(J[:int(.3 * len(J))]); te = np.array([j in test for j in jb]); tr = g.permutation(np.flatnonzero(~te))[:200]
    top = lambda v: bad[te][np.argsort(-(v + g.random(len(v)) * 1e-6))[:round(.1 * te.sum())]].mean()
    res["day 1"].append(top(s[te]))
    with open(unsaid.LEARNED, "w") as f: f.writelines(json.dumps(dict(signals=list(map(float, X[i])), wrong=int(bad[i]))) + "\n" for i in tr)
    model = unsaid.learn(X[tr], bad[tr]); res["after 200 confirmed runs"].append(top(model(X[te])))
    if not seed: one = unsaid.ranker(); assert one is not unsaid.risk
for k, v in res.items(): print(f"{k:26s} real, of 100 alarms: {100 * np.mean(v):.0f}")
