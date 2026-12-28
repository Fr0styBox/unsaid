import numpy as np

def table(D, cell, jobs):   # jobs x 4 repeats of pass/fail, columns in trial order (stored order is not trial order)
    return np.array([[r["ok"] for r in sorted((r for r in D[cell] if r["job"] == j), key=lambda r: r["trial"])] for j in jobs], float)

def _prepare(A, B, C, rng):
    pick = A[:, :2].mean(1) - B[:, :2].mean(1)                 # choose jobs on repeats 1-2 (signed: biggest loss first)
    order = np.lexsort((rng.random(len(A)), -pick))            # random tie-break
    a, b = A[:, 2:].mean(1), B[:, 2:].mean(1)                  # measure on repeats 3-4 only
    y = C[np.arange(len(C)), 2 + rng.integers(0, 2, len(C))]   # one undo run per job, from repeats 3-4 only
    return order, a, b, y

def _decide(d, L, z):
    """Same rule as qa_loop.prove(), on a sample of jobs. d = undo effect per job, L = loss on those jobs. z = 1.645 gives the 90% range."""
    m = d.mean(); h = z * d.std(ddof=1) / len(d) ** .5; lo, hi = m - h, m + h
    v = ("guilty" if lo > 0 and m >= .5 * L else "it helps" if hi < 0 else "part of it" if lo > 0
         else "innocent" if hi < .5 * L else None)             # innocent = cannot bring back half the loss
    return v, m, h

def prove_seq(A, B, C, rng, step=16, z=1.645, fixed=None):
    """A = before (good) table, B = after (bad) table, C = 'undo k' table. Reveals 1 undo run per job, `step` jobs at a time,
    and stops at the first clear verdict. fixed=n: no early stop, decide once on the first n jobs. Returns verdict, runs used, (mean, half-width)."""
    order, a, b, y = _prepare(A, B, C, rng)
    ends = [min(fixed, len(order))] if fixed else [min(n, len(order)) for n in range(step, len(order) + step, step)]
    for n in ends:
        u = order[:n]; v, m, h = _decide(y[u] - b[u], (a[u] - b[u]).mean(), z)
        if v or fixed or n == len(order):
            return v or "not enough evidence", n, (m, h)

def depends(e1, e2, A, B):
    """2 changes, both single undos run: is k1's effect different with k2 absent? No extra reruns. Not used and not checked."""
    total = A.mean() - B.mean(); gap = (total - e2[0]) - e1[0]; h = (e1[1] ** 2 + e2[1] ** 2) ** .5
    return abs(gap) > h

if __name__ == "__main__":
    rng = np.random.default_rng(0); R = lambda p: (rng.random((114, 4)) < p[:, None]).astype(float)
    base = rng.beta(.6, .6, 114); bad = np.clip(base - .2, 0, 1)
    for name, c in (("guilty", base), ("innocent", bad), ("helps", np.clip(bad - .2, 0, 1))):
        out = [prove_seq(R(base), R(bad), R(c), rng)[:2] for _ in range(300)]
        V, N = zip(*out); print(name, {v: V.count(v) for v in set(V)}, "median reruns", np.median(N))
