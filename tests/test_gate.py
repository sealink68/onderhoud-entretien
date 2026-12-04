"""Access-code gate. The plain code is not in this file: tests only reject WO-TEST and accept a stored hash.
Run against python3 -m http.server 8817 --bind 127.0.0.1."""
import os, sys
from playwright.sync_api import sync_playwright
U = "http://127.0.0.1:8817/index.html"
HASH = "c501cc5bc08c04549037c86cfb1a344305446ff5e5fcd1801f8ae7d14b216b59"
ok = True
def chk(c, m):
  global ok; print(("PASS " if c else "FAIL ") + m); ok &= bool(c)

def hidden(pg, sel):
  return pg.evaluate("s=>{var e=document.querySelector(s);return !e||e.hidden||getComputedStyle(e).display==='none'}", sel)

with sync_playwright() as p:
  br = p.chromium.launch()
  c = br.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
  pg = c.new_page(); pg.goto(U); pg.wait_for_selector("#gateopen")
  chk(pg.inner_text("#gateopen") == "Openen" and pg.inner_text("#gatet") == "Toegangscode", "NL gate before the app")
  logo = pg.locator("header .brand img.bf").bounding_box() or pg.locator("header .brand img.bm").bounding_box()
  chk(logo and logo["x"] < 40 and logo["y"] < 80, "dormakaba logo top-left")
  chk(hidden(pg, "#card") and hidden(pg, "#help") and hidden(pg, "#lock"), "main UI hidden until unlocked")
  pg.fill("#gatein", "  WO-TEST  "); pg.click("#gateopen"); pg.wait_for_selector("#gateerr .err")
  chk("Verkeerde code" in pg.inner_text("#gateerr") and pg.evaluate("localStorage.getItem('dk.gate.unlocked')") is None, "wrong code stays locked and stores nothing")
  pg.fill("#gatein", HASH); pg.click("#gateopen"); pg.wait_for_timeout(50)
  chk(pg.evaluate("localStorage.getItem('dk.gate.unlocked')") is None and hidden(pg, "#card"), "the hash itself is not the code")
  pg.click("#seg button[data-l=fr]")
  chk(pg.inner_text("#gateopen") == "Ouvrir" and pg.inner_text("#gatet") == "Code d’accès" and "Code incorrect" in pg.inner_text("#gateerr"), "FR follows the language switch")
  c.close()

  c = br.new_context(viewport={"width": 390, "height": 844}, service_workers="block")
  pg = c.new_page(); pg.goto(U); pg.wait_for_function("window.OE")
  pg.evaluate("""h=>{localStorage.setItem('dk.gate.unlocked','nope');
    localStorage.setItem('oe_state_v1', JSON.stringify({lang:'nl',tech:{first:'Ann',last:'Test'},screen:'wo',wo:'WO-TEST0001',dossier:'IP-TEST'}));
    localStorage.setItem('oe_outbox_v1', JSON.stringify([{wo:'WO-TEST0001'}]))}""", HASH)
  pg.reload(); pg.wait_for_selector("#gateopen")
  chk(hidden(pg, "#card"), "a different stored value does not unlock")
  pg.evaluate("h=>localStorage.setItem('dk.gate.unlocked', h)", HASH)
  pg.reload(); pg.wait_for_selector("#lock")
  chk(pg.locator("#gate").get_attribute("hidden") is not None and pg.locator("#card").is_visible(), "stored hash skips the gate")
  chk(pg.get_attribute("#lock", "title") == "Vergrendelen" and pg.inner_text("#lock") == "🔒", "lock button tooltip")
  pg.click("#seg button[data-l=fr]"); chk(pg.get_attribute("#lock", "title") == "Verrouiller", "lock tooltip follows FR")
  pg.click("#lock"); pg.wait_for_selector("#gateopen")
  state = pg.evaluate("JSON.parse(localStorage.getItem('oe_state_v1'))")
  chk(pg.evaluate("localStorage.getItem('dk.gate.unlocked')") is None and hidden(pg, "#card"), "lock clears only the gate key")
  chk(state["wo"] == "WO-TEST0001" and state["dossier"] == "IP-TEST" and state["tech"]["first"] == "Ann", "lock keeps the saved draft")
  chk(pg.evaluate("JSON.parse(localStorage.getItem('oe_outbox_v1'))[0].wo") == "WO-TEST0001", "lock keeps the outbox")
  c.close()

  # Offline: the cached shell still shows the gate.
  c = br.new_context(viewport={"width": 390, "height": 844})
  pg = c.new_page(); pg.goto(U)
  pg.wait_for_function("navigator.serviceWorker.controller", timeout=15000)
  pg.wait_for_selector("#gateopen")
  c.set_offline(True)
  pg.reload(wait_until="domcontentloaded")
  pg.wait_for_selector("#gateopen", timeout=10000)
  chk(pg.inner_text("#gateopen") == "Openen" and hidden(pg, "#card"), "gate still shows offline")
  c.close()
  br.close()

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cfg = open(os.path.join(root, "js", "config.js"), encoding="utf-8").read()
app = open(os.path.join(root, "js", "app.js"), encoding="utf-8").read()
chk('accessHash: "%s"' % HASH in cfg and "dk-apps-gate:" in app and "dk.gate.unlocked" in app, "hash lives in config, code does not")
chk(HASH not in app, "app.js compares the hash, it does not embed it")
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
