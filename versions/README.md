# Compare versions without an answer key

Needs numpy. For AppWorld also `cryptography` and `appworld`.

```bash
# phone support: first build the runs, see ../phone/README.md
python versions.py phone ../phone/data/runs2.pkl

# AppWorld: 27 agents on 585 jobs (550 MB, Git LFS)
git clone https://github.com/StonyBrookNLP/appworld-leaderboard
python read_appworld.py runs appworld-leaderboard runs.pkl.gz
python read_appworld.py setup PATH/TO/appworld-data-0.2.0.bundle setup.pkl
python versions.py appworld runs.pkl.gz setup.pkl
```

`versions.py` prints 3 answers: which of 2 versions is better, which runs QA can skip, and how much history it needs. Pass or fail is used only for the score. Results: [E16](../phone/results/E16.md).

`read_appworld.py` writes fingerprints of the changes, not the texts. Do not publish its output: it comes from the protected part of AppWorld.
