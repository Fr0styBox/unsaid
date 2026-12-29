"""What try-worker.js calls. All logic is in unsaid.py: this file only hands files to it and turns the result into JSON."""
import contextlib, io, json, sys
import unsaid

def read(path):
    """unsaid.read, with the line number when a line is wrong"""
    try: return unsaid.read(path)
    except UnicodeDecodeError: sys.exit(f"{path}: this is not a text file. A log has 1 JSON line for each tool call")
    except SystemExit as e:
        R = unsaid.Runs()
        with open(path, encoding="utf-8-sig") as f:
            for n, line in enumerate(f, 1):
                if line.strip():
                    try: R.add(line)
                    except (ValueError, KeyError, TypeError): sys.exit(f"{e} (line {n})")
        raise

def tools(o):
    answers, calls = read(o["log"]); names = set()
    with open(o["log"], encoding="utf-8-sig") as f:
        for line in f:
            if line.strip(): names.add(str(json.loads(line)["tool"]))
    return dict(tools=sorted(names - {"answer"}), jobs=len(answers))

def check(o):
    unsaid.ACTIONS.clear(); unsaid.ACTIONS.update(a.strip() for a in o["actions"] if a.strip())
    key = None
    if o["key"]:
        try: key = unsaid.load(o["key"])
        except ValueError as e: sys.exit(f"The answer key is not correct JSON: {e}")
    try: r = unsaid.check(o["old"], o["new"], [(u["name"], u["path"]) for u in o["undo"]], key, also=o["also"], again=o["again"])
    except (SystemExit, UnicodeDecodeError):
        for p in [o["old"], o["new"], *[u["path"] for u in o["undo"]], *o["again"], *o["also"]]: read(p)   # says which line
        raise
    except (KeyError, TypeError):
        if key is None: raise
        sys.exit('The answer key does not fit these logs. It needs 1 entry for each job: {"J001": {"answer": "yes"}}')
    out = io.StringIO()
    with contextlib.redirect_stdout(out): unsaid.report(r)
    return dict(unsaid.view(r), risk=r["risk"], text=out.getvalue())   # risk: every job, not only the changed ones

def call(op, args):
    try: return json.dumps(dict(result={"tools": tools, "check": check}[op](json.loads(args))))
    except SystemExit as e: return json.dumps(dict(error=str(e)))
    except Exception as e: return json.dumps(dict(error=f"{type(e).__name__}: {e}"))
