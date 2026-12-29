"""python docs/test_try.py    Pages serves only docs/, so docs/ holds copies. This fails when a copy differs from its original."""
import os, sys
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
COPIES = {"py/unsaid.py": "unsaid.py", "py/engine/engine.py": "engine/engine.py",
          "example/old.jsonl": "nda_agent/runs/before.jsonl", "example/new.jsonl": "nda_agent/runs/after_2.jsonl",
          "example/again.jsonl": "nda_agent/runs/after_1.jsonl",   # the new version run again, as nda_agent/replay.py does
          "example/undo_search.jsonl": "nda_agent/runs/undo_search.jsonl", "example/undo_instructions.jsonl": "nda_agent/runs/undo_instructions.jsonl",
          "example/key.json": "nda_agent/key.json"}
bad = [(c, o) for c, o in COPIES.items() if open(os.path.join(here, c), "rb").read() != open(os.path.join(root, o), "rb").read()]
if bad: sys.exit("These copies differ. Refresh them from the unsaid folder:\n" + "\n".join(f"  cp {o} docs/{c}" for c, o in bad))
print("ok")
