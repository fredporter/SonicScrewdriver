// Live-DOM reading mode: stylesheet over the real page, so links,
// buttons and forms keep working. Extracted reader is one click away.
(function () {
  if (window.__cmmintReader) return;
  window.__cmmintReader = true;
  const u = new URL(location.href);
  const exempt = u.protocol === "file:" || (u.port === "5175" && ["127.0.0.1", "localhost"].includes(u.hostname)) ||
                 (u.hostname.endsWith(".ts.net") && u.port === "8443");
  // One window: Inspect slides the plain page in from the right.
  const panel = document.createElement("div");
  panel.id = "cmmint-panel";
  panel.innerHTML = '<div id="cmmint-panel-head"><span>Inspect — browser</span>' +
    '<span id="cmmint-panel-url"></span><button data-p="reload" title="Reload">↻</button>' +
    '<button data-p="close" title="Close panel (Esc)">✕</button></div>' +
    '<iframe id="cmmint-panel-frame" allow="clipboard-read; clipboard-write"></iframe>';
  document.documentElement.appendChild(panel);
  const frame = panel.querySelector("iframe");
  function openPanel(url) {
    frame.src = url;
    panel.querySelector("#cmmint-panel-url").textContent = url;
    requestAnimationFrame(() => panel.classList.add("open"));
  }
  function closePanel() {
    panel.classList.remove("open");
    setTimeout(() => { frame.src = "about:blank"; }, 320);
  }
  panel.addEventListener("click", (e) => {
    if (e.target.dataset.p === "close") closePanel();
    if (e.target.dataset.p === "reload") frame.src = frame.src;
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && panel.classList.contains("open")) closePanel();
  });
  window.addEventListener("message", (e) => {
    if (e.data && e.data.cmmint === "open-plain") openPanel(e.data.url);
    if (e.data && e.data.cmmint === "close-plain") closePanel();
  });
  if (exempt) return; // MarkSmith is already the app UI
  const offKey = "cmmint-reading-off";
  let extracted = false;
  const bar = document.createElement("div");
  bar.id = "cmmint-bar";
  bar.innerHTML =
    '<button data-a="back" title="Back">←</button>' +
    '<button data-a="fwd" title="Forward">→</button>' +
    '<span id="cmmint-url"></span>' +
    '<button data-a="extract">Extract</button>' +
    '<button data-a="toggle">Original</button>' +
    '<button data-a="plain">Inspect</button>' +
    '<button data-a="theme" title="Light/dark">◐</button>';
  document.documentElement.appendChild(bar);
  bar.querySelector("#cmmint-url").textContent = location.href;
  // Link destination on hover, Monaco (Fred 2026-12-29).
  const dest = document.createElement("div");
  dest.id = "cmmint-dest";
  document.documentElement.appendChild(dest);
  document.addEventListener("mouseover", (e) => {
    const a = e.target.closest && e.target.closest("a[href]");
    if (a) { dest.textContent = a.href; dest.style.display = "block"; }
    else dest.style.display = "none";
  }, true);
  document.addEventListener("mouseout", (e) => {
    if (e.target.closest && e.target.closest("a[href]")) dest.style.display = "none";
  }, true);
  // Light/dark like the published pages: system pref until pinned.
  const themeKey = "cmmint-theme";
  function applyTheme() {
    const t = localStorage.getItem(themeKey);
    if (t === "dark" || t === "light") document.documentElement.dataset.cmmintTheme = t;
    else delete document.documentElement.dataset.cmmintTheme;
  }
  applyTheme();
  function apply() {
    const off = localStorage.getItem(offKey) === "1";
    document.documentElement.classList.toggle("cmmint-reading", !off && !extracted);
    bar.querySelector('[data-a="toggle"]').textContent = off ? "Reading" : "Original";
  }
  function extract() {
    const src = document.querySelector("article, main, [role=main]") || document.body;
    const clone = src.cloneNode(true);
    clone.querySelectorAll("script,style,nav,aside,iframe,form,button").forEach(n => n.remove());
    const wrap = document.createElement("div");
    wrap.id = "cmmint-extract";
    const h = document.createElement("h1");
    h.textContent = document.title;
    wrap.append(h, clone);
    document.body.replaceChildren(wrap);
    extracted = true;
    document.documentElement.classList.add("cmmint-extracted");
    bar.querySelector('[data-a="extract"]').textContent = "Live page";
  }
  bar.addEventListener("click", (e) => {
    const a = e.target.dataset && e.target.dataset.a;
    if (a === "back") history.back();
    if (a === "fwd") history.forward();
    if (a === "plain") openPanel(location.href);
    if (a === "theme") {
      const dark = document.documentElement.dataset.cmmintTheme === "dark" ||
        (!document.documentElement.dataset.cmmintTheme &&
         matchMedia("(prefers-color-scheme: dark)").matches);
      localStorage.setItem(themeKey, dark ? "light" : "dark");
      applyTheme();
    }
    if (a === "toggle") {
      if (extracted) { location.reload(); return; }
      localStorage.setItem(offKey, localStorage.getItem(offKey) === "1" ? "0" : "1");
      apply();
    }
    if (a === "extract") {
      if (extracted) { location.reload(); return; }
      extract(); apply();
    }
  });
  apply();
})();
