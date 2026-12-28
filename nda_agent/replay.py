"""Plays back a recorded run in place of the agent, so that the demo costs nothing. usage: replay.py SETUP OUT
Your own command takes the same 2 files: it reads the setup, runs your agent on every job, and writes the log to OUT."""
import json, os, shutil, sys
RUNS = {("instructions_new.md", "short"): "after_1", ("instructions_new.md", "full"): "undo_search", ("instructions_old.md", "short"): "undo_instructions"}
s = json.load(open(sys.argv[1])); name = RUNS.get((s.get("instructions"), s.get("search"))) or sys.exit(f"no recorded run for {s}")
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs", name + ".jsonl"), sys.argv[2])
