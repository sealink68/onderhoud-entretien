"""TechTip ?setup= payload: language default, name prefill only when empty, Wissen, no report leak.
Run against python3 -m http.server 8817. Test names only (Jan Peeters). No live backend."""
import base64, json, os, sys
from playwright.sync_api import sync_playwright
U = "http://127.0.0.1:8817/index.html"
ok = True
def chk(c, m):
  global ok; print(("PASS " if c else "FAIL ") + m); ok &= bool(c)

def b64url(obj):
  raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
  return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

SETUP = {"v": 1, "lang": "fr", "name": "Jan Peeters", "email": "jan.peeters@dormakaba.com", "techType": "ESA", "pc": "BEL-LT-TEST", "winUser": "test"}

def unlock(c):
  c.add_init_script("localStorage.setItem('dk.gate.unlocked','c501cc5bc08c04549037c86cfb1a344305446ff5e5fcd1801f8ae7d14b216b59')")
  return c

with sync_playwright() as p:
  br = p.chromium.launch()
  # without setup: language screen, no tech card
  c = unlock(br.new_context(viewport={"width": 390, "height": 844}, service_workers="block"))
  pg = c.new_page(); pg.goto(U); pg.wait_for_function("window.OE && window.TechSetup")
  chk(pg.evaluate("OE.S.lang") is None and pg.locator("#fn").count() == 0 and pg.locator("#techsetup").count() == 0, "no setup: language screen, no Tech-gegevens")
  c.close()

  # valid setup
  c = unlock(br.new_context(viewport={"width": 390, "height": 844}, service_workers="block"))
  pg = c.new_page()
  pg.goto(U + "?setup=" + b64url(SETUP)); pg.wait_for_function("window.OE && window.TechSetup")
  pg.wait_for_selector("#fn")
  chk("setup=" not in pg.url, "setup query removed from the address bar")
  stored = pg.evaluate("JSON.parse(localStorage.getItem('sealink68.techSetup'))")
  chk(stored["v"] == 1 and stored["name"] == "Jan Peeters" and stored["email"] == "jan.peeters@dormakaba.com" and stored.get("updated"), "stored in sealink68.techSetup")
  chk(pg.evaluate("OE.S.lang") == "fr" and pg.evaluate("OE.S.tech.first") == "" and pg.evaluate("OE.S.tech.last") == "", "lang defaulted, name not saved into the report yet")
  chk(pg.input_value("#fn") == "Jan" and pg.input_value("#lnm") == "Peeters", "empty name fields prefilled, still editable")
  chk("jan.peeters" in pg.inner_text("#techsetup") and pg.inner_text("#tsclear") == "Effacer", "read-only Tech-gegevens in settings")
  pg.fill("#fn", "Jean"); chk(pg.input_value("#fn") == "Jean", "prefilled name stays editable")
  pg.click("#tsclear"); pg.wait_for_timeout(100)
  chk(pg.evaluate("localStorage.getItem('sealink68.techSetup')") is None and pg.locator("#techsetup").count() == 0, "Wissen clears only the setup")
  chk(pg.evaluate("OE.S.tech.first") == "", "Wissen does not invent a technician on the report")
  c.close()

  # existing name is not overwritten
  c = unlock(br.new_context(viewport={"width": 390, "height": 844}, service_workers="block"))
  pg = c.new_page()
  pg.goto(U); pg.wait_for_function("window.OE")
  pg.evaluate("""()=>{localStorage.setItem('oe_state_v1', JSON.stringify({lang:'nl', tech:{first:'Ann', last:'Peeters'}, screen:'tech'}))}""")
  pg.goto(U + "?setup=" + b64url(SETUP)); pg.wait_for_selector("#fn")
  chk(pg.input_value("#fn") == "Ann" and pg.input_value("#lnm") == "Peeters" and pg.evaluate("OE.S.lang") == "nl", "existing name and language stay")
  pg.click("#go"); pg.wait_for_selector("#m1")
  d = pg.evaluate("OE.draftDossier()")
  chk(d["tech"]["first"] == "Ann" and "email" not in json.dumps(d) and "BEL-LT-TEST" not in json.dumps(d), "report dossier has no setup email or PC")
  c.close()

  # invalid payload ignored
  c = unlock(br.new_context(viewport={"width": 390, "height": 844}, service_workers="block"))
  pg = c.new_page(); pg.goto(U + "?setup=$$$"); pg.wait_for_function("window.OE")
  chk(pg.evaluate("TechSetup.read()") is None and pg.evaluate("OE.S.lang") is None, "invalid setup ignored")
  c.close()
  br.close()

# file copied unchanged
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(root, "js", "techsetup.js"), encoding="utf-8").read()
chk("sealink68.techSetup" in src and "Copy this file unchanged" in src and "fetch(" not in src, "techsetup.js is the dependency-free shared file")
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
