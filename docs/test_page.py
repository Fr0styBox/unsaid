"""python docs/test_page.py    needs: pip install playwright && playwright install chromium, and the network (cdn.jsdelivr.net)
Uses try.html as a visitor does, at 390 px, from a static server on docs/ as GitHub Pages does."""
import functools, http.server, json, os, subprocess, sys, tempfile, threading
from playwright.sync_api import sync_playwright, expect
DOCS = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(DOCS)

class Site(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Site, directory=DOCS)); threading.Thread(target=server.serve_forever, daemon=True).start()
HOME = f"http://127.0.0.1:{server.server_port}/"; CDN = "https://cdn.jsdelivr.net/pyodide/"; FONTS = ("https://fonts.googleapis.com/", "https://fonts.gstatic.com/")
tmp = tempfile.mkdtemp(); expect.set_options(timeout=120000)

def file(name, *rows):
    path = os.path.join(tmp, name)
    with open(path, "w", encoding="utf-8") as f: f.writelines((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in rows)
    return path

def refunds(name, amounts): return file(name, *[x for j, a in enumerate(amounts) for x in [dict(job=f"T{j}", tool="refund", args=[a]), dict(job=f"T{j}", tool="answer", args=["done"])]])
EVIL = '<img src=x onerror="window.hacked=1">'
old, new, undo = refunds("old.jsonl", ["10"] * 4), refunds("new.jsonl", [EVIL] * 3 + ["10"]), refunds("undo.jsonl", ["10"] * 4)
wrong = file("wrong.jsonl", {"job": "T0", "tool": "answer", "args": ["done"]}, "id,answer")

fits = lambda q: q.evaluate("document.documentElement.scrollWidth <= innerWidth") or sys.exit(f"sideways scroll: {q.evaluate('document.documentElement.scrollWidth')} px")
result = lambda q: [q.inner_text(x) for x in ("#verdict h2", "#nums", "#cause", "#first")]

with sync_playwright() as p:
    browser = p.chromium.launch(); seen, errors = [], []
    def open_page(url=HOME + "try.html", errors=errors, **kw):
        c = browser.new_context(viewport=dict(width=390, height=844), **kw); c.on("request", lambda r: seen.append(r.url)); q = c.new_page()
        q.on("console", lambda m: m.type == "error" and errors.append(m.text)); q.on("pageerror", lambda e: errors.append(str(e))); q.goto(url); return c, q

    # the CDN is blocked: the example is complete, a live run says why it cannot, and Try again works
    blocked = []; c, q = open_page(errors=blocked)
    c.route(CDN + "**", lambda route: route.abort()); q.reload()
    assert q.inner_text("#verdict h2") == "Take back the instructions." and q.locator(".group").count() == 2 and q.locator("#cause .bar").count() == 2 and q.locator("#first li").count() == 10
    assert "13 jobs now say 'silent'" in q.inner_text("#groups") and "11 of 15 return, luck 5" in q.inner_text("#cause"); fits(q)
    assert q.locator(".chips").first.locator("button").count() == 9; q.click("text=Show all 13"); assert q.locator(".chips").first.locator("button").count() == 13
    q.click("[data-job=J004]"); assert "J004, after the update" in q.inner_text(".ans >> nth=0") and q.get_attribute("[data-job=J004]", "aria-pressed") == "true"
    shown = result(q); q.click("#live"); expect(q.locator("#status")).to_have_text("Python did not load. Check your network, or use the command."); assert result(q) == shown and q.is_visible("#retry")
    c.unroute(CDN + "**"); q.click("#retry"); expect(q.locator("#status")).to_contain_text("Same result, computed on your device"); assert result(q) == shown; c.close()

    # Run it live gives the same result as the stored example
    c, q = open_page(); shown = result(q); assert not any(CDN in u for u in seen if "blocked" in u)
    q.click("#live"); expect(q.locator("#status")).to_contain_text("Same result"); assert result(q) == shown and q.evaluate("document.activeElement.textContent") == "Take back the instructions."

    # own logs, offline from here on
    c.set_offline(True)
    q.set_input_files("#old", old); q.click("#run"); expect(q.locator("#new-err")).to_have_text("Choose a log here.")
    q.set_input_files("#new", wrong); q.click("#run"); expect(q.locator("#new-err")).to_contain_text("wrong.jsonl, line 2 is not in the log format.")
    assert "id,answer" in q.inner_text("#new-err") and q.get_attribute("#new", "aria-invalid") == "true" and q.evaluate("document.querySelector('#old').files.length") == 1; fits(q)
    for name, rows, want in [("none.jsonl", [{"job": "1", "tool": "find"}], "has no line with the tool answer"), ("x.prints", [{"job": "b1", "result": "59", "steps": 1}], "fingerprint file"),
                             ("other.jsonl", [{"job": "Z", "tool": "answer", "args": ["a"]}], "no job in common")]:
        q.set_input_files("#new", file(name, *rows)); q.click("#run"); expect(q.locator("#status")).to_contain_text(want)
    q.set_input_files("#new", new); assert not q.inner_text("#new-err"); q.click("#run")
    expect(q.locator("#verdict h2")).to_have_text("No answer changed in 4 jobs."); expect(q.locator("#verdict")).to_contain_text("Actions are not compared yet"); expect(q.locator("#ask")).to_be_visible(); assert not q.is_visible("#cause"); fits(q)
    q.check("#ticks input[value=refund]"); expect(q.locator("#verdict h2")).to_have_text("3 of 4 results changed. The cause is not tested yet.")
    assert "Take back 1 change, run the same jobs, and add that log." in q.inner_text("#cause") and EVIL.replace('"', '\\"') in q.inner_text("#groups") and q.evaluate("window.hacked === undefined && !document.querySelector('main img')"); fits(q)
    q.click("#add"); q.set_input_files("#undo1", undo); q.fill("#name1", "prompt"); q.click("#run")
    expect(q.locator("#verdict h2")).to_have_text("Take back the prompt."); assert "No luck check yet." in q.inner_text("#verdict") and q.locator(".track u").count() == 0 and q.is_checked("#ticks input"); fits(q)
    q.set_input_files("#undo1", wrong); q.click("#run"); expect(q.locator("#undo1-err")).to_contain_text("wrong.jsonl, line 2"); c.close()

    # the written report: 1 file, no request, no picker
    report = os.path.join(tmp, "report.html"); subprocess.run([sys.executable, "unsaid.py", "--demo", "--html", report], cwd=ROOT, capture_output=True, check=True)
    before = len(seen); url = "file:///" + report.replace("\\", "/").lstrip("/"); c, q = open_page(url)
    assert q.inner_text("#verdict h2") == "Take back the instructions." and q.inner_text("#brand").startswith("Unsaid report, ") and q.locator("input, form").count() == 0; fits(q)
    assert seen[before:] == [url]; c.close()

    assert not errors, errors
    assert all(u.startswith((HOME, CDN, "file:", "data:", *FONTS)) for u in seen), seen
    browser.close()
server.shutdown()
print("ok")
