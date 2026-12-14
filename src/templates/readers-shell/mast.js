<script id="site-mast-script">
(function () {
  'use strict';
  var root = document.documentElement;
  var KEY = 'site-theme';
  var btn = document.querySelector('[data-theme-toggle]');
  var reduce = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var COLOR = { dark: '#20222e', light: '#eef0f4' };

  // 默认夜：与站内 site.js 同一语义——只有显式的 light 才算浅色，
  // 缺失、旧值 'dark' 或其它一律归到 dark。
  if (root.getAttribute('data-theme') !== 'light') root.setAttribute('data-theme', 'dark');

  function isDark() { return root.getAttribute('data-theme') === 'dark'; }
  function prefersReduced() { return !!(reduce && reduce.matches); }

  function sync() {
    if (btn) {
      // 固定名「深色模式」+ aria-pressed 表示当前是否处于深色：
      // 读屏得到「深色模式，已按下 / 未按下」，不会出现「切换到浅色模式，已按下」的自相矛盾播报。
      btn.setAttribute('aria-label', '深色模式');
      btn.setAttribute('aria-pressed', isDark() ? 'true' : 'false');
    }
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', isDark() ? COLOR.dark : COLOR.light);
  }
  sync();
  if (!btn) return;

  // intended 是「最近一次请求的目标主题」。View Transition 的更新回调是异步的，
  // 连点时 data-theme 还没写入，不能拿它推导下一次目标；每次点击从 intended 取反，
  // 由最后一次过渡（token === seq）负责把主题落地，被取代的旧过渡不再写状态。
  var intended = isDark() ? 'dark' : 'light';
  var seq = 0;

  btn.addEventListener('click', function () {
    var target = intended === 'dark' ? 'light' : 'dark';
    intended = target;
    var token = ++seq;

    function apply() {
      root.setAttribute('data-theme', target);
      try { localStorage.setItem(KEY, target); } catch (e) {}
      sync();
    }
    function cleanup() { if (token === seq) root.classList.remove('theme-vt'); }

    if (typeof document.startViewTransition !== 'function' || prefersReduced()) {
      root.classList.remove('theme-vt');
      apply();
      return;
    }

    var rect = btn.getBoundingClientRect();
    var x = rect.left + rect.width / 2;
    var y = rect.top + rect.height / 2;
    var rad = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
    root.style.setProperty('--vt-x', x + 'px');
    root.style.setProperty('--vt-y', y + 'px');
    root.style.setProperty('--vt-r', rad + 'px');
    root.classList.add('theme-vt');

    var vt;
    try {
      vt = document.startViewTransition(function () {
        if (token === seq) apply();
      });
    } catch (e) {
      cleanup();
      apply();
      return;
    }
    // 被后一次快速点击跳过时 ready 会以 AbortError 拒绝，必须接住，否则变成未捕获 Promise 拒绝。
    // 只有自己仍是最新请求、且更新回调没能落地时，才兜底应用目标。
    if (vt && vt.ready && typeof vt.ready.then === 'function') {
      vt.ready.then(null, function () {
        if (token === seq && root.getAttribute('data-theme') !== target) apply();
      });
    }
    if (vt && vt.finished && typeof vt.finished.then === 'function') {
      vt.finished.then(cleanup, cleanup);
    }
  });
})();
</script>