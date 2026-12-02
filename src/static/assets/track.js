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
})();
