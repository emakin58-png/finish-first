"""Run: python3 test_visions.py (needs playwright and Chrome). Walks a vision from idea to finished."""
import functools, http.server, pathlib, sys, threading
from playwright.sync_api import sync_playwright
class H(http.server.SimpleHTTPRequestHandler):
    log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=pathlib.Path(__file__).parent))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/"
SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    g = b.new_page(viewport={"width": 390, "height": 844})
    errs = []; g.on("pageerror", lambda e: errs.append(str(e)))
    g.route("https://ntfy.sh/**", lambda r: r.fulfill(status=200, body="{}"))
    g.on("dialog", lambda d: d.accept("Shop" if d.type == "prompt" else ""))
    shot = lambda n: SHOTS and g.screenshot(path=f"{SHOTS}/{n}.png", full_page=True)
    tap = lambda t: g.get_by_role("button", name=t).first.click()
    S = lambda e: g.evaluate("S." + e)
    g.goto(URL); topic = S("topic"); g.reload(); assert S("topic") == topic
    shot("home")
    tap("Shape a new vision"); tap("Next"); assert g.locator("#er").inner_text()
    g.get_by_label("Short name").fill("Shop"); g.get_by_label("Your idea").fill("A <b>shop</b> for templates\nmaybe a course"); shot("dump"); tap("Next")
    g.locator("textarea").fill("A template shop"); tap("Next")
    g.reload(); tap("Shop"); assert "Who is it for" in g.locator(".q").inner_text()  # draft survives a reload
    g.locator("textarea").fill("Salon owners"); tap("Next"); g.locator("textarea").fill("Three templates on sale"); tap("Next")
    for i in (1, 2): g.get_by_label(f"Step {i}").fill(f"Step <i>{i}</i>")
    tap("Next"); assert "three" in g.locator("#er").inner_text()
    g.get_by_label("Step 3").fill("Launch"); shot("steps"); tap("Next"); g.locator("textarea").fill("The course"); tap("See my plan")
    shot("plan"); tap("Lock it in"); assert S("active.steps.length") == 3 and S("visions.length") == 0
    assert g.locator(".next b").inner_text() == "Step <i>1</i>"
    png = lambda n, size=900: {"name": n, "mimeType": "image/png", "buffer": b"x" * size}
    f = g.locator("input[type=file]"); done = g.get_by_role("button", name="I'm done")
    f.nth(0).set_input_files(png("a.png", 5)); g.wait_for_selector(".bad")
    f.nth(0).set_input_files(png("a.png")); g.wait_for_function("Object.keys(S.active.files).length==1")
    f.nth(1).set_input_files(png("a.png")); g.wait_for_function("S.active.err&&S.active.err.v1"); shot("active")
    tap("Park a new idea"); g.get_by_label("Short name").fill("Later"); g.get_by_label("Your idea").fill("x"); tap("Save and close")
    g.evaluate("go(S.visions[0].id,6)"); assert g.get_by_role("button", name="Lock it in").count() == 0; shot("parked"); tap("Back to my project")
    tap("Scope change"); g.locator("#r").fill("Need one more step"); g.locator(".ss").last.fill("Extra"); tap("Apply"); assert S("active.steps.length") == 3
    d = S("active.deadline"); g.locator("#nd").fill(g.evaluate("iso(new Date(endOf(S.active.deadline)+5*DAY))")); tap("Apply"); assert S("active.steps.length") == 4 and S("active.deadline") > d
    assert S("active.files.v0.n") == "a.png" and done.is_disabled()
    for i in (1, 2, 3): f.nth(i).set_input_files(png(f"{i}.png")); g.wait_for_function(f"Object.keys(S.active.files).length=={i+1}")
    before = g.evaluate("JSON.stringify(S)")
    g.get_by_text("Abandon project").click(); assert S("active") is None and S("visions.length") == 2  # plan goes back to parked
    g.evaluate("s=>{S=JSON.parse(s);save()}", before); done.click(); assert S("hist[0].status") == "finished"
    # the original brand project flow still works
    g.locator("#n").fill("RiseSeq"); g.get_by_role("button", name="Lock it in").click(); assert g.locator("input[type=file]").count() == 9
    f.nth(0).set_input_files({"name": "l.svg", "mimeType": "image/svg+xml", "buffer": b"<svg>" + b" " * 300}); g.wait_for_function("S.active.files.logo_svg")
    f.nth(1).set_input_files(png("fake.png", 6000)); g.wait_for_function("S.active.err&&S.active.err.logo_png")
    tap("Scope change"); assert g.locator(".sc").count() == 6
    # a project saved by the previous version still opens
    g.evaluate("()=>{delete S.visions;put()}"); g.reload(); assert "RiseSeq" in g.locator("h2").inner_text()
    assert not errs, errs; print("ok")
