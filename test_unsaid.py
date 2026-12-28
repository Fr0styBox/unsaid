"""python test_unsaid.py"""
import json
from unsaid import check, lessons
R = "nda_agent/runs/"; undo = [("search tool", R + "undo_search.jsonl"), ("instructions", R + "undo_instructions.jsonl")]; key = json.load(open("nda_agent/key.json", encoding="utf-8"))
got = [check(R + "before.jsonl", R + f"after_{i}.jsonl", undo, key) for i in (1, 2, 3, 4)]
assert [r["changed"] for r in got] == [11, 15, 11, 16] and [r["wrong"] for r in got] == [[14, 22], [14, 24], [14, 17], [14, 25]]
assert [r["guilty"] for r in got] == ["instructions", "instructions", None, None]   # two clear passes, two "do not guess"
assert got[1]["groups"]["yes", "silent"][0] == "J003" and [u["wrong"] for u in got[1]["undo"]] == [23, 16]
kept = json.dumps(lessons(got[1])); assert "J003" not in kept and "clause" not in kept.lower()                # no job and no text stays
same = check(R + "before.jsonl", R + "before.jsonl", undo); assert same["changed"] == 0 and same["guilty"] is None
import os, tempfile
with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f: f.write('{"id": 1}\n')
try: check(f.name, f.name, []); raise AssertionError
except SystemExit as e: assert "not in the log format" in str(e)
os.unlink(f.name); print("ok")
