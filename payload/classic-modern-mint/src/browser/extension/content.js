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
    '<input id="cmmint-panel-url" type="text" spellcheck="false" ' +
    'aria-label="Inspect URL"><button data-p="reload" title="Reload">↻</button>' +
    '<button data-p="close" title="Close panel (Esc)">✕</button></div>' +
    '<iframe id="cmmint-panel-frame" allow="clipboard-read; clipboard-write"></iframe>';
  document.documentElement.appendChild(panel);
  const frame = panel.querySelector("iframe");
  // Frame-header stripping (rules.json) is OFF by default and only
  // enabled while Inspect is open — never broad/all-subframe always.
  function setFrameStrip(on) {
    try { chrome.runtime.sendMessage({ cmmint: "frame-strip", on }); }
    catch (e) { /* background asleep: Inspect still tries to load */ }
  }
  function safeUrl(raw) {
    // Editable URL bars: bare host -> https, words -> search,
    // only http/https/file/about ever navigate.
    const s = String(raw || "").trim();
    if (!s) return null;
    if (/^(https?|file|about):/i.test(s)) return s;
    if (/^[\w-]+(\.[\w-]+)+([\/?#].*)?$/.test(s) ||
        /^localhost([:\/?#].*)?$/.test(s) ||
        /^\d+\.\d+\.\d+\.\d+([:\/?#].*)?$/.test(s))
      return "https://" + s;
    return "https://duckduckgo.com/?q=" + encodeURIComponent(s);
  }
  function openPanel(url) {
    const target = safeUrl(url);
    if (!target) return;
    setFrameStrip(true);
    frame.src = target;
    panel.querySelector("#cmmint-panel-url").value = target;
    requestAnimationFrame(() => panel.classList.add("open"));
  }
  function closePanel() {
    panel.classList.remove("open");
    setFrameStrip(false);
    setTimeout(() => { frame.src = "about:blank"; }, 320);
  }
  panel.querySelector("#cmmint-panel-url")
    .addEventListener("keydown", (e) => {
      if (e.key === "Enter") openPanel(e.target.value);
      if (e.key === "Escape") closePanel();
      e.stopPropagation();
    });
  panel.addEventListener("click", (e) => {
    if (e.target.dataset.p === "close") closePanel();
    if (e.target.dataset.p === "reload") frame.src = frame.src;
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && panel.classList.contains("open")) closePanel();
  });
  window.addEventListener("message", (e) => {
    // Origin check: only this window, same origin (the router posts
    // with targetOrigin = location.origin via DevTools evaluate).
    // Cross-origin frames/pages cannot drive Inspect.
    if (e.source !== window || e.origin !== location.origin) return;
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
    '<input id="cmmint-url" type="text" spellcheck="false" ' +
    'aria-label="Reader URL — type a URL or search, Enter to go">' +
    '<button data-a="extract">Extract</button>' +
    '<button data-a="toggle">Original</button>' +
    '<button data-a="plain">Inspect</button>' +
    '<button data-a="theme" title="Light/dark">◐</button>';
  document.documentElement.appendChild(bar);
  const urlBox = bar.querySelector("#cmmint-url");
  urlBox.value = location.href;
  urlBox.addEventListener("focus", () => urlBox.select());
  urlBox.addEventListener("keydown", (e) => {
    e.stopPropagation();
    if (e.key === "Enter") {
      const target = safeUrl(urlBox.value);
      if (target) location.href = target;
    } else if (e.key === "Escape") {
      urlBox.value = location.href; urlBox.blur();
    }
  });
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
