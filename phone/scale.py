"""Who finds a rare failure first, the system or a person? A simulation with recorded runs, 60 days, 3 traffic volumes.
usage: OMP_NUM_THREADS=1 python3 -B scale.py 2000|10000|50000   then: scale.py report"""
import collections, json, pickle, sys, time
import numpy as np
from loop import numbers, TRANSFER

N, DAYS, H, CAL, READ = 2000, 60, 200, 1000, 50
SHARES = (.002, .005, .01, .02, .05)
look = lambda t: t.startswith(("check_", "get_", "can_")) or t == "run_speed_test"
mix = lambda r: (r["model"], r["instr"], r["way"])
shapes = lambda r: {x[1] + ": " + " ".join(x[3].split()[:9]) for x in r["results"] if x[2]}
R = pickle.load(open("data/runs2.pkl", "rb")); ALL = len(R)

# normal runs for the namer: same job, no ready-made plan, no transfer (no pass/fail, no labels)
normal = collections.defaultdict(list)
for r in R:
    tools = {c[1] for c in r["calls"]}
    if r["way"] in ("default", "no-user") and TRANSFER not in tools: normal[r["job"]].append((mix(r), tools))
cache = {}
def name(r):
    key = r["job"], mix(r)
    if key not in cache:   # the run's own mix is left out
        v = [t for m, t in normal[r["job"]] if m != mix(r)]; c = collections.Counter(t for s in v for t in s)
        cache[key] = [(k / len(v), t) for t, k in c.items() if k / len(v) >= .8 and not look(t)]
    return max((x for x in cache[key] if x[1] not in r["tools"]), default=(0, None))[1]

t0 = time.perf_counter()
for r in R: numbers(r)
see = np.array([r["see"] for r in R], float)
cut0 = np.maximum(np.percentile(see, 95, axis=0), 0); cut0[5] = 0; (see > cut0).any(1)
items = [({"name " + n} if (n := name(r)) else set()) | {"error " + s for s in shapes(r)} for r in R]
speed = ALL / (time.perf_counter() - t0)

vocab = sorted(set().union(*items)); col = {v: i for i, v in enumerate(vocab)}
M = np.zeros((ALL, len(vocab)), np.float32)
for i, s in enumerate(items): M[i, [col[v] for v in s]] = 1
job = np.unique([r["job"] for r in R], return_inverse=True)[1]; J = job.max() + 1
kind = [None if r["ok"] else tuple(r["failed_actions"]) for r in R]
KINDS = [k for k, n in collections.Counter(k for k in kind if k).most_common() if n >= 100]
assert len(KINDS) == 8, KINDS
half = np.random.default_rng(1).random(ALL) < .5   # A: baseline and calibration; B: held out (stream and false alarms)

def draw(g, idx, n):
    """One day per element of n: counts over the runs idx, with a new lognormal job mix."""
    p = np.exp(g.normal(0, .5, (len(n), J)))[:, job[idx]]
    return g.multinomial(n, p / p.sum(1, keepdims=True)).astype(np.float32)


SHARES, B, VOLS = (.001, .002, .005, .01, .02), 14, (2000, 10000, 50000)

def run(N):
    res, fa = {}, []
    for ki, k in enumerate(KINDS):
        g = np.random.default_rng(100 + ki)
        K = np.array([i for i in range(ALL) if kind[i] == k]); P = np.array([i for i in range(ALL) if kind[i] != k])
        flag = (see > np.where(np.arange(see.shape[1]) == 5, 0, np.maximum(np.percentile(see[P], 95, axis=0), 0))).any(1)
        def group(idx):   # runs with the same job, items and flag are one category: same draw, much faster
            u, c = np.unique(np.c_[job[idx], flag[idx], M[idx]], axis=0, return_counts=True)
            return u[:, 0].astype(int), u[:, 1].astype(np.float32), u[:, 2:].astype(np.float32), c
        def draw(G, n):
            """One day per element of n, each with its own lognormal job mix."""
            p = np.exp(g.normal(0, .5, (len(n), J)))[:, G[0]] * G[3]
            return g.multinomial(n, p / p.sum(1, keepdims=True)).astype(np.float32)
        GP, GK = group(P), group(K)
        def score(today, past):   # past: (days, 14, items) counts; returns z per day and item
            share = past / N; p = (past.sum(1) + .5) / (B * N + 1)
            sd = np.maximum(share.std(1, ddof=1), np.sqrt(p * (1 - p) / N))
            return (today / N - share.mean(1)) / sd
        def rolling():   # 1,000 unchanged days, each against the 14 days before it
            c = draw(GP, np.full(1000 + B, N)) @ GP[2]
            past = np.lib.stride_tricks.sliding_window_view(c[:-1], B, axis=0).transpose(0, 2, 1)
            return score(c[B:], past).max(1)
        level = np.quantile(rolling(), 1 - 1 / 30); fa.append(float((rolling() > level).mean()))
        own = M[K].mean(0) >= 2 * (M[P].sum(0) + .5) / (len(P) + 1)
        for s in SHARES + (0,):
            found = np.full((3, H), DAYS + 1); seen = np.zeros((2, H), int)
            past = (draw(GP, np.full(H * B, N)) @ GP[2]).reshape(H, B, -1)   # frozen at the update
            for d in range(1, DAYS + 1):
                inj = g.binomial(N, s, H); cb = draw(GP, N - inj); ck = draw(GK, inj)
                hit = (score(cb @ GP[2] + ck @ GK[2], past)[:, own] > level).any(1)
                fk = (ck @ GK[1]).astype(int); F = fk + (cb @ GP[1]).astype(int)
                seen[0] += np.where(F > 0, g.hypergeometric(fk, F - fk + (F == 0), np.minimum(READ, np.maximum(F, 1))), 0)
                seen[1] += g.hypergeometric(inj, N - inj, READ)
                for m, now in enumerate((hit, seen[0] >= 3, seen[1] >= 3)): found[m, now & (found[m] > DAYS)] = d
                if (found <= DAYS).all(): break
            res[ki, s] = found
        print(N, "+".join(k), f"level {level:.1f} fa {fa[-1]:.1%} own {own.sum()}", flush=True)
    pickle.dump((res, fa, ["+".join(k) for k in KINDS]), open(f"data/scale_{N}.pkl", "wb"))

def report():
    show = lambda x: f"{x:g}" if x <= DAYS else ">60"
    for N in VOLS:
        res, fa, names = pickle.load(open(f"data/scale_{N}.pkl", "rb"))
        print(f"\n=== {N}: false alarm mean {np.mean(fa):.1%} range {min(fa):.1%}-{max(fa):.1%}")
        for s in SHARES + (0,):
            pool = np.concatenate([res[i, s] for i in range(8)], axis=1)
            for m, n in enumerate(("sys", "A", "B")):
                med = [float(np.median(res[i, s][m])) for i in range(8)]; w = int(np.argmax(med))
                print(f"{100*s:g}% {n}: median {show(np.median(pool[m]))} best {show(min(med))} worst {show(med[w])} ({names[w]}) "
                      + " ".join(f"<={d}d {(pool[m] <= d).mean():.0%}" for d in (3, 7, 14, 60)))
            for i in range(8):
                print(f"     {names[i]}: " + " / ".join(show(np.median(res[i, s][m])) for m in range(3))
                      + f"  sys<=14d {(res[i, s][0] <= 14).mean():.0%} ctl {(res[i, 0][0] <= 14).mean():.0%}")

report() if sys.argv[1] == "report" else run(int(sys.argv[1]))
