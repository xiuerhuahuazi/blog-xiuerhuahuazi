/* 访问统计事件：外链点击 + 阅读深度。统计脚本没加载时整段静默。 */
(function () {
  function trackEvent(path, title) {
    var gc = window.goatcounter;
    if (!gc || typeof gc.count !== 'function') return;
    try { gc.count({ path: path, title: title, event: true }); } catch (e) {}
  }

  // 外链点击：按目标域名聚合，站内链接不记
  document.addEventListener('click', function (e) {
    var el = e.target;
    if (!el || !el.closest) return;
    var a = el.closest('a[href]');
    if (!a) return;
    var href = a.getAttribute('href') || '';
    if (!/^https?:\/\//i.test(href)) return;
    var host;
    try { host = new URL(href, location.href).hostname; } catch (err) { return; }
    if (!host || host === location.hostname) return;
    trackEvent('outbound/' + host, 'Outbound: ' + host);
  }, true);

  // Reader pathways: only a curated route ID leaves the browser. The tab-local
  // marker matches the intended first reader and next destination, not a user.
  var routeKey = 'moonlit:route';
  var routeId = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
  document.addEventListener('click', function (e) {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    var a = e.target && e.target.closest && e.target.closest('a[data-route-start],a[data-route-followup]');
    if (!a || a.target && a.target !== '_self') return;
    try {
      var href = new URL(a.href);
      if (href.origin !== location.origin) return;
      if (a.hasAttribute('data-route-start')) {
        var id = a.dataset.routeStart;
        var next = new URL(a.dataset.routeNext, document.baseURI);
        if (!routeId.test(id) || next.origin !== location.origin) return;
        sessionStorage.setItem(routeKey, JSON.stringify({
          id: id, from: href.pathname, to: next.pathname, time: Date.now()
        }));
        trackEvent('reading-route/open/' + id, 'Reading route opened');
      } else {
        var state = JSON.parse(sessionStorage.getItem(routeKey));
        if (!state || typeof state.id !== 'string' || !routeId.test(state.id)
           || state.from !== location.pathname || state.to !== href.pathname
           || Date.now() - state.time > 1800000 || Date.now() < state.time) return;
        sessionStorage.removeItem(routeKey);
        trackEvent('reading-route/continue/' + state.id, 'Reading route continued');
      }
    } catch (_) { /* storage unavailable: never block navigation */ }
  });

  // 阅读深度：25 / 50 / 75 / 100 各记一次
  var marks = [25, 50, 75, 100];
  var seen = {};
  var ticking = false;
  function check() {
    ticking = false;
    var max = document.documentElement.scrollHeight - window.innerHeight;
    if (max <= 0) return;
    var pct = Math.max(0, Math.min(100, Math.round((window.scrollY / max) * 100)));
    for (var i = 0; i < marks.length; i++) {
      var m = marks[i];
      if (!seen[m] && pct >= m) { seen[m] = 1; trackEvent('scroll/' + m, 'Scroll depth ' + m + '%'); }
    }
  }
  window.addEventListener('scroll', function () {
    if (ticking) return;
    ticking = true;
    window.requestAnimationFrame(check);
  }, { passive: true });

  // ---------------------------------------------------------------- 阅读交互
  // 每页最多各记一次，避免一个读者刷出几十条事件。
  var once = {};
  function onceEvent(key, path, title) {
    if (once[key]) return;
    once[key] = 1;
    trackEvent(path, title);
  }

  var lastMode = null;
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t || !t.closest) return;
    var modeBtn = t.closest('button[data-mode]');
    if (modeBtn) {
      var m = modeBtn.getAttribute('data-mode');
      if (m && m !== lastMode) {
        lastMode = m;
        trackEvent('reader/mode-' + m, 'Reader mode: ' + m);
      }
    }
    if (t.closest('.term')) onceEvent('term', 'reader/term', 'Term card opened');
    if (t.closest('sup.tn')) onceEvent('note', 'reader/note', 'Translator note opened');
    if (t.closest('figure img, .fig img')) onceEvent('figure', 'reader/figure', 'Figure viewer opened');
    if (t.closest('[data-theme-toggle], .sm-theme')) {
      setTimeout(function () {
        var theme = document.documentElement.getAttribute('data-theme') || 'light';
        onceEvent('theme', 'theme/' + theme, 'Theme: ' + theme);
      }, 200);
    }
  });

  // 键盘用户用 Tab 聚焦术语卡，跟点击一样算一次
  document.addEventListener('focusin', function (e) {
    var t = e.target;
    if (t && t.closest && t.closest('.term')) onceEvent('term', 'reader/term', 'Term card opened');
  });
})();
