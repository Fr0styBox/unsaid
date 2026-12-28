"""learn a new kind X from 0,1,3,10,30 confirmed cases. usage: python3 -B new_kind.py [smoke]  (writes data/e10.json)"""
import collections as co, json, pickle, re, sys, time, numpy as np

SMOKE = "smoke" in sys.argv; KS = [0, 1, 3, 10, 30]; DRAWS = 2 if SMOKE else 20; LAM = 10.0; FOLDS = 5
MERGE = {"reboot_device": "reset_apn_settings"}; m_ = lambda t: MERGE.get(t, t)
# transfer is a hand-over, not a repair step: not a kind here
repair = lambda t: not re.match(r"(check_|get_|can_|find_|search_|list_|calculate|think|run_speed_test|transfer_to_human)", t)
used = lambda r: {m_(c[1]) for c in r["calls"]}
key = lambda r: {m_(a.split(":")[1]) for a in r["failed_actions"]}
miss = lambda r: set() if r["ok"] else {t for t in key(r) if repair(t)} - used(r)
usable = lambda r: r["ok"] or bool(key(r))
base = lambda r: r["job"].split("[PERSONA")[0]

def feats(r, words):
    last = {n: s for _, n, _, s in r["results"] if not repair(n)}
    n = len(r["calls"]); flags = {"f:error": any(x[2] for x in r["results"]), "f:end": r["end"] != "user_stop", **{f"f:calls>{k}": n > k for k in (5, 10, 20, 40)}}
    out = {"t:" + c[1] for c in r["calls"]} | {f"w:{t}:{w.lower()}" for t, s in last.items() for w in str(s).split()} | {k for k, v in flags.items() if v} | {"bias"}
    out |= {f"e:{n}:{re.sub(r'[0-9]+', '0', str(s))[:60]}" for _, n, err, s in r["results"] if err}  # error shapes
    if words: out |= {"s:" + w for w in re.findall(r"\b\w\w+\b", " ".join(r["said"]).lower())}
    return out

def matrix(train, sets, words):
    jobs = co.defaultdict(set)
    for r in train:
        for f in feats(r, words): jobs[f].add(base(r))
    V = {f: i for i, f in enumerate(sorted(f for f in jobs if len(jobs[f]) >= 5 or f == "bias"))}
    out = []
    for s in sets:
        X = np.zeros((len(s), len(V)), np.float32)
        for i, r in enumerate(s): X[i, [V[f] for f in feats(r, words) if f in V]] = 1
        out.append(X.astype(float))
    return out

def level(neg):  # per column: at most 10% of the runs without the kind score above it
    return np.sort(neg, 0)[int(np.ceil(0.9 * len(neg))) - 1]

def run(domain):
    R = pickle.load(open(f"data/runs{'2' if domain == 'telecom' else '3'}.pkl", "rb"))
    if domain == "retail": R = [r for r in R if r["instr"] == "retail"]
    n_all = co.Counter(t for r in R for t in miss(r))
    R = [r for r in R if usable(r)]
    J = sorted({base(r) for r in R}); np.random.default_rng(0).shuffle(J); A = set(J[:len(J) // 2])
    tr = [r for r in R if not r["fresh"] and base(r) in A]
    tests = {"new": [r for r in R if r["fresh"] and base(r) not in A], "old": [r for r in R if not r["fresh"] and base(r) not in A]}
    L = sorted(t for t in n_all if n_all[t] >= (60 if domain == "telecom" else 20))
    kinds = L[:1] if SMOKE else L
    if SMOKE: kinds = ["refuel_data"] if "refuel_data" in L else L[:1]
    Y = np.array([[t in miss(r) for t in L] for r in tr], float)
    T = {k: np.array([[t in miss(r) for t in L] for r in v]) for k, v in tests.items()}
    U = {k: np.array([[t in used(r) for t in L] for r in v]) for k, v in tests.items()}; Utr = np.array([[t in used(r) for t in L] for r in tr])
    jA = sorted(A); fold = np.array([jA.index(base(r)) % FOLDS for r in tr])
    info = dict(n_train=len(tr), jobs_A=len(A), jobs_B=len(J) - len(A), labels=L, kinds={})
    res = co.defaultdict(dict)  # res[(method, test)][X][k] = [right, fa, old_right per k]
    for X_name in kinds:
        j = L.index(X_name); isX = Y[:, j] > 0; pool = np.flatnonzero(isX); non = np.flatnonzero(~isX)
        info["kinds"][X_name] = dict(failed_runs=n_all[X_name], confirmable=len(pool), confirm_jobs=len({base(tr[i]) for i in pool}),
            **{k + "_pos": int(T[k][:, j].sum()) for k in T}, **{k + "_jobs": len({base(r) for r, p in zip(tests[k], T[k][:, j]) if p}) for k in T},
            **{k + "_neg": int((~T[k][:, j]).sum()) for k in T})
        draws = {k: [np.random.default_rng((d, j)).permutation(pool)[:k] for d in range(DRAWS)] for k in KS}
        for words in (True, False):
            Xtr, Xn, Xo = matrix(tr, [tr, tests["new"], tests["old"]], words); info[f"d_words{int(words)}"] = Xtr.shape[1]
            Z = {"new": Xn, "old": Xo}
            # models: one without each fold (to set the level out of sample) and one with all runs (to test)
            fits = []
            for f in list(range(FOLDS)) + [None]:
                i = non if f is None else non[fold[non] != f]
                P = np.linalg.inv(Xtr[i].T @ Xtr[i] + LAM * np.eye(Xtr.shape[1])); C = Xtr[i].T @ Y[i]
                ev = Z if f is None else {"cal": Xtr[non[fold[non] == f]]}
                fits.append((P, C, {k: (v, v @ P) for k, v in ev.items()}))
            nrm = lambda M: M / np.linalg.norm(M, axis=1, keepdims=True)
            sim = {k: nrm(v) @ nrm(Xtr[pool]).T for k, v in {"cal": Xtr[non], **Z}.items()}; where = {p: c for c, p in enumerate(pool)}
            for k in KS:
                acc = co.defaultdict(list)
                for conf in draws[k]:
                    Xk, Yk = Xtr[conf], Y[conf]; S = {"cal": np.zeros((len(non), len(L)))}
                    for f, (P, C, ev) in enumerate(fits):
                        PX = P @ Xk.T; M = np.linalg.inv(np.eye(len(conf)) + Xk @ PX); C2 = C + Xk.T @ Yk
                        W = P @ C2 - PX @ (M @ (PX.T @ C2))
                        for name, (v, vP) in ev.items():
                            s = vP @ C2 - (v @ PX) @ (M @ (PX.T @ C2))
                            if name == "cal": S["cal"][fold[non] == f] = s
                            else: S[name] = s
                    if not acc: assert np.allclose(W, np.linalg.solve(Xtr[np.r_[non, conf]].T @ Xtr[np.r_[non, conf]] + LAM * np.eye(len(W)), Xtr[np.r_[non, conf]].T @ Y[np.r_[non, conf]])), "update differs from training at once"
                    seen = (Y[non].sum(0) + Yk.sum(0)) > 0  # never name an unseen kind
                    mask = lambda s, u: np.where(u | ~seen, -np.inf, s)
                    t = level(mask(S["cal"], Utr[non]))
                    for name in Z:
                        a = mask(S[name], U[name]) > t; old = [(a[:, c] & T[name][:, c]).sum() / T[name][:, c].sum() for c in range(len(L)) if c != j and T[name][:, c].sum()]
                        acc[("ridge", name)].append((a[:, j][T[name][:, j]].mean(), a[:, j][~T[name][:, j]].mean(), np.mean(old)))
                        cols = [where[p] for p in conf]
                        near = lambda s, u: np.where(u, -np.inf, s[:, cols].max(1)) if cols else np.full(len(s), -np.inf)
                        a = near(sim[name], U[name][:, j]) > level(near(sim["cal"], Utr[non, j]))
                        acc[("nearest case", name)].append((a[T[name][:, j]].mean(), a[~T[name][:, j]].mean(), np.nan))
                for (meth, name), v in acc.items():
                    res[(meth + (" + words" if words else " no words"), name)].setdefault(X_name, {})[k] = np.mean(v, 0).tolist() + [len(draws[k][0])]
        for name in T:  # simple guess: handed over to a person and never called X
            a = np.array([any(c[1] == "transfer_to_human_agents" for c in r["calls"]) for r in tests[name]]) & ~U[name][:, j]
            res[("simple guess", name)][X_name] = {k: [a[T[name][:, j]].mean(), a[~T[name][:, j]].mean(), np.nan, 0] for k in KS}
        i = info["kinds"][X_name]; print(domain, X_name, i, flush=True)
    info["res"] = {f"{m}|{n}": v for (m, n), v in res.items()}
    return info

t0 = time.time(); out = {d: run(d) for d in ("telecom", "retail")}
json.dump(out, open("data/e10_smoke.json" if SMOKE else "data/e10.json", "w"), default=float)
HEAD = ["refuel_data", "toggle_roaming", "enable_roaming"]
for d, o in out.items():
    print(f"\n## {d} train={o['n_train']} jobs {o['jobs_A']}/{o['jobs_B']} d={o['d_words1']}/{o['d_words0']} labels={len(o['labels'])}")
    for mn, v in o["res"].items():
        cell = lambda kinds, k: "%3.0f/%2.0f" % tuple(100 * np.median([v[x][str(k) if str(k) in v[x] else k][i] for x in kinds]) for i in (0, 1))
        rows = [x for x in HEAD if x in v] + ["MEDIAN"]
        for x in rows:
            K = list(v) if x == "MEDIAN" else [x]
            print(f"{mn:32s} {x:20s}", " ".join(cell(K, k) for k in KS))
        if mn.startswith("ridge"):
            ch = [100 * (v[x][k][2] - v[x][0][2]) for x in v for k in KS[1:]]
            print(f"{mn:32s} old kinds change (points) by k, mean over X:", [round(float(np.mean([100 * (v[x][k][2] - v[x][0][2]) for x in v])), 1) for k in KS[1:]], "worst", round(float(min(ch)), 1))
print("k used:", {x: {k: out["telecom"]["res"]["ridge + words|new"][x][k][3] for k in KS} for x in out["telecom"]["res"]["ridge + words|new"]})
print("seconds", time.time() - t0)
