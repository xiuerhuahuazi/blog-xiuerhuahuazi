(() => {
  "use strict";
  const panel = document.querySelector("[data-change-filters]");
  if (!panel) return;
  const buttons = [...panel.querySelectorAll("[data-change-kind]")];
  const groups = [...document.querySelectorAll("[data-month]")];
  const monthLinks = [...document.querySelectorAll("[data-month-link]")];
  const count = document.querySelector("[data-change-count]");
  const empty = document.querySelector("[data-change-empty]");
  const allowed = new Set(buttons.map(b => b.dataset.changeKind));
  function current() {
    const kind = new URL(location.href).searchParams.get("kind") || "";
    return allowed.has(kind) ? kind : "";
  }
  function apply(kind) {
    let total = 0;
    buttons.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.changeKind === kind)));
    groups.forEach(group => {
      let visible = 0;
      group.querySelectorAll("[data-kind]").forEach(row => {
        row.hidden = Boolean(kind && row.dataset.kind !== kind);
        if (!row.hidden) visible++;
      });
      group.hidden = visible === 0;
      total += visible;
      const a = monthLinks.find(x => x.dataset.monthLink === group.dataset.month);
      if (a) {
        a.hidden = visible === 0;
        a.querySelector("span").textContent = String(visible);
      }
    });
    count.textContent = "显示 " + total + " 条更新";
    empty.hidden = total !== 0;
  }
  function hashTarget(url) {
    try { return url.hash ? document.getElementById(decodeURIComponent(url.hash.slice(1))) : null; } catch (_) { return null; }
  }
  function conflicts(target, kind) {
    if (!target || !kind) return false;
    if (target.dataset.kind) return target.dataset.kind !== kind;
    if (target.dataset.month) return !target.querySelector('[data-kind="' + kind + '"]');
    return false;
  }
  function synchronize() {
    let kind = current(); const url = new URL(location.href);
    if (conflicts(hashTarget(url), kind)) {
      url.searchParams.delete("kind"); history.replaceState(null, "", url); kind = "";
    }
    apply(kind);
  }
  buttons.forEach(b => b.addEventListener("click", () => {
    const kind = b.dataset.changeKind;
    const url = new URL(location.href);
    if (kind) url.searchParams.set("kind", kind);
    else url.searchParams.delete("kind");
    // A type change may hide the current target. Only keep anchors when visible.
    if (conflicts(hashTarget(url), kind)) url.hash = "";
    if (url.href !== location.href) history.pushState(null, "", url);
    apply(kind);
  }));
  addEventListener("popstate", synchronize);
  // An explicitly shared entry anchor takes precedence on the initial visit.
  panel.hidden = false;
  synchronize();
})();
