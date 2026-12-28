"""Every number on the demo page -> page/data.js. usage: python3 -B page_data.py [runs2.pkl] [--slots]
--slots also puts page/scale.json on the page, as "scale". Off by default: read its note first.
Shape: {"x": [traces a day], "series": [{"name": "...", "y": [days]}, ...], "note": "one plain line"}. null in y = not found."""
import collections, json, os, pickle, sys, tempfile
import numpy as np
from prove import _decide
from loop import KINDS, ORDERS, RERUNS, SEE, TRANSFER, cases_of, compare, demo, load, new_sums, prove, seen_row, sort, watch
import loop

HERE = os.path.dirname(os.path.abspath(__file__)); DRAWS = 1000
D = load(next((x for x in sys.argv[1:] if x != "--slots"), "data/runs2.pkl")); runs = [r for R in D.values() for r in R]
JOBS = sorted({r["job"] for r in runs}); C = cases_of(D, JOBS); start = new_sums(runs)
WORD = {"guilty": "remove", "it helps": "keep", "innocent": "not the cause", "part of it": "part of it", None: "not enough evidence", "not enough evidence": "not enough evidence"}
pct = lambda x: round(100 * float(x)); mean = lambda R, f: float(np.mean([f(r) for r in R]))

def setup(c):
    R = D[c]; return dict(passed=pct(mean(R, lambda r: r["ok"])), seconds=round(mean(R, lambda r: r["seconds"])))

def full(c, k):
    """The verdict on all runs, by the same rule as prove(). Gives (verdict, mean, half width of the 90% range)."""
    A, B, U = c["tab"][k]; return _decide((U - B).mean(1), (A - B).mean(), 1.645)

def case(c):
    ch = []
    for k in c["S"]:
        v, m, h = full(c, k); short = collections.Counter(WORD[prove(*c["tab"][k], JOBS, np.random.default_rng(s))[0]] for s in range(DRAWS))
        i = KINDS.index(k); ch.append(dict(kind=k, frm=c["a"][i], to=c["b"][i], verdict=WORD[v], undone=setup(c["undo"][k]), gain=setup(c["undo"][k])["passed"] - setup(c["b"])["passed"],
                                           short=dict(same=short[WORD[v]], top=short.most_common(1)[0][0])))
    assert [k for k in c["S"] if full(c, k)[0] == "guilty"] == c["truth"]          # same answer as the loop's full undo
    return dict(before=setup(c["a"]), after=setup(c["b"]), changes=ch)

# demo case
main = next(c for c in C if (c["a"], c["b"]) == (("gpt-4.1", "steps", "default"), ("o4-mini", "manual", "default"))); a, b = main["a"], main["b"]
hero = case(main); assert [x["verdict"] for x in hero["changes"]] == ["keep", "remove"]   # the story on the page needs this

# other cases. Rule: exactly 2 changes; one case for each different pair of verdicts; the biggest drop wins; the smaller drops come last.
drop = lambda c: np.mean([r["ok"] for r in D[c["a"]]]) - np.mean([r["ok"] for r in D[c["b"]]]); pick = {}
for c in sorted((c for c in C if len(c["S"]) == 2 and c is not main), key=drop, reverse=True):
    pick.setdefault(tuple(sorted(WORD[full(c, k)[0]] for k in c["S"])), c)

# tags: watch() on the demo case. One letter for each trace = its 6 tags as bits, in the order of SEE. "rose_most" = at least half of the biggest rise.
fb, fa = watch(D[a], D[b]); LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
code = lambda f: "".join(LETTERS[int(x @ (1 << np.arange(len(SEE))))] for x in f); rise = fa.sum(0) - fb.sum(0)
tags = dict(rows=[dict(tag=k, bit=i, before=int(fb[:, i].sum()), after=int(fa[:, i].sum()), rose_most=bool(rise[i] >= rise.max() / 2)) for i, k in sorted(enumerate(SEE), key=lambda x: -rise[x[0]])],
            before=code(fb), after=code(fa), any=[int(fb.any(1).sum()), int(fa.any(1).sum())], handed_before=pct(fb[:, SEE.index("gives up")].mean()),
            errors_over=int(max(np.percentile([r["see"][3] for r in D[a]], 95), 0)))

# skipped repair steps: the loop's sort(), with look-up steps hidden from it. Each before run is compared with the other before runs, never itself.
look = lambda t: t.startswith(("check_", "get_", "can_")) or t == "run_speed_test"
A, B = ([dict(r, tools={t for t in r["tools"] if not look(t)}) for r in D[s]] for s in (a, b))
nb = [sort([q for q in A if q is not r], [r], fb[i:i + 1])[0] for i, r in enumerate(A)]; na = sort(A, B, fa); named = lambda x: x not in (None, "unknown")
cb, ca = collections.Counter(nb), collections.Counter(na); key = lambda r: {x.split(":")[1] for x in r["failed_actions"]}
failed = [(r, x) for r, x in zip(B, na) if not r["ok"] and key(r)]; normal = collections.Counter(r["job"] for r in A if TRANSFER not in r["tools"])
steps = dict(rows=[dict(step=t, before=cb[t], after=n) for t, n in ca.most_common() if named(t)][:6], named=sum(map(named, na)), runs=len(B),
             right=pct(np.mean([x in key(r) for r, x in failed])), alarm=pct(np.mean([named(x) for r, x in zip(B, na) if r["ok"]])),
             normal=round(sum(normal.values()) / len(JOBS), 1), none=len(JOBS) - len(normal), jobs=len(JOBS))

# forget: run the loop's own demo and read the one file that it writes
path = os.path.join(tempfile.mkdtemp(), "sums.json"); demo(D, C, JOBS, start, path, runs, np.random.default_rng(0)); text = open(path).read(); S = json.loads(text)
kept = dict(bytes=len(text), tools=len(S["tools"]), numbers=len(S["scale"]) + sum(map(len, S["G"])) + sum(map(len, S["C"])) + 1, learned=S["learned"],
            excerpt=[[k, json.dumps(v)] for k, v in (("tools", S["tools"][11:16]), ("scale", S["scale"][:2]), ("G", S["G"][0][:3]), ("learned", S["learned"]))])

# how the short proof did on all cases (random orders)
loop.SEEN = [seen_row(start, D, c) for c in C]; res = compare(D, C, JOBS, start); p, w = res["new: model, 48 reruns"][:2]
# learning: how often the first suspect is right, after 10 solved cases that share no setup with this one. Same table as results/E6.md ("Same, no shared mix").
learning = dict(model=pct(res["new: model, 48 reruns"][3]), usual=pct(res["usual kind, 48 reruns"][3]), solved=10)
assert f"({learning['model']}% against {learning['usual']}%)" in open(f"{HERE}/results/E6.md").read()
# naming the missing step from more traces: the last row of the curve in results/E7.md (traces, right, ..., false alarm)
e7 = [x.split("|") for x in open(f"{HERE}/results/E7.md").read().split("## Rivals")[0].splitlines() if x.startswith("| 3613")][0]
names = dict(right=int(e7[2].strip(" %")), alarm=int(e7[5].strip(" %")))
# groups found by reading (results/E9.md): frozen code checks, counted in the 4 setups. Shown only if right in 80% or more of 5 or more hits on half B.
sys.path.insert(0, HERE + "/groups"); from checks_telecom import CHECKS
raw = pickle.load(open("data/runs2.pkl", "rb")); four = dict(before=a, after=b, no_model=main["undo"]["model"], no_instructions=main["undo"]["instructions"])
at4 = {n: [r for r in raw if (r["model"], r["instr"], r["way"]) == c] for n, c in four.items()}; assert all(len(R) == len(D[a]) for R in at4.values())
PREC = dict(g1=(10, 12), g9=(15, 15), g8=(6, 6), g3=(8, 9), g6=(4, 5)); names9 = {g["id"]: g["name"] for g in json.load(open(HERE + "/groups/groups_telecom.json"))}
pay = [r for r in at4["after"] if CHECKS["g1"](r)]
groups = dict(rows=[dict(id=g, name=names9[g], right=p[0], hits=p[1], **{n: sum(bool(CHECKS[g](r)) for r in R) for n, R in at4.items()}) for g, p in PREC.items()],
              passed=sum(r["ok"] for r in pay), sent=sum(any(x[1] == "send_payment_request" and not x[2] for x in r["results"]) for r in pay), read=30)
# learning a new kind (results/E10.md): median of 12 kinds, new agents, new jobs, without the customer's words
row = next(l for l in open(f"{HERE}/results/E10.md") if l.startswith("| median of 12 | sums, no words")).split("|")[3:8]
newkind = dict(cases=[0, 1, 3, 10, 30], right=[int(x.split("/")[0]) for x in row], alarm=[int(x.split("/")[1]) for x in row])
out = dict(name="Unsaid", groups=groups, newkind=newkind, hero=hero, others=[case(c) for c in pick.values()], tags=tags, learning=learning, names=names, steps=steps, kept=kept, read=len(D[a]) + len(D[b]), kinds=len(SEE), reruns=RERUNS, full=len(D[b]), draws=DRAWS,
           all=dict(cases=len(C), guilty=sum(bool(c["truth"]) for c in C), found=pct(p), wrong=pct(w), orders=ORDERS, runs=len(runs), setups=len(D)))
if "--slots" in sys.argv: out["scale"] = json.load(open(HERE + "/scale.json"))
js = json.dumps(out, indent=1); assert not any(j in js for j in JOBS)                    # no job text on the page
os.makedirs(HERE + "/../docs", exist_ok=True); open(HERE + "/../docs/data.js", "w").write("window.DATA = " + js + ";\n"); print("wrote page/data.js", len(js))
