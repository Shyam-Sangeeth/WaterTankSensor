// Language switch. The page is written in English; ml.json holds the Malayalam, keyed by the English it replaces
// (an element's inner HTML, a loose piece of text, or an attribute), so text with no translation yet stays English.
(() => {
  const BLOCK = "h1,h2,h3,h4,p,li,td,th,figcaption,caption,dt,dd,summary,button,label,[data-u]";
  const CTRL = "input,select,textarea,canvas,svg,img,video,iframe";
  const SKIP = "script,style,noscript,code,kbd,pre,[translate=no]";
  const ATTRS = ["title", "aria-label", "alt", "placeholder"];
  const norm = (s) => s.replace(/\s+/g, " ").trim();
  // words worth translating: letters left once code, file names and the like are set aside
  const wordy = (el) => {
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    for (let n; (n = w.nextNode());) if (!n.parentElement.closest(SKIP) && /[A-Za-z]{2}/.test(n.nodeValue)) return true;
    return false;
  };
  function collect() {
    const units = [], leaves = new Set();
    for (const t of document.querySelectorAll("svg text"))
      if (!t.closest(SKIP) && !t.parentElement.closest("text") && wordy(t)) units.push({ kind: "html", node: t, key: norm(t.innerHTML) });
    for (const el of document.querySelectorAll(BLOCK)) {
      if (el.closest("svg") || el.closest(SKIP) || el.querySelector(BLOCK) || el.querySelector(CTRL)) continue;
      leaves.add(el);
      if (wordy(el)) units.push({ kind: "html", node: el, key: norm(el.innerHTML) });
    }
    const inLeaf = (el) => { for (let e = el; e; e = e.parentElement) if (leaves.has(e)) return true; return false; };
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n; (n = w.nextNode());) {
      const p = n.parentElement;
      if (!p || p.closest("svg") || p.closest(SKIP) || inLeaf(p) || !/[A-Za-z]{2}/.test(n.nodeValue)) continue;
      // a caption like "<b>Cup</b>, with the sensor in place" is one sentence: take its whole box, not the pieces
      let c = p;
      while (c && c !== document.body && getComputedStyle(c).display === "inline") c = c.parentElement;
      if (c && c !== document.body && !c.querySelector(BLOCK) && !c.querySelector(CTRL)) {
        leaves.add(c); units.push({ kind: "html", node: c, key: norm(c.innerHTML) }); continue;
      }
      units.push({ kind: "text", node: n, key: norm(n.nodeValue) });
    }
    for (const el of document.querySelectorAll("[title],[aria-label],[alt],[placeholder]")) {
      if (el.closest(SKIP)) continue;
      for (const a of ATTRS) if (el.hasAttribute(a) && /[A-Za-z]{2}/.test(el.getAttribute(a))) units.push({ kind: "attr", node: el, attr: a, key: norm(el.getAttribute(a)) });
    }
    units.push({ kind: "title", key: norm(document.title) });
    return units;
  }
  let units = null, dict = null, lang = "en";
  const L = (s) => (lang === "ml" && dict && dict[s]) || s;   // for text the page's scripts write
  async function setLang(next) {
    if (next === "ml" && !dict) {
      try { const r = await fetch("ml.json"); if (!r.ok) throw new Error("HTTP " + r.status); dict = await r.json(); }
      catch (e) { console.warn("Malayalam text couldn't load:", e); return; }
    }
    if (!units) units = collect().map((u) => ({ ...u,
      en: u.kind === "html" ? u.node.innerHTML : u.kind === "text" ? u.node.nodeValue : u.kind === "attr" ? u.node.getAttribute(u.attr) : document.title }));
    lang = next;
    for (const u of units) {
      const ml = next === "ml" ? dict[u.key] : null;
      const v = ml == null ? u.en : u.kind === "text" ? u.en.match(/^\s*/)[0] + ml + u.en.match(/\s*$/)[0] : ml;
      if (u.kind === "html") { if (u.node.innerHTML !== v) u.node.innerHTML = v; }
      else if (u.kind === "text") u.node.nodeValue = v;
      else if (u.kind === "attr") u.node.setAttribute(u.attr, v);
      else document.title = v;
    }
    document.documentElement.lang = next;
    for (const b of document.querySelectorAll(".lang button")) b.setAttribute("aria-pressed", String(b.dataset.lang === next));
    try { localStorage.setItem("tank-lang", next); } catch {}
    document.dispatchEvent(new CustomEvent("tank-lang", { detail: next }));
  }
  window.tankLang = { L, setLang, collect };
  document.addEventListener("click", (e) => { const b = e.target.closest(".lang button"); if (b) setLang(b.dataset.lang); });
  let start = new URLSearchParams(location.search).get("lang");
  if (!start) try { start = localStorage.getItem("tank-lang"); } catch {}
  if (start === "ml") document.addEventListener("DOMContentLoaded", () => setLang("ml"));
})();

// the Copy buttons on the code blocks
document.addEventListener("click", async (e) => {
  const b = e.target.closest(".copy"); if (!b) return;
  const L = window.tankLang.L, code = b.nextElementSibling;
  try { await navigator.clipboard.writeText(code.textContent); b.textContent = L("Copied"); }
  catch { getSelection().selectAllChildren(code); b.textContent = L("Selected: press Ctrl+C"); }
  setTimeout(() => { b.textContent = L("Copy"); }, 2000);
});
