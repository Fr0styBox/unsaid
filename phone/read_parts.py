"""A pretrained small model reads full traces, no tuning. New head input: 5 vectors for each trace (all, agent, calls, results, end), and the speed.
usage: python read_traces.py text2.pkl.gz OUT.npz [limit]"""
import gzip, pickle, sys, time, json, numpy as np, torch
from transformers import AutoModel, AutoTokenizer
torch.cuda.set_per_process_memory_fraction(.75); M = "Alibaba-NLP/gte-modernbert-base"
tok = AutoTokenizer.from_pretrained(M); net = AutoModel.from_pretrained(M, dtype=torch.bfloat16, attn_implementation="sdpa").cuda().eval()
T = pickle.load(gzip.open(sys.argv[1])); T = T[:int(sys.argv[3])] if len(sys.argv) > 3 else T
X, P = [], []   # tokens and the part of the trace that each token belongs to
for _, _, t in T:
    a, b = [tok.cls_token_id], [0]
    for w, x in t:
        k = tok(f"{w}: {x}\n", add_special_tokens=False)["input_ids"]; a += k; b += [2 if "CALLS" in w else 1 if w == "AGENT" else 3 if w in ("RESULT", "ERROR") else 4] * len(k)
    X.append(a[:8192]); P.append(b[:8192])
n = np.array([len(x) for x in X]); print(len(X), "traces", n.sum(), "tokens, cut:", int((n >= 8192).sum()), flush=True)
o = np.argsort(n); V = np.zeros((len(X), 5, net.config.hidden_size), np.float32); t0 = time.time(); i = done = 0
with torch.no_grad():
    while i < len(o):
        k = max(1, min(32, int(12000 // n[o[min(i + 31, len(o) - 1)]]))); j = o[i:i + k]; m = max(n[j]); ids = torch.full((len(j), m), tok.pad_token_id); att = torch.zeros((len(j), m), dtype=torch.long); prt = torch.full((len(j), m), -1)
        for r, q in enumerate(j): ids[r, :n[q]] = torch.tensor(X[q]); att[r, :n[q]] = 1; prt[r, :n[q]] = torch.tensor(P[q])
        h = net(input_ids=ids.cuda(), attention_mask=att.cuda()).last_hidden_state.float(); a = att.cuda(); g = prt.cuda(); pos = torch.arange(m).cuda()[None]; end = a * (pos >= (a.sum(1, keepdim=True) - 256))
        W = torch.stack([a, g == 1, g == 2, g == 3, end], 1).float(); V[j] = torch.nn.functional.normalize(torch.bmm(W, h) / W.sum(2, keepdim=True).clamp(min=1), dim=2).cpu().numpy(); i += k; done += n[j].sum()
        if (i // 500) != ((i - k) // 500): print(i, f"{time.time() - t0:.0f} s, {done / (time.time() - t0):.0f} tokens a second", flush=True)
s = time.time() - t0; info = dict(model=M, parameters=sum(p.numel() for p in net.parameters()), traces=len(X), tokens=int(n.sum()), seconds=round(s, 1), traces_per_second=round(len(X) / s, 2), gpu_gb=round(torch.cuda.max_memory_allocated() / 1e9, 2), gpu=torch.cuda.get_device_name())
np.savez_compressed(sys.argv[2], V=V.astype(np.float16), info=json.dumps(info)); print(json.dumps(info), "DONE", flush=True)
