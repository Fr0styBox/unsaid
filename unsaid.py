"""Unsaid: which answers did your last update break, and which change did it?

  python unsaid.py --demo
  python unsaid.py --old old.jsonl --new new.jsonl --undo "search tool=undo1.jsonl" --undo "instructions=undo2.jsonl" [--key key.json] [--save lessons.json]
  python unsaid.py --old old.jsonl --watch live.jsonl           24/7: reviews each run in the moment that it finishes
  python unsaid.py --old old.jsonl --fingerprint old.prints     then delete old.jsonl, and use --old old.prints at the next update

A log has one line for each tool call: {"job": "J001", "tool": "find", "args": [...], "out": "..."}. The line with tool "answer" holds the answer in args[0].
Add --also other.jsonl for the same jobs done by another agent or model: the ranking gets better.
An undo log is the new version with one change taken back. No answer key is needed. With a key, wrong answers are counted too."""
import argparse, collections, hashlib, json, os, secrets, sys, time
from engine.engine import risk
HERE = os.path.dirname(os.path.abspath(__file__))

def read(path):
    """-> {job: (answer, clause, note)} and the number of tool calls for each job"""
    answers, calls = {}, collections.Counter()
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip(): continue
            try:
                x = json.loads(line); calls[x["job"]] += 1
                if not isinstance(x["args"], list): raise TypeError
                if x["tool"] == "answer": answers[x["job"]] = (list(x["args"]) + ["", ""])[:3]
            except (ValueError, KeyError, TypeError): sys.exit(f'{path}: this line is not in the log format. Expected {{"job": "J001", "tool": "find", "args": ["notice"], "out": "..."}}, got: {line.strip()[:120]}')
    if not answers: sys.exit(f"{path}: no line with tool \"answer\"")
    return answers, calls

def mark(text, salt): return hashlib.blake2b(text.encode(), key=salt, digest_size=12).hexdigest()

def salt():  # stays on your machine. Without it, nobody can test a guess against a fingerprint
    if not os.path.exists("unsaid.salt"): open("unsaid.salt", "w").write(secrets.token_hex(32))
    return bytes.fromhex(open("unsaid.salt").read())

def fingerprint(path, out, salt):
    """Zero data retention: 1 line for each job with 2 salted hashes and the number of steps. No text. The log can go."""
    A, c = read(path)
    with open(out, "w") as f: f.writelines(json.dumps(dict(job=mark(j, salt), result=mark(j + "|" + str(A[j][0]), salt), steps=c[j])) + "\n" for j in A)

def recall(path, logs, salt):  # old results from fingerprints: a result is known again only if a new run ends in the same way
    P = {x["job"]: x for x in map(json.loads, open(path))}; O, c = {}, collections.Counter()
    for j in {j for A in logs for j in A}:
        if mark(j, salt) in P: x = P[mark(j, salt)]; O[j] = (next((A[j][0] for A in logs if j in A and mark(j + "|" + str(A[j][0]), salt) == x["result"]), "(another answer)"), "", "(the log is deleted)"); c[j] = x["steps"]
    return O, c

def check(old, new, undo, key=None, salt=None, also=()):
    W, nc = read(new); O, oc = recall(old, [W] + [read(p)[0] for _, p in undo], salt) if salt else read(old); jobs = sorted(set(O) & set(W)); lost = sorted(set(O) - set(W))
    if not jobs: sys.exit("The old and the new log have no job in common")
    groups = collections.defaultdict(list)
    for j in jobs:
        if O[j][0] != W[j][0]: groups[W[j][0]].append(j)   # one problem = the same new answer
    changed = [j for v in groups.values() for j in v]; wrong = lambda A: sum(A[j][0] != key[j]["answer"] for j in jobs if j in A) if key else None
    rows, logs = [], [(O, oc)]
    for name, path in undo:
        U, uc = read(path); logs.append((U, uc)); back = [j for j in changed if j in U and U[j][0] == O[j][0]]
        rows.append(dict(change=name, came_back=len(back), wrong=wrong(U), calls=mean(uc, jobs), missing=sum(j not in U for j in jobs)))
    # guilty = taking it back restores half of the changed answers, and 1.5 times as many as the next change. If not: do not guess
    top = sorted(rows, key=lambda r: -r["came_back"]); best = top[0] if top else None
    clear = best and len(changed) >= 3 and best["came_back"] * 2 >= len(changed) and (len(top) == 1 or best["came_back"] >= 1.5 * top[1]["came_back"])
    more = [read(p) for p in also]
    return dict(jobs=len(jobs), no_answer=lost, calls=[mean(oc, jobs), mean(nc, jobs)], groups=groups, changed=len(changed), wrong=[wrong(O), wrong(W)], undo=rows, guilty=best["change"] if clear else None, answers=(O, W),
                risk={j: risk(run(W, nc, j), [run(A, c, j) for A, c in logs if j in A], [run(A, c, j) for A, c in more if j in A]) for j in jobs})

def follow(path, wait=1):  # like tail -f: every line, then wait for new ones. wait=0: stop at the end
    with open(path, encoding="utf-8") as f:
        part = ""
        while True:
            line = f.readline()
            if line: part += line
            elif not wait: return
            else: time.sleep(wait)
            if part.endswith("\n"): yield part; part = ""

def watch(old, live, also=(), wait=1, alarm=3):
    """Continuous review. The old version and the other models are the reference, so a repeated failure never becomes normal"""
    O, oc = read(old); more = [read(p) for p in also]; steps, seen, open_ = collections.Counter(), 0, collections.defaultdict(set)
    for line in follow(live, wait):
        if not line.strip(): continue
        try: x = json.loads(line); j = x["job"]; steps[j] += 1; done = x["tool"] == "answer" and [*x["args"], "", ""][:3]
        except (ValueError, KeyError, TypeError): print(f"skipped, not in the log format: {line.strip()[:80]}", flush=True); continue
        if not done: continue
        A, c = {j: done}, {j: steps.pop(j)}; seen += 1
        if j not in O: print(f"{seen}  {j}  new job, no reference yet", flush=True); continue
        r = risk(run(A, c, j), [run(O, oc, j)], [run(B, d, j) for B, d in more if j in B]); new = done[0] != O[j][0]
        print(f"{seen}  {j}  risk {r:.2f}  {'CHANGED ' + str(O[j][0]) + ' -> ' + str(done[0]) if new else 'ok'}", flush=True)
        if new:
            g = open_[str(done[0])]; g.add(j)
            if len(g) == alarm: print(f"ALARM  {alarm} jobs now say '{done[0]}': {', '.join(sorted(g))}. Run the undo tests to find the cause.", flush=True)
    return seen, open_

run = lambda A, c, j: (frozenset(), A[j][0], c[j], 0)   # what the engine sees: the result and the number of steps, no text
mean = lambda c, jobs: round(sum(c[j] for j in jobs) / max(1, len(jobs)), 1)

def report(r):
    O, W = r["answers"]; print(f"{r['jobs']} jobs. {r['changed']} answers changed. Tool calls for each job: {r['calls'][0]} -> {r['calls'][1]}.")
    if r["no_answer"]: print(f"The new version gave no answer for: {', '.join(r['no_answer'])}")
    if r["wrong"][0] is not None: print(f"Wrong answers: {r['wrong'][0]} -> {r['wrong'][1]}.")
    for b, js in sorted(r["groups"].items(), key=lambda x: -len(x[1])):
        js = sorted(js, key=lambda j: (-r["risk"][j], j)); j = js[0]; print(f"\n{len(js)} x  now say '{b}'   (highest risk first: {', '.join(js)})\n     {j} old: {O[j][2]}\n     {j} new: {W[j][2]}")
    if r["undo"]: print()
    for u in r["undo"]: print(f"Undo {u['change']}: {u['came_back']} of {r['changed']} answers come back" + (f", {u['wrong']} wrong" if u["wrong"] is not None else "") + f", {u['calls']} tool calls for each job" + (f". Warning: {u['missing']} jobs are missing in this log" if u["missing"] else ""))
    if r["undo"]: print(f"\nVerdict: {'take back the ' + r['guilty'] if r['guilty'] else 'not clear yet. Do not guess, run more test jobs or passes'}.")

def lessons(r):
    """What stays when the logs are deleted: counts only. No job, no question, no answer text. A label that fewer than 3 jobs share becomes "other"."""
    O, W = r["answers"]; seen = collections.Counter(v for j in W if j in O for v in {O[j][0], W[j][0]}); label = lambda v: v if seen[v] >= 3 else "other"
    return dict(jobs=r["jobs"], calls=r["calls"], changed=dict(collections.Counter(f"{label(O[j][0])} -> {label(b)}" for b, v in r["groups"].items() for j in v)), guilty=r["guilty"], undo=[{k: u[k] for k in ("change", "came_back")} for u in r["undo"]])

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--old"); p.add_argument("--new"); p.add_argument("--undo", action="append", default=[], metavar="NAME=LOG"); p.add_argument("--also", action="append", default=[], metavar="LOG"); p.add_argument("--key"); p.add_argument("--save"); p.add_argument("--watch", metavar="LIVE_LOG"); p.add_argument("--fingerprint", metavar="OUT"); p.add_argument("--demo", action="store_true"); a = p.parse_args()
    if a.demo:
        d = os.path.join(HERE, "nda_agent", "runs", "").replace("\\", "/"); a.old, a.new, a.key = d + "before.jsonl", d + "after_2.jsonl", HERE + "/nda_agent/key.json"; a.undo = ["search tool=" + d + "undo_search.jsonl", "instructions=" + d + "undo_instructions.jsonl"]
    if a.fingerprint and a.old: fingerprint(a.old, a.fingerprint, salt()); print(f"Saved {a.fingerprint}: salted hashes and step counts, no text. You can delete {a.old}. Keep unsaid.salt private."); sys.exit()
    if a.watch and a.old:
        try: watch(a.old, a.watch, a.also)
        except KeyboardInterrupt: sys.exit()
    if not (a.old and a.new): p.error("give --old and --new, or --demo")
    if any("=" not in u for u in a.undo): p.error("--undo needs NAME=LOG")
    r = check(a.old, a.new, [u.split("=", 1) for u in a.undo], json.load(open(a.key, encoding="utf-8")) if a.key else None, salt() if a.old.endswith(".prints") else None, a.also); report(r)
    if a.save: json.dump(lessons(r), open(a.save, "w", encoding="utf-8"), indent=1); print(f"\nSaved counts only: {a.save}")
