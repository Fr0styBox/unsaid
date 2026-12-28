"""Data of the page night.html: a replay of recorded runs with the risk that the engine gives them. usage: python3 -B night_data.py data/parts3.npz ../docs/night.js
A random sample (seed 0), nothing picked by hand. A run is flagged if its risk is in the top 10% of all 2,196 runs."""
import json, re, sys
sys.path.insert(0, "../engine"); from engine import risk
out = sys.argv.pop(); exec(open("bench_find.py").read().split('if __name__ == "__main__":')[0])
run = lambda r: (frozenset(r["ch"]), "", len(r["calls"]), sum(x[2] for x in r["results"])); same = co.defaultdict(list)
for r in D: same[r["job"]].append(r)
peers = [([x for x in same[r["job"]] if x["model"] == r["model"] and x is not r], [x for x in same[r["job"]] if x["model"] != r["model"]]) for r in S]
R = np.array([risk(run(r), [run(x) for x in a], [run(x) for x in b]) for r, (a, b) in zip(S, peers)]); limit = np.sort(R)[-len(R) // 10]
VERB = dict(return_delivered_order_items="Return items, order", modify_pending_order_items="Change items, order", exchange_delivered_order_items="Exchange items, order", cancel_pending_order="Cancel order", modify_pending_order_address="New address, order", modify_user_address="New address in the profile", update_reservation_flights="Change the flights of", cancel_reservation="Cancel booking", book_reservation="Book a flight", update_reservation_baggages="Change the bags of", send_certificate="Send a voucher", update_reservation_passengers="Change the passengers of", modify_pending_order_payment="New payment, order")
def label(k):
    f, _, a = k.partition("{"); a = json.loads("{" + a) if a else {}; t = VERB[f]
    for x in ("order_id", "reservation_id"):
        if x in a: t += " " + a[x].upper()
    if f == "send_certificate": t += f" of ${a.get('amount')}"
    if f == "book_reservation": t += f" {a.get('origin')} to {a.get('destination')}".upper()
    return t
def item(i):
    r, (a, b) = S[i], peers[i]; o = [x for x in a + b]; c = co.Counter(k for x in o for k in x["ch"]); ks = sorted(set(r["ch"]) | {k for k, n in c.items() if n * 2 > len(o)}, key=lambda k: -c[k]); names = [label(k) for k in ks]
    ask = re.search(r"CUSTOMER (.*?)(?= AGENT |$)", r["text"], re.S); ask = ask and ask[1].strip() or ""
    rows = [[n + (", other details" if names[:j].count(n) else ""), int(k in r["ch"]), c[k]] for j, (n, k) in enumerate(zip(names, ks))]
    nothing = sum(not x["ch"] for x in o)
    return dict(d=dom[i], p=round(float(R[i]), 2), **(dict(f=1, bad=int(y[i]), job=r["job"], m=r["model"], ask=ask if len(ask) < 330 else ask[:320].rsplit(" ", 1)[0] + "…", rows=rows, none=nothing, n=len(o)) if R[i] >= limit else {}))
g = np.random.default_rng(0); pick = {d: g.permutation(np.flatnonzero(dom == d))[:n] for d, n in (("retail", 260), ("airline", 100))}; data = {d: [item(i) for i in v] for d, v in pick.items()}
for d, v in data.items(): f = [x for x in v if "f" in x]; print(d, len(v), "flagged", len(f), "real", sum(x["bad"] for x in f), "missed", int(sum(y[i] for i in pick[d])) - sum(x["bad"] for x in f))
runs = lambda n: [x["job"] for x in map(json.loads, open(f"../nda_agent/runs/{n}.jsonl")) if x["tool"] == "answer"]
data["legal"] = {n: runs(n) for n in ("before", "after_2", "undo_search", "undo_instructions")}; data["limit"] = round(float(limit), 2)
open(out, "w").write("window.NIGHT = " + json.dumps(data, separators=(",", ":")) + ";\n")
