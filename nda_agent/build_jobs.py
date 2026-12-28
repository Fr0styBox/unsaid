"""ContractNLI (CC BY 4.0) -> jobs for the NDA agent. 1 question for each NDA. usage: python build_jobs.py CONTRACT_NLI_DIR JOBS.json KEY.json"""
import glob, json, random, sys
rng = random.Random(11); D = []
for n in ("test", "dev"): f = json.load(open(glob.glob(f"{sys.argv[1]}/**/{n}.json", recursive=True)[0])); lab = f["labels"]; D += [d for d in f["documents"] if 6000 < len(d["text"]) < 30000]
rng.shuffle(D); jobs, key, need, used = {}, {}, {"Entailment": 34, "Contradiction": 34, "NotMentioned": 32}, {}
A = {"Entailment": "yes", "Contradiction": "no", "NotMentioned": "silent"}
for d in D:
    an = d["annotation_sets"][0]["annotations"]
    for q in sorted(an, key=lambda q: (used.get(q, 0), rng.random())):
        c = an[q]["choice"]
        if need[c] > 0 and need[c] == max(need[x] for x in need if any(an[z]["choice"] == x for z in an)):
            j = f"J{len(jobs):03d}"; need[c] -= 1; used[q] = used.get(q, 0) + 1
            jobs[j] = dict(statement=lab[q]["hypothesis"], topic=lab[q]["short_description"], clauses=[d["text"][a:b].strip() for a, b in d["spans"]]); key[j] = dict(answer=A[c], clauses=an[q]["spans"], q=q, doc=d["id"]); break
json.dump(jobs, open(sys.argv[2], "w")); json.dump(key, open(sys.argv[3], "w")); print(len(jobs), "jobs", {a: sum(k["answer"] == a for k in key.values()) for a in A.values()}, "clauses each", sum(len(j["clauses"]) for j in jobs.values()) // len(jobs), "questions", len(used))
