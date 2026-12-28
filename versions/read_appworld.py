"""Read the public AppWorld runs. Bundles are opened in memory only, because their licence allows public copies only in encrypted form.
Needs the packages appworld and cryptography.
usage: python read_appworld.py runs LEADERBOARD_REPO OUT.pkl.gz     (github.com/StonyBrookNLP/appworld-leaderboard, with Git LFS)
       python read_appworld.py setup DATA_BUNDLE OUT.pkl            (starting state of each job, appworld-data-0.2.0.bundle)"""
import glob, gzip, hashlib, importlib.util, io, json, pickle, re, sys, zipfile
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
APPS = "admin amazon file_system gmail phone simple_note splitwise spotify todoist venmo".split()
def opened(path):  # same method as `appworld unpack`
    C = {}; [exec(l, C) for l in open(importlib.util.find_spec("appworld").submodule_search_locations[0] + "/common/constants.py") if re.match(r"(PASSWORD|SALT)\s*=", l)]
    b = open(path, "rb").read(); k = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=C["SALT"], iterations=100000).derive(C["PASSWORD"].encode()); d = Cipher(algorithms.AES(k), modes.CFB(b[:16])).decryptor()
    return zipfile.ZipFile(io.BytesIO(d.update(b[16:]) + d.finalize()))
h = lambda x: hashlib.md5(x.encode()).hexdigest()[:10]
norm = lambda v: sorted((norm(x) for x in v), key=str) if isinstance(v, list) else {k: norm(x) for k, x in v.items()} if isinstance(v, dict) else re.sub(r"\s+", " ", str(v)).strip().lower().removesuffix(".0")
def changes(app, text):  # one fingerprint for each database change
    out = []
    for l in text.splitlines():
        try: q, v = json.loads(l)[:2]
        except ValueError: continue
        if "_fts" in q or "notifications" in q or re.match(r"UPDATE (users|payment_cards) ", q): continue    # search tables, notices, and balances that depend on the order
        v = v if isinstance(v, list) else [v]; m = re.match(r"INSERT INTO \w+ \((.*?)\)", q); cols = m[1].split(", ") if m else re.findall(r"([\w.]+) ?(?:=|IN|<|>)+ ?\(?\?", q)
        keep = [(c, x) for c, x in zip(cols, v) if not re.search(r"record_hash|_at$|datetime|token|^global_|balance", c)] if len(cols) == len(v) else [("", x) for x in v]
        out.append((app, " ".join(q.split()[:3])[:40], h(json.dumps(norm([list(k) for k in keep]), sort_keys=True))))
    return out
def runs(repo):
    out = []
    for p in sorted(glob.glob(repo + "/experiments/outputs/*/leaderboard.bundle")):
        n = p.split("/")[-2]; z = opened(p); names = set(z.namelist()); agent = re.match(r"(.*)_test_\w+$", n)[1]; print(n, flush=True)
        for t in sorted({x.split("/")[2] for x in names if "/tasks/" in x}):
            rd = lambda f: z.read(f"{n}/tasks/{t}/{f}").decode("utf-8", "replace") if f"{n}/tasks/{t}/{f}" in names else ""
            c = {k: int(v) for k, v in re.findall(r"Num (Passed|Failed|Total)\s+Tests : (\d+)", rd("evaluation/report.md"))}; status = answer = None
            for l in rd("dbs/supervisor.jsonl").splitlines():
                if '"UPDATE tasks SET' in l: q, v = json.loads(l)[:2]; w = dict(zip(re.findall(r"([\w.]+) ?= ?\?", q), v)); status = w.get("status", status); answer = w.get("answer", answer)
            answer = "none" if answer in (None, "null", '"<<NOT_GIVEN>>"') else ",".join(sorted(re.sub(r"\.0+$", "", x.strip()) for x in str(answer).strip('"').lower().replace("$", "").split(",")))
            log = rd("logs/environment_io.md"); out.append(dict(agent=agent, task=t, ok=bool(c) and c.get("Failed") == 0, db=[x for a in APPS for x in changes(a, rd(f"dbs/{a}.jsonl"))], status=status, answer=answer if len(answer) < 25 else h(answer),
                turns=log.count("### Environment Interaction"), errors=log.count("Execution failed") + log.count("Traceback")))
    return out
def setup(bundle):
    z = opened(bundle); S = {}
    for f in z.namelist():
        m = re.search(r"/tasks/([^/]+)/dbs/(.*)\.jsonl$", f)
        if m and m[2] in APPS: S.setdefault(m[1], set()).update(changes(m[2], z.read(f).decode("utf-8", "replace")))
    return S
if __name__ == "__main__":
    x = {"runs": runs, "setup": setup}[sys.argv[1]](sys.argv[2]); (gzip.open if sys.argv[3].endswith(".gz") else open)(sys.argv[3], "wb").write(pickle.dumps(x)); print("DONE", len(x))
