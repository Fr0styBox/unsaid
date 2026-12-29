"""Unsaid: which answers did your last update break, and which change did it?

  python unsaid.py --demo
  python unsaid.py --old old.jsonl --new new.jsonl --setup old.json new.json --run "python agent.py {setup} {out}"
                                                                finds the suspects and tests each one. With --watch in place of --new: by itself, after an alarm
  python unsaid.py --old old.jsonl --new new.jsonl --undo "search tool=undo1.jsonl" --undo "instructions=undo2.jsonl" [--key key.json] [--save lessons.json]
  python unsaid.py --old old.jsonl --watch live.jsonl           24/7: reviews each run in the moment that it finishes
  python unsaid.py --old old.jsonl --fingerprint old.prints     then delete old.jsonl, and use --old old.prints at the next update

A log has one line for each tool call: {"job": "J001", "tool": "find", "args": [...], "out": "..."}. The line with tool "answer" holds the answer in args[0].
Add --also other.jsonl for the same jobs done by another agent or model: the ranking gets better.
A setup is a JSON list of what your product runs with: {"prompt": "v2.md", "model": "..."}. No keys or passwords in it. Run the command where your tools cannot reach real customers.
An undo log is the new version with one change taken back. No answer key is needed. With a key, wrong answers are counted too."""
import argparse, atexit, collections, hashlib, json, os, secrets, shlex, shutil, subprocess, sys, tempfile, time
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

def experiments(old, new, command, folder):
    """Each entry that differs between the 2 setups is 1 suspect. Runs the new setup again as it is (what comes back by luck?), and with each suspect taken back"""
    A, B = (json.load(open(p, encoding="utf-8")) for p in (old, new)); names = [k for k in {**B, **A} if A.get(k) != B.get(k)]; logs = []
    if not names: sys.exit("Nothing in the setup changed. Look outside it: the model of your provider, the data, or the jobs")
    print(f"{len(names)} suspect{'s' * (len(names) > 1)}: {', '.join(names)}", flush=True)
    for i, name in enumerate([None, *names]):
        s = dict(B)
        if name: s.pop(name, None); s.update({name: A[name]} if name in A else {})
        setup, out = (os.path.join(folder, f"{i}.{x}") for x in ("json", "jsonl")); json.dump(s, open(setup, "w", encoding="utf-8")); print(f"Test {i + 1} of {len(names) + 1}: {'take back the ' + name if name else 'change nothing, run again'}", flush=True)
        try: ok = subprocess.run([x.replace("{setup}", setup).replace("{out}", out) for x in shlex.split(command)]).returncode == 0
        except OSError as err: sys.exit(f"Cannot start your command: {err}")
        if not ok or not os.path.exists(out): sys.exit(f"Cannot test this setup, your command stopped: {s}")
        logs.append((name, out))
    return logs[0][1], logs[1:]

def check(old, new, undo, key=None, salt=None, also=(), again=None):
    W, nc = read(new); O, oc = recall(old, [W] + [read(p)[0] for p in [*[p for _, p in undo], *[again] * bool(again)]], salt) if salt else read(old); jobs = sorted(set(O) & set(W)); lost = sorted(set(O) - set(W))
    if not jobs: sys.exit("The old and the new log have no job in common")
    groups = collections.defaultdict(list)
    for j in jobs:
        if O[j][0] != W[j][0]: groups[W[j][0]].append(j)   # one problem = the same new answer
    changed = [j for v in groups.values() for j in v]; wrong = lambda A: sum(A[j][0] != key[j]["answer"] for j in jobs if j in A) if key else None
    rows, logs, same = [], [(O, oc)], {}; fixed = lambda A: {j for j in changed if j in A and A[j][0] == O[j][0]}; back = lambda A: len(fixed(A)); N, c2 = read(again) if again else ({}, nc); luck = back(N)
    for name, path in undo:
        U, uc = read(path); logs.append((U, uc)); same[name] = fixed(U)
        rows.append(dict(change=name, came_back=back(U), wrong=wrong(U), calls=mean(uc, jobs), missing=sum(j not in U for j in jobs)))
    # guilty = taking it back restores half of the changed answers, and 1.5 times as many as the next change and as luck. If not: do not guess
    top = sorted(rows, key=lambda r: -r["came_back"]); best = top[0] if top else None
    clear = best and len(changed) >= 3 and best["came_back"] * 2 >= len(changed) and best["came_back"] >= 1.5 * max(luck, *[r["came_back"] for r in top[1:]], 0)
    # together = each undo alone repairs the same jobs, at least half of the changed ones and 1.5 times luck: these changes only fail in company
    enough = lambda n: len(changed) >= 3 and n * 2 >= len(changed) and n >= 1.5 * luck; pair = [n for n in same if enough(len(same[n]))]
    together = pair if again and not clear and len(pair) > 1 and enough(len(set.intersection(*(same[n] for n in pair)))) else None
    # a hint, not a verdict: only 1 undo brings the number of tool calls at least half of the way back, and luck does not
    a, b = mean(oc, jobs), mean(nc, jobs); way = lambda calls: (calls - b) / (a - b) if abs(a - b) > .2 * a else 0; near = [r["change"] for r in rows if way(r["calls"]) >= .5]
    more = [read(p) for p in also]
    return dict(jobs=len(jobs), no_answer=lost, calls=[mean(oc, jobs), mean(nc, jobs)], groups=groups, changed=len(changed), wrong=[wrong(O), wrong(W)], undo=rows, luck=luck if again else None, hint=near[0] if len(near) == 1 and way(mean(c2, jobs)) < .5 else None, guilty=best["change"] if clear else None, together=together, answers=(O, W),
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

def watch(old, live, also=(), wait=1, alarm=3, find=None):
    """Continuous review. The old version and the other models are the reference, so a repeated failure never becomes normal.
    find(log) starts after an alarm, when each job has finished once"""
    O, oc = read(old); more = [read(p) for p in also]; steps, seen, open_ = collections.Counter(), 0, collections.defaultdict(set); lines = collections.defaultdict(list); last = {}
    for line in follow(live, wait):
        if not line.strip(): continue
        try: x = json.loads(line); j = x["job"]; steps[j] += 1; lines[j].append(line); done = x["tool"] == "answer" and [*x["args"], "", ""][:3]
        except (ValueError, KeyError, TypeError): print(f"skipped, not in the log format: {line.strip()[:80]}", flush=True); continue
        if not done: continue
        A, c = {j: done}, {j: steps.pop(j)}; seen += 1; last[j] = lines.pop(j)
        if j not in O: print(f"{seen}  {j}  new job, no reference yet", flush=True); continue
        r = risk(run(A, c, j), [run(O, oc, j)], [run(B, d, j) for B, d in more if j in B]); new = done[0] != O[j][0]
        print(f"{seen}  {j}  risk {r:.2f}  {'CHANGED ' + str(O[j][0]) + ' -> ' + str(done[0]) if new else 'ok'}", flush=True)
        if new:
            g = open_[str(done[0])]; g.add(j)
            if len(g) == alarm: print(f"ALARM  {alarm} jobs now say '{done[0]}': {', '.join(sorted(g))}. {'The undo tests start when each job has finished once' if find else 'Run the undo tests to find the cause'}.", flush=True)
        if find and set(O) <= set(last) and any(len(g) >= alarm for g in open_.values()): find([x for v in last.values() for x in v]); find = None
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
    if r["luck"] is not None: print(f"Change nothing, run again: {r['luck']} of {r['changed']} answers come back by luck")
    for u in r["undo"]: print(f"Undo {u['change']}: {u['came_back']} of {r['changed']} answers come back" + (f", {u['wrong']} wrong" if u["wrong"] is not None else "") + f", {u['calls']} tool calls for each job" + (f". Warning: {u['missing']} jobs are missing in this log" if u["missing"] else ""))
    if r["undo"]: print(f"\nVerdict: {'take back the ' + r['guilty'] if r['guilty'] else ' and '.join(r['together']) + ' only fail together. Take back 1 of them, any one is enough' if r['together'] else 'not clear yet. Do not guess, run more test jobs or passes' + ('. Look first at the ' + r['hint'] + ': only this undo brings the tool calls back' if r['hint'] else '')}.")

def lessons(r):
    """What stays when the logs are deleted: counts only. No job, no question, no answer text. A label that fewer than 3 jobs share becomes "other"."""
    O, W = r["answers"]; seen = collections.Counter(v for j in W if j in O for v in {O[j][0], W[j][0]}); label = lambda v: v if seen[v] >= 3 else "other"
    return dict(jobs=r["jobs"], calls=r["calls"], changed=dict(collections.Counter(f"{label(O[j][0])} -> {label(b)}" for b, v in r["groups"].items() for j in v)), guilty=r["guilty"], undo=[{k: u[k] for k in ("change", "came_back")} for u in r["undo"]])

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--old"); p.add_argument("--new"); p.add_argument("--undo", action="append", default=[], metavar="NAME=LOG"); p.add_argument("--also", action="append", default=[], metavar="LOG"); p.add_argument("--key"); p.add_argument("--save"); p.add_argument("--setup", nargs=2, metavar=("OLD", "NEW")); p.add_argument("--run", metavar="COMMAND"); p.add_argument("--watch", metavar="LIVE_LOG"); p.add_argument("--fingerprint", metavar="OUT"); p.add_argument("--demo", action="store_true"); a = p.parse_args()
    if a.demo:
        d = os.path.join(HERE, "nda_agent", "runs", "").replace("\\", "/"); a.old, a.new, a.key = d + "before.jsonl", d + "after_2.jsonl", HERE + "/nda_agent/key.json"; w = HERE.replace("\\", "/") + "/nda_agent/"; a.setup = [w + "old.json", w + "new.json"]; a.run = shlex.join([sys.executable.replace("\\", "/"), w + "replay.py", "{setup}", "{out}"]); print("Replay: recorded runs stand in for the agent.")
    if a.fingerprint and a.old: fingerprint(a.old, a.fingerprint, salt()); print(f"Saved {a.fingerprint}: salted hashes and step counts, no text. You can delete {a.old}. Keep unsaid.salt private."); sys.exit()
    if bool(a.setup) != bool(a.run): p.error("--setup needs --run, and --run needs --setup")
    tmp = tempfile.mkdtemp(prefix="unsaid"); atexit.register(shutil.rmtree, tmp, True)
    if a.watch and a.old:
        def find(log):
            new = os.path.join(tmp, "new.jsonl"); open(new, "w", encoding="utf-8").writelines(log); again, undo = experiments(*a.setup, a.run, tmp); report(check(a.old, new, undo, again=again, also=a.also)); [os.remove(os.path.join(tmp, x)) for x in os.listdir(tmp)]
        try: watch(a.old, a.watch, a.also, find=find if a.setup else None)
        except KeyboardInterrupt: sys.exit()
    if not (a.old and a.new): p.error("give --old and --new, or --demo")
    if any("=" not in u for u in a.undo): p.error("--undo needs NAME=LOG")
    again, undo = experiments(*a.setup, a.run, tmp) if a.setup else (None, [u.split("=", 1) for u in a.undo])
    r = check(a.old, a.new, undo, json.load(open(a.key, encoding="utf-8")) if a.key else None, salt() if a.old.endswith(".prints") else None, a.also, again); print(); report(r)
    if a.save: json.dump(lessons(r), open(a.save, "w", encoding="utf-8"), indent=1); print(f"\nSaved counts only: {a.save}")
