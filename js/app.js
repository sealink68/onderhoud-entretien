/* app.js – bootstrap: load state, wire header, render. */
"use strict";
(function (OE) {
  OE.S = OE.loadState();
  OE.GATE_KEY = "dk.gate.unlocked";
  OE.mem.gateBad = false;
  OE.gateOn = function () {
    try { return localStorage.getItem(OE.GATE_KEY) === OE.CFG.accessHash; }
    catch (e) { return false; }
  };
  function gateHex(buf) {
    var b = new Uint8Array(buf), s = "", i;
    for (i = 0; i < b.length; i++) s += (b[i] < 16 ? "0" : "") + b[i].toString(16);
    return s;
  }
  /* Hash is SHA-256("dk-apps-gate:" + trimmed input). Only the hash is stored. */
  OE.gateHash = function (input) {
    var raw = "dk-apps-gate:" + String(input == null ? "" : input).trim();
    if (!window.crypto || !crypto.subtle || !window.TextEncoder) return Promise.resolve("");
    return crypto.subtle.digest("SHA-256", new TextEncoder().encode(raw)).then(gateHex);
  };
  OE.showGate = function () {
    var x = OE.t(), g = OE.$("gate");
    document.body.classList.add("locked");
    if (g) g.hidden = false;
    if (OE.$("lock")) OE.$("lock").hidden = true;
    if (OE.$("gatet")) OE.$("gatet").textContent = x.gateTitle;
    if (OE.$("gatep")) OE.$("gatep").textContent = x.gateText;
    if (OE.$("gateopen")) OE.$("gateopen").textContent = x.gateOpen;
    if (OE.$("gatein")) { OE.$("gatein").placeholder = x.gatePh; OE.$("gatein").setAttribute("aria-label", x.gateTitle); }
    if (OE.$("seg")) OE.$("seg").style.visibility = "visible";
    var err = OE.$("gateerr");
    if (err) err.innerHTML = OE.mem.gateBad ? '<div class="err">⚠️ ' + OE.esc(x.gateWrong) + "</div>" : "";
    if (OE.fitBrand) OE.fitBrand();
  };
  OE.lockGate = function () {
    try { localStorage.removeItem(OE.GATE_KEY); } catch (e) {}
    OE.mem.gateBad = false;
    var inp = OE.$("gatein"); if (inp) inp.value = "";
    var m = OE.$("modal"); if (m) { m.hidden = true; m.dataset.help = ""; }
    OE.render(1);
  };
  // TechTip setup: language only if the user has not chosen one. Name is prefilled in the form, not saved yet.
  (function () {
    var ts = window.TechSetup && TechSetup.read && TechSetup.read();
    if (!ts) return;
    if (!OE.S.lang && (ts.lang === "nl" || ts.lang === "fr")) {
      OE.S.lang = ts.lang;
      if (OE.S.screen === "lang" && !(OE.S.tech.first && OE.S.tech.last)) OE.S.screen = "tech";
      OE.save();
    }
  })();
  [].forEach.call(document.querySelectorAll("#seg button"), function (b) {
    b.onclick = function () {
      if (OE.mem && OE.mem.ocr === "busy") return;
      OE.S.lang = b.dataset.l; OE.save(); OE.render(1);
    };
  });
  OE.$("tipx").onclick = function () { OE.ls("oe_tip_hide", String(Date.now() + 7 * 864e5)); OE.$("tip").hidden = true; };
  OE.$("help").onclick = OE.showHelp;
  var gateForm = OE.$("gateform");
  if (gateForm) gateForm.onsubmit = function (e) {
    e.preventDefault();
    var inp = OE.$("gatein");
    OE.gateHash(inp ? inp.value : "").then(function (h) {
      if (h && h === OE.CFG.accessHash) {
        try { localStorage.setItem(OE.GATE_KEY, h); } catch (err) {}
        OE.mem.gateBad = false;
        if (inp) inp.value = "";
        OE.render(1);
      } else {
        OE.mem.gateBad = true;
        OE.showGate();
      }
    });
  };
  if (OE.$("lock")) OE.$("lock").onclick = OE.lockGate;
  window.addEventListener("resize", OE.fitAll);
  // Outbox: re-render the screens that show its state when it changes; retry pending uploads on start.
  OE.onOutboxChange = function () {
    var sc = OE.S.screen, n = OE.outbox.pending(OE.S.wo).length, up = n < (OE.mem.lastPend || 0); OE.mem.lastPend = n;
    if (sc === "sent") OE.render(1);
    // final: reload only when one of this WO's queued doors actually reached the server (not on every failed retry)
    else if (sc === "final" && up && OE.$("modal").hidden && !OE.mem.finalMsg && !(OE.$("snd") && OE.$("snd").disabled && OE.mem.final && OE.mem.final.dossiers && OE.mem.final.dossiers.length)) { OE.mem.final = null; OE.render(1); }
  };
  if (OE.$("ver")) OE.$("ver").textContent = (window.ServiceMax && ServiceMax.version) || "v2026.12.04-1";
  if ("serviceWorker" in navigator) {
    try { sessionStorage.removeItem("oe_reloaded"); } catch (e) {}
    var hadCtrl = !!navigator.serviceWorker.controller;
    navigator.serviceWorker.addEventListener("controllerchange", function () {
      if (!hadCtrl) { hadCtrl = true; return; }
      try { if (sessionStorage.getItem("oe_reloaded") === "1") return; sessionStorage.setItem("oe_reloaded", "1"); } catch (e) {}
      location.reload();
    });
    navigator.serviceWorker.register("sw.js?v=2026.12.04-1").catch(function () {});
  }
  OE.render(1);
  OE.outbox.changed(); OE.outbox.flush();
})(window.OE);
