// One Chromium window. "Inspect" slides the plain page in as a
// right-hand panel inside the reader (content.js); no extra windows.
//
// Frame-strip narrowing (audit 2027-01-02): the x-frame-options/CSP
// stripping ruleset ships DISABLED and is enabled only while the
// Inspect panel is open, then disabled again on close — it is not
// broad/all-subframe for the whole reader profile all the time.
chrome.runtime.onMessage.addListener((msg) => {
  if (!msg || msg.cmmint !== "frame-strip") return;
  const opts = msg.on
    ? { enableRulesetIds: ["frame"] }
    : { disableRulesetIds: ["frame"] };
  chrome.declarativeNetRequest.updateEnabledRulesets(opts)
    .catch(() => {});
});
