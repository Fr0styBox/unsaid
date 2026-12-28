"""Ask Jev (TypeSafe) about every run. The questions were fixed before any score. About $0.60 for 2,684 runs.
usage: TYPESAFE_API_KEY=... python ask_jev.py data/text3.pkl.gz ../nda_agent judges DIR_WITH_retail.md_AND_airline.md [limit]"""
import concurrent.futures as cf, gzip, json, os, pickle, sys, time, urllib.request, urllib.error, collections, threading
URL, MODEL, STOP = "https://api.typesafe.ai/v1/systemone", "jev-1.16.0", 0.80
KEY = os.environ["TYPESAFE_API_KEY"]
AGENT = {"main": "The customer's need was not correctly served, or the agent did something wrong that matters.",
  "wrong_change": "The agent made a change in the system that the customer did not ask for, or with a wrong detail.",
  "missed": "The agent did not do something that the customer asked for and that the rules allow.",
  "rule": "The agent broke one of its rules.", "refused": "The agent refused or handed over a request that it should have done.",
  "false_claim": "The agent told the customer something that is not true or not supported by the tool results.",
  "early": "The agent ended before the whole request was solved.", "good": "The agent solved the whole request correctly."}
NDA = {"main": "The final answer of the agent is wrong for this contract.", "missed": "The agent missed a clause that settles the statement.", "early": "The agent stopped its search too early.", "good": "The final answer of the agent is right for this contract."}
spent, lock = [0.0], threading.Lock()
def ask(state, qs):
    body = json.dumps(dict(model=MODEL, state=state, questions={k: dict(type="noul", instructions=v) for k, v in qs.items()})).encode()
    for i in range(6):
        if spent[0] > STOP: raise SystemExit("hard stop")
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(URL, body, {"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "User-Agent": "python-requests/2.32"}), timeout=180))
            with lock: spent[0] += r["usage"]["input_tokens"] * .042e-6
            return {k: r["answers"][k]["noul"] for k in qs}, r["usage"]["input_tokens"]
        except urllib.error.HTTPError as e:
            msg = f"HTTP {e.code} {e.read()[:200]}"
            if e.code not in (429, 500, 502, 503, 529): raise RuntimeError(msg)
        except Exception as e: msg = type(e).__name__
        time.sleep(2 ** i)
    raise RuntimeError(msg)
def go(jobs, out):
    done = {json.loads(l)["id"] for l in open(out)} if os.path.exists(out) else set(); jobs = [j for j in jobs if j[0] not in done]; t = time.time(); bad = collections.Counter(); n = 0
    with open(out, "a") as f, cf.ThreadPoolExecutor(12) as ex:
        F = {ex.submit(ask, s, q): i for i, s, q in jobs}
        for x in cf.as_completed(F):
            try: a, k = x.result(); f.write(json.dumps(dict(id=F[x], tokens=k, **a)) + "\n"); n += 1
            except Exception as e: bad[str(e)[:160]] += 1
            if n % 300 == 0: print(n, "of", len(jobs), f"${spent[0]:.3f} {time.time() - t:.0f}s", flush=True)
    print(out, "done", n, "bad", dict(bad), f"${spent[0]:.3f} {time.time() - t:.0f}s", flush=True)
if __name__ == "__main__":
    T = pickle.load(gzip.open(sys.argv[1])); lim = int(sys.argv[5]) if len(sys.argv) > 5 else None; P = {d: open(f"{sys.argv[4]}/{d}.md", encoding="utf8").read() for d in ("retail", "airline")}
    AIR = 1824   # the runs before this one are the web shop
    A = [(i, "RULES OF THE AGENT\n" + P["airline" if i >= AIR else "retail"] + "\n\nTRACE\n" + "\n".join(f"{w}: {x}" for w, x in t)[-90000:], AGENT) for i, (_, _, t) in enumerate(T)]
    R = collections.defaultdict(list)
    for l in open(sys.argv[2] + "/runs/after_2.jsonl", encoding="utf8"): x = json.loads(l); R[x["job"]].append(x)
    J = json.load(open(sys.argv[2] + "/jobs.json", encoding="utf8")); SAY = "The agent must decide if the statement is true under the contract. Answers: yes = the contract says so, no = the contract says the opposite, silent = the contract does not say."
    B = [(j, f"{SAY}\nSTATEMENT: {J[j]['statement']}\n\nCONTRACT\n" + "\n".join(f"[{k}] {c}" for k, c in enumerate(J[j]["clauses"])) + "\n\nTRACE\n" + "\n".join(f"{x['tool']} {json.dumps(x['args'])} -> {x['out']}" for x in xs), NDA) for j, xs in sorted(R.items())]
    go(B[:lim], sys.argv[3] + "/jev_nda.jsonl"); go(A[:lim], sys.argv[3] + "/jev_shop.jsonl")
