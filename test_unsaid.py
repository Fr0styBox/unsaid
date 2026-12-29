"""python test_unsaid.py"""
import json
from unsaid import check, lessons
R = "nda_agent/runs/"; undo = [("search tool", R + "undo_search.jsonl"), ("instructions", R + "undo_instructions.jsonl")]; key = json.load(open("nda_agent/key.json", encoding="utf-8"))
got = [check(R + "before.jsonl", R + f"after_{i}.jsonl", undo, key) for i in (1, 2, 3, 4)]
assert [r["changed"] for r in got] == [11, 15, 11, 16] and [r["wrong"] for r in got] == [[14, 22], [14, 24], [14, 17], [14, 25]]
assert [r["guilty"] for r in got] == ["instructions", "instructions", None, None]   # two clear passes, two "do not guess"
assert sorted(map(len, got[1]["groups"].values())) == [2, 13] and "J003" in got[1]["groups"]["silent"] and [u["wrong"] for u in got[1]["undo"]] == [23, 16]
kept = json.dumps(lessons(got[1])); assert "J003" not in kept and "clause" not in kept.lower()                # no job and no text stays
same = check(R + "before.jsonl", R + "before.jsonl", undo); assert same["changed"] == 0 and same["guilty"] is None
import os, tempfile
def log(*rows):
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f: f.writelines(json.dumps(x) + "\n" for x in rows)
    return f.name
say = lambda job, args: dict(job=job, tool="answer", args=args)
def stops(old, new, text):
    try: check(old, new, []); raise AssertionError(text)
    except SystemExit as e: assert text in str(e)
stops(log({"id": 1}), log({"id": 1}), "not in the log format"); stops(log(say("1", "hold")), log(say("1", "high")), "not in the log format"); stops(log(say("1", ["a"])), log(say("2", ["a"])), "no job in common")
a, b = log(say("1", ["Acme Corp must pay Jane Doe 40000"])), log(say("1", ["no"])); one = check(a, b, [("x", a)])
assert "Acme" not in json.dumps(lessons(one)) and one["guilty"] is None                                       # client text never stays, 1 job is no proof
assert check(R + "before.jsonl", R + "after_2.jsonl", [("x", a)])["undo"][0]["missing"] == 60
# zero data retention: the log is gone, the verdict is the same
from unsaid import fingerprint
S = b"x" * 32; f = log(); fingerprint(R + "before.jsonl", f, S); raw = open(f).read(); assert len(raw.splitlines()) == 60 and "J003" not in raw and "silent" not in raw and "lause" not in raw
for i in (1, 2, 3, 4):
    a, b = check(R + "before.jsonl", R + f"after_{i}.jsonl", undo), check(f, R + f"after_{i}.jsonl", undo, salt=S)
    assert (a["changed"], a["guilty"], a["calls"], a["undo"], dict(a["groups"]), a["risk"]) == (b["changed"], b["guilty"], b["calls"], b["undo"], dict(b["groups"]), b["risk"])
# the engine: the day 1 risk is signals 1 and 2, and runs of other agents have 1 vote
from engine.engine import risk, signals
x, y, z = (frozenset("ab"), "", 3, 0), (frozenset("a"), "", 3, 0), (None, "", 0, 0)
for r in (x, y): s = signals(r, [x, y, z, y]); assert abs(risk(r, [x, y, z, y]) - (1 - (s[0] + s[1]) / 2)) < 1e-9
assert risk(z, [x, y, z]) == 1 and risk(x, [x]) == 0 and risk(x, [x], [z]) == .5
assert check(R + "before.jsonl", R + "after_2.jsonl", undo, also=[R + "after_1.jsonl"])["changed"] == 15
# continuous review: the same changes as the check after the update, and a broken line does not stop it
from unsaid import watch
seen, groups = watch(R + "before.jsonl", R + "after_2.jsonl", wait=0); assert seen == 60 and sorted(map(len, groups.values())) == [2, 13]
assert watch(R + "before.jsonl", log("not a run", say("J000", ["yes"]), say("new", ["x"])), wait=0)[0] == 2
# finds the suspects itself, tests each one, and never blames the wrong one
from unsaid import experiments
import shlex, sys
box = lambda: tempfile.mkdtemp(); me = shlex.quote(sys.executable.replace("\\", "/")); play = me + " nda_agent/replay.py {setup} {out}"
again, found = experiments("nda_agent/old.json", "nda_agent/new.json", play, box()); assert [n for n, _ in found] == ["search", "instructions"]
r = check(R + "before.jsonl", R + "after_2.jsonl", found, again=again); assert (r["luck"], [u["came_back"] for u in r["undo"]], r["guilty"]) == (5, [6, 11], "instructions")
all_ = [check(R + "before.jsonl", R + f"after_{i}.jsonl", found, again=R + f"after_{k}.jsonl") for i in (1, 2, 3, 4) for k in (1, 2, 3, 4) if i != k]
assert [r["guilty"] for r in all_].count("instructions") == 6 and [r["guilty"] for r in all_].count(None) == 6 and all(r["hint"] == "instructions" for r in all_)
assert check(R + "before.jsonl", R + "after_2.jsonl", found, again=found[1][1])["guilty"] is None                  # luck brings back as much: no verdict
def fails(text, *args):
    try: experiments(*args, box()); raise AssertionError(text)
    except SystemExit as e: assert text in str(e)
fails("Nothing in the setup changed", "nda_agent/new.json", "nda_agent/new.json", play); fails("your command stopped", "nda_agent/old.json", "nda_agent/new.json", me + " -c 'raise SystemExit(1)'"); fails("Cannot start", "nda_agent/old.json", "nda_agent/new.json", "no-such-program")
# a small agent that really runs: 3 changes, and only the model breaks it
d = box(); w = lambda n, x: (open(os.path.join(d, n), "w").write(x), os.path.join(d, n).replace("\\", "/"))[1]
agent = w("agent.py", '''import json, sys
s = json.load(open(sys.argv[1]))
with open(sys.argv[2], "w") as f:
    for i in range(20): print(json.dumps(dict(job=f"J{i}", tool="answer", args=["no" if s["model"] == "small" and i % 2 else "yes"])), file=f)
''')
old, new = w("old.json", '{"model": "big", "prompt": "v1"}'), w("new.json", '{"model": "small", "prompt": "v2", "tone": "warm"}'); live = [os.path.join(d, x) for x in ("old.jsonl", "new.jsonl")]
import subprocess
for s_, o in zip((old, new), live): subprocess.run([sys.executable, agent, s_, o], check=True)
again, found = experiments(old, new, f"{me} {shlex.quote(agent)} {{setup}} {{out}}", box()); r = check(*live, found, again=again)
assert [n for n, _ in found] == ["model", "prompt", "tone"] and (r["changed"], r["luck"], r["guilty"]) == (10, 0, "model")
# 2 changes that only fail together: name both. If each one repairs other jobs, do not
def two(blocked):
    d = box(); f = os.path.join(d, "a.py").replace("\\", "/"); p = lambda n: os.path.join(d, n).replace("\\", "/")
    open(f, "w").write("import json, sys\ns = json.load(open(sys.argv[1])); a, b = s['a'], s['b']\nwith open(sys.argv[2], 'w') as o:\n    for i in range(12): print(json.dumps(dict(job=f'T{i}', tool='answer', args=['blocked' if " + blocked + " else 'done'])), file=o)\n")
    for n, s in ("old", {"a": 0, "b": 0}), ("new", {"a": 1, "b": 1}): json.dump(s, open(p(n + ".json"), "w")); subprocess.run([sys.executable, f, p(n + ".json"), p(n + ".jsonl")], check=True)
    again, found = experiments(p("old.json"), p("new.json"), f"{me} {shlex.quote(f)} {{setup}} {{out}}", box()); return check(p("old.jsonl"), p("new.jsonl"), found, again=again)
r = two("a and b and i < 6"); assert (r["guilty"], r["together"]) == (None, ["a", "b"])
r = two("(a and i < 3) or (b and 3 <= i < 6)"); assert (r["guilty"], r["together"]) == (None, None)
assert all(r["together"] is None for r in all_)                                                                    # the 12 recorded tries: no false pair
# after an alarm, watch mode starts the tests by itself, 1 time, with every job in the log
calls = []; watch(R + "before.jsonl", R + "after_2.jsonl", wait=0, find=calls.append); assert len(calls) == 1 and len({json.loads(x)["job"] for x in calls[0]}) == 60
calls = []; watch(R + "before.jsonl", R + "before.jsonl", wait=0, find=calls.append); assert not calls
print("ok")
