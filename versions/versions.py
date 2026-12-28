"""Did the update make it worse? Which runs can QA skip? Answers without an answer key, from the results of many versions on the same jobs.
usage: python versions.py appworld RUNS.pkl.gz SETUP.pkl   |   python versions.py phone RUNS.pkl
A result = what the run changed + its answer. An empty result, and a run that gave up or did not finish, are not votes. Pass or fail is used only for the score."""
import collections as co, gzip, itertools, json, pickle, re, sys, numpy as np
ORDER = "plan_exec_llama3 full_code_refl_deepseekcoder full_code_refl_gpt4turbo full_code_refl_gpt4o full_code_refl_llama3 ipfuncall_gpt4turbo ipfuncall_gpt4o plan_exec_deepseekcoder plan_exec_gpt4turbo plan_exec_gpt4o react_deepseekcoder react_gpt4turbo react_gpt4o react_llama3 loop cuga react-gpt4o-2_setbsr_upfront_demos alibaba_cloud_apsaralab_0118_qwen3_14b_agentrl rooagi_agentbuilder_memtune_rl_gptoss_20b button_agent kecaipan_capybara_gpt56luna_20260808 lara lara_opus ibm_cuga_glm53flash atlasharness synthapi_27b ibm-hcl-gp-claude-sonnet-4-6".split()  # leaderboard date; the last one has no date
WROTE = re.compile(r"^(check_|get_|can_|run_speed|think|calculate|reboot_device|transfer_to_human)")   # phone: these change nothing
def appworld(runs, setup):
    R = pickle.load(gzip.open(runs)); S = pickle.load(open(setup, "rb")); T = sorted({r["task"] for r in R}); at = {(r["agent"], r["task"]): r for r in R}
    res = lambda r: None if r["status"] != "success" else (lambda d: (d, r["answer"]) if d or r["answer"] != "none" else None)(frozenset(r["db"]) - S[r["task"]])
    X = [[at[a, t] for t in T] for a in ORDER]; return ORDER, [t.split("_")[0] for t in T], [([[res(r) for r in x] for x in X], X)]
def phone(runs):
    R = pickle.load(open(runs, "rb")); V = sorted({(r["model"], r["instr"], r["way"]) for r in R}); T = sorted({r["job"] for r in R}); at = {(r["model"], r["instr"], r["way"], r["job"], r["trial"]): r for r in R}
    def res(r):
        if any(c[1] == "transfer_to_human_agents" for c in r["calls"]): return None                    # gave the job to a person
        bad = co.defaultdict(list); [bad[w, t].append(e) for w, t, e, _ in r["results"]]; seen = co.Counter(); n = co.Counter()
        for w, t, a in r["calls"]:
            i = seen[w, t]; seen[w, t] += 1
            if not WROTE.match(t) and not (i < len(bad[w, t]) and bad[w, t][i]): n[t, a] += 1
        d = frozenset(k for k, c in n.items() if not k[0].startswith("toggle_") or c % 2); return (d, "") if d else None   # on and off again = no change
    out = []
    for k in range(4): X = [[at[(*v, t, k)] for t in T] for v in V]; out.append(([[res(r) for r in x] for x in X], X))
    return ["/".join(v) for v in V], T, out
def number(res):  # result -> small number for each job, -1 = no vote
    E = np.full((len(res), len(res[0])), -1)
    for j in range(E.shape[1]):
        ids = {}
        for i in range(len(E)):
            if res[i][j] is not None: E[i, j] = ids.setdefault(res[i][j], len(ids))
    return E
def trust(E, it=25):  # one-coin truth inference (Dawid-Skene): trust of each version and P(result is right). 8 = guess of the number of wrong results for each job; a vote never counts against its own result
    k = E.max() + 1; H = np.array([E == c for c in range(k)]); r = np.full(len(E), .5)
    for _ in range(it):
        z = np.einsum("i,cij->cj", np.maximum(np.log(r / (1 - r) * 8), .01), H); z[~H.any(1)] = -1e9; z = np.vstack([z, np.zeros(E.shape[1])]); p = np.exp(z - z.max(0)); p /= p.sum(0); r = np.clip(np.einsum("cj,cij->i", p[:-1], H) / E.shape[1], .02, .98)
    return r
def agree(E): return np.array([np.mean([((E[i] == E[b]) & (E[i] >= 0)).mean() for b in range(len(E)) if b != i]) for i in range(len(E))])
def right(s, p, lo=.03, hi=9): q = [(s[a] - s[b]) * (p[a] - p[b]) > 0 for a, b in itertools.combinations(range(len(p)), 2) if lo <= abs(p[a] - p[b]) < hi]; return 100 * np.mean(q) if q else np.nan, len(q)
if __name__ == "__main__":
    what = sys.argv[1]; V, fam, sets = globals()[what](*sys.argv[2:]); fam = np.array(fam); U = sorted(set(fam)); g = np.random.default_rng(0)
    OK = np.mean([[[r["ok"] for r in x] for x in X] for _, X in sets], 0); true = OK.mean(1); ES = [number(r) for r, _ in sets]; n = len(V); nj = OK.shape[1]
    turns = lambda r: r["turns"] if "turns" in r else len(r["calls"]); errs = lambda r: r["errors"] if "errors" in r else sum(x[2] for x in r["results"])
    def table(name, I):
        rows = co.defaultdict(list)
        for E, (_, X) in zip(ES, sets):
            sig = {"fewer steps": -np.array([np.mean([turns(r) for r in X[i]]) for i in I]), "fewer errors": -np.array([np.mean([errs(r) for r in X[i]]) for i in I]), "fewer empty results": (E[I] >= 0).mean(1), "plain agreement": agree(E[I]), "OURS trust": trust(E[I])}
            for k, s in sig.items(): rows[k].append([right(s, true[I])[0], right(s, true[I], .03, .1)[0], np.corrcoef(s, true[I])[0, 1]])
        print(f"\n1. WHICH OF 2 VERSIONS IS BETTER? {name}: {right(true[I], true[I])[1]} pairs, {right(true[I], true[I], .03, .1)[1]} close pairs (3 to 10 points)"); [print(f"   {k:22s} all {np.mean(v, 0)[0]:3.0f}%  close {np.mean(v, 0)[1]:3.0f}%  correlation {np.mean(v, 0)[2]:.2f}") for k, v in rows.items()]
        b = []
        for _ in range(200):
            J = np.concatenate([np.flatnonzero(fam == u) for u in g.choice(U, len(U))]); E = ES[g.integers(len(ES))][I][:, J]; b.append([right(trust(E), true[I])[0], right(trust(E), true[I])[0] - right(agree(E), true[I])[0]])
        print("   other test jobs (drawn again), 95% range: ours", np.percentile(b, [2.5, 97.5], 0)[:, 0].round(), "| ours minus plain agreement", np.percentile(b, [2.5, 97.5], 0)[:, 1].round())
    allv = np.arange(n); table("all versions", allv); good = np.argsort(-true)[:12 if what == "appworld" else n // 2]; table("best half", np.sort(good))
    if what == "appworld":
        E = ES[0]; q = co.defaultdict(list)
        for i in range(4, 26):
            r, a = trust(E[:i + 1]), agree(E[:i + 1])
            for b in range(i):
                if abs(true[i] - true[b]) >= .03: [q[k].append((s[i] - s[b]) * (true[i] - true[b]) > 0) for k, s in (("ours", r), ("plain agreement", a))]
        print("   in time order, only earlier versions known:", {k: f"{100 * np.mean(v):.0f}% of {len(v)}" for k, v in q.items()})
    print("\n2. WHICH RUNS CAN QA SKIP? New version = each version of the best half, earlier versions = " + ("by date" if what == "appworld" else "all others (no dates)"))
    new = [i for i in good if what != "appworld" or 13 < i < 26]
    for k in (1, 2, 3):
        c = np.zeros(5); runs = []; by = co.defaultdict(lambda: np.zeros(2))
        for E, (_, X) in zip(ES, sets):
            for i in new:
                old = range(i) if what == "appworld" else [b for b in range(n) if b != i]
                for j in range(nj):
                    if E[i, j] < 0: continue                                               # empty or gave up: QA sees it at once, it is not silent
                    ok = X[i][j]["ok"]; s = sum(E[b, j] == E[i, j] for b in old) >= k; c += [1, s, s and ok, not ok, (not ok) and not s]; runs.append((i, errs(X[i][j]), turns(X[i][j]), ok)); by[V[i]] += [s, s and ok]
        print(f"   same result as {k}+ others: {100 * c[1] / c[0]:.0f}% of {c[0]:.0f} runs cleared | right {100 * c[2] / c[1]:.1f}% (all runs {100 - 100 * c[3] / c[0]:.1f}%) | silent failures left in the rest {100 * c[4] / c[3]:.0f}% of {c[3]:.0f} | lowest version {min(100 * b / a for a, b in by.values()):.0f}%")
        runs = np.array(runs, float) + np.c_[np.zeros((len(runs), 1)), g.random((len(runs), 2)) * 1e-6, np.zeros((len(runs), 1))]; m = int(c[1]); print("      same number of runs cleared by: chance %.1f%%, fewer errors %.1f%%, fewer steps %.1f%% right" % (100 * runs[:, 3].mean(), *(100 * runs[np.argsort(runs[:, q])[:m], 3].mean() for q in (1, 2))))
    print("\n5. DOES MORE HISTORY HELP? right order of 2 versions, ours / plain agreement")
    f = lambda I, J: [right(s(ES[g.integers(len(ES))][np.ix_(I, J)]), true[I])[0] for s in (trust, agree)]; full = np.arange(nj); jobs = lambda m: np.concatenate([np.flatnonzero(fam == u) for u in g.permutation(U)])[:m]
    print("   versions:", {k: "%.0f / %.0f" % tuple(np.nanmean([f(g.choice(n, k, replace=False), full) for _ in range(150)], 0)) for k in (3, 5, 8, 12, n)}); print("   jobs:", {m: "%.0f / %.0f" % tuple(np.nanmean([f(allv, jobs(m)) for _ in range(40)], 0)) for m in (15, 30, 60, 114, 300, 585) if m <= nj})
