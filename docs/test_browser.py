"""python docs/test_browser.py    needs: pip install playwright && playwright install chromium, and the network (cdn.jsdelivr.net)
Runs try-engine.js in real Chromium, from a static server on docs/ as GitHub Pages does."""
import functools, http.server, json, os, subprocess, sys, threading, time
from playwright.sync_api import sync_playwright
DOCS = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(DOCS)
PAGE = b"""<!doctype html><meta charset=utf-8><button>Try the demo</button><script type=module>
import * as unsaid from './try-engine.js';
const file = async n => (await fetch('example/' + n)).text();
window.unsaid = unsaid; window.steps = [];
document.querySelector('button').onclick = async () => {
  await unsaid.start(s => steps.push(s));
  const [old, new_, s, i, again, key] = await Promise.all(['old.jsonl','new.jsonl','undo_search.jsonl','undo_instructions.jsonl','again.jsonl','key.json'].map(file));
  window.demo = await unsaid.check({old, new: new_, undo: [{name: 'search', text: s}, {name: 'instructions', text: i}], again: [again], key});
};
window.loaded = true;
</script>"""

class Site(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path != "/test.html": return super().do_GET()
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.send_header("Content-Length", str(len(PAGE))); self.end_headers(); self.wfile.write(PAGE)

server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Site, directory=DOCS)); threading.Thread(target=server.serve_forever, daemon=True).start()
HOME = f"http://127.0.0.1:{server.server_port}/"; CDN = "https://cdn.jsdelivr.net/pyodide/"
cli = subprocess.run([sys.executable, "unsaid.py", "--demo"], cwd=ROOT, capture_output=True, text=True, check=True).stdout

def click(page):
    page.goto(HOME + "test.html"); page.wait_for_function("window.loaded")
    t = time.time(); page.click("button"); page.wait_for_function("window.demo", timeout=120000); return time.time() - t

def error(page, call, arg):
    return page.evaluate(f"a => unsaid.{call}(a).then(() => 'no error', e => e.message)", arg)

with sync_playwright() as p:
    browser = p.chromium.launch(); context = browser.new_context(); seen, done = [], []
    context.on("request", lambda r: seen.append((r.method, r.url))); context.on("requestfinished", lambda r: done.append(r))
    page = context.new_page(); cold = click(page)
    size = {r.url: r.sizes()["responseBodySize"] for r in done}
    demo = page.evaluate("demo")
    assert demo["text"] == cli[cli.index("60 jobs."):], demo["text"]
    assert (demo["luck"], [u["came_back"] for u in demo["undo"]], demo["guilty"], demo["changed"], demo["wrong"]) == (5, [6, 11], "instructions", 15, [14, 24])
    assert len(demo["answers"]) == 15 and len(demo["risk"]) == 60 and demo["groups"][0]["now"] == "say 'silent'"
    assert page.evaluate("steps") == ["Loading Python", "Loading Unsaid", "Ready"]
    t = time.time(); page.evaluate("window.demo = null"); page.click("button"); page.wait_for_function("window.demo"); again = time.time() - t

    log = open(os.path.join(DOCS, "example", "old.jsonl"), encoding="utf-8").read()
    got = page.evaluate("s => unsaid.tools(s)", log); assert got["jobs"] == 60 and "find" in got["tools"] and "answer" not in got["tools"], got
    ok = '{"job": "1", "tool": "answer", "args": ["yes"]}'
    for text, want in [(ok + "\nid,answer\n1,yes", "(line 2)"), ('[{"job": "1"}]', "(line 1)"), ("", 'no line with tool "answer"')]:
        for message in error(page, "tools", text), error(page, "check", {"old": ok, "new": text}): assert want in message and "log" in message, message
    assert "not a text file" in page.evaluate("unsaid.tools(new File([new Uint8Array([137, 80, 255, 0])], 'a.png')).catch(e => e.message)")
    assert "answer key" in error(page, "check", {"old": ok, "new": ok, "key": '{"x": 1}'}) and "not correct JSON" in error(page, "check", {"old": ok, "new": ok, "key": "{"})
    assert "no job in common" in error(page, "check", {"old": ok, "new": ok.replace('"1"', '"2"')})

    def refunds(amounts): return "\n".join(json.dumps(x) for j, a in enumerate(amounts) for x in [dict(job=f"T{j}", tool="refund", args={"amount": a}), dict(job=f"T{j}", tool="answer", args=["done"])])
    pair = {"old": refunds([10] * 4), "new": refunds([999999] * 3 + [10])}
    assert page.evaluate("a => unsaid.check(a)", pair)["changed"] == 0
    r = page.evaluate("a => unsaid.check(a)", {**pair, "actions": ["refund"], "undo": [{"name": "prompt", "text": pair["old"]}]})
    assert (r["changed"], r["guilty"], r["groups"][0]["now"]) == (3, "prompt", "give the same answer, but refund with other values") and "999999" in r["answers"]["T0"]["new"]["actions"][0], r
    assert page.evaluate("a => unsaid.check(a)", pair)["changed"] == 0   # actions do not stay for the next call

    # 20 MB, 2 Files: the page keeps ticking
    big = page.evaluate("""async () => {
      const log = v => { const a = []; for (let j = 0; j < 8000; j++) { for (let k = 0; k < 8; k++) a.push(JSON.stringify({job: 'B' + j, tool: 'find', args: ['x'], out: 'y'.repeat(300)}));
        a.push(JSON.stringify({job: 'B' + j, tool: 'answer', args: [j % 7 ? 'yes' : v]})); } return new File([a.join('\\n')], v + '.jsonl'); };
      const old = log('yes'), new_ = log('no'); let last = performance.now(), gap = 0;
      const tick = setInterval(() => { const n = performance.now(); gap = Math.max(gap, n - last); last = n; }, 20);
      const t = performance.now(); const r = await unsaid.check({old, new: new_}); clearInterval(tick);
      return {mb: old.size / 1e6, seconds: (performance.now() - t) / 1000, gap, changed: r.changed}; }""")
    assert big["mb"] > 20 and big["changed"] == 1143 and big["gap"] < 500, big

    urls = sorted({u for _, u in seen})
    assert all(u.startswith((HOME, CDN)) for u in urls) and all(m == "GET" for m, _ in seen), seen
    assert any(u.endswith("pyodide.asm.wasm") for u in urls) and not any(w in u for u in urls for w in ("numpy", "scikit", ".whl")), urls
    assert not page.evaluate("localStorage.length + sessionStorage.length + document.cookie.length")
    warm = click(context.new_page())

    # the CDN is down: a clear error, and a retry works
    other = browser.new_context(); other.route(CDN + "**", lambda route: route.abort()); q = other.new_page(); q.goto(HOME + "test.html"); q.wait_for_function("window.loaded")
    assert "Cannot load Python" in error(q, "start", None)
    other.unroute(CDN + "**"); assert error(q, "start", None) == "no error"
    browser.close()
server.shutdown()
print("requests:", *[f"{u.replace(HOME, 'own:/')}  {size.get(u, 0) / 1e6:.3f} MB" for u in urls], sep="\n  ")
print(f"MB transferred for the first result: {sum(size.values()) / 1e6:.2f}")
print(f"click to first result: cold {cold:.1f} s, warm (new tab, browser cache) {warm:.1f} s, already loaded {again:.2f} s")
print(f"20 MB logs x 2: {big['seconds']:.1f} s, longest page stall {big['gap']:.0f} ms")
print("ok")
