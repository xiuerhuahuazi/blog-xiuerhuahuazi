/* 站点交互：主题切换（默认夜，含圆形揭示）、句对联动、阅读进度、目录高亮、文档预览、图集弹框、词表族筛选、复制。无依赖。 */
(function () {
  'use strict';

  var root = document.documentElement;
  var KEY = 'site-theme';
  var THEME_COLOR = { dark: '#20222e', light: '#eef0f4' };
  var toggle = document.querySelector('[data-theme-toggle]');
  var reduceQuery = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;

  // 默认夜：只有显式的 light 才算浅色；缺失、旧值 'dark' 或其它一律归到 dark。
  if (root.dataset.theme !== 'light') root.dataset.theme = 'dark';

  function isDark() { return root.dataset.theme === 'dark'; }
  function prefersReduced() { return !!(reduceQuery && reduceQuery.matches); }

  function syncButton() {
    if (!toggle) return;
    // 固定名「深色模式」+ aria-pressed 表示当前是否处于深色：
    // 读屏得到「深色模式，已按下 / 未按下」，不再出现「切换到浅色模式，已按下」的自相矛盾播报。
    toggle.setAttribute('aria-label', '深色模式');
    toggle.setAttribute('aria-pressed', isDark() ? 'true' : 'false');
  }

  function syncChrome() {
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', isDark() ? THEME_COLOR.dark : THEME_COLOR.light);
    syncButton();
  }

  syncChrome();

  if (toggle) {
    // intended 是「最近一次请求的目标主题」。View Transition 的更新回调是异步的，
    // 连点时 dataset.theme 还没写入，不能拿它推导下一次目标；每次点击从 intended 取反，
    // 由最后一次过渡（token === seq）负责把主题落地，被取代的旧过渡不再写状态。
    var intended = isDark() ? 'dark' : 'light';
    var seq = 0;

    toggle.addEventListener('click', function () {
      var target = intended === 'dark' ? 'light' : 'dark';
      intended = target;
      var token = ++seq;

      function apply() {
        root.dataset.theme = target;
        try { localStorage.setItem(KEY, target); } catch (e) {}
        syncChrome();
      }
      function cleanup() { if (token === seq) root.classList.remove('theme-vt'); }

      // 支持 View Transitions 时，从按钮位置扩散一个圆把新主题揭开
      if (typeof document.startViewTransition !== 'function' || prefersReduced()) {
        root.classList.remove('theme-vt');
        apply();
        return;
      }

      var rect = toggle.getBoundingClientRect();
      var x = rect.left + rect.width / 2;
      var y = rect.top + rect.height / 2;
      var r = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y));
      root.style.setProperty('--vt-x', x + 'px');
      root.style.setProperty('--vt-y', y + 'px');
      root.style.setProperty('--vt-r', r + 'px');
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
      if (vt.ready && typeof vt.ready.then === 'function') {
        vt.ready.then(null, function () {
          if (token === seq && root.dataset.theme !== target) apply();
        });
      }
      if (vt.finished && typeof vt.finished.then === 'function') {
        vt.finished.then(cleanup, cleanup);
      }
    });
  }

  // 滚动渐入：head 里的 boot 只在「支持 IntersectionObserver 且未开 reduce」时加 js-motion，
  // CSS 也只在 html.js-motion 下才隐藏 [data-reveal]；没有 js-motion（无 JS / reduce / 老浏览器）
  // 时内容默认可见，这里不主动加隐藏态。
  var revealEls = document.querySelectorAll('[data-reveal]');
  function showAllReveal() {
    Array.prototype.forEach.call(revealEls, function (el) { el.classList.add('is-in'); });
  }
  if (root.classList.contains('js-motion')) {
    if (!('IntersectionObserver' in window) || prefersReduced()) {
      // 不支持 IO，或 boot 之后用户偏好已变成 reduce：撤掉隐藏能力，立即全部呈现
      root.classList.remove('js-motion');
      showAllReveal();
    } else {
      var revealObserver = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (!en.isIntersecting) return;
          en.target.classList.add('is-in');
          revealObserver.unobserve(en.target);
        });
      }, { rootMargin: '0px 0px -6% 0px', threshold: 0.05 });

      Array.prototype.forEach.call(revealEls, function (el) { revealObserver.observe(el); });
      // 告诉 head 的 3s 兜底：observer 已就位，别再移除 js-motion（否则会闪一下）
      root.dataset.motionReady = '1';

      if (reduceQuery) {
        var onReduceChange = function () {
          if (!reduceQuery.matches) return;
          root.classList.remove('js-motion');
          try { revealObserver.disconnect(); } catch (e) {}
          showAllReveal();
        };
        if (reduceQuery.addEventListener) { reduceQuery.addEventListener('change', onReduceChange); }
        else if (reduceQuery.addListener) { reduceQuery.addListener(onReduceChange); }
      }
    }
  }

  // 跨页过渡：新页首屏的 [data-reveal] 直接呈现（is-in + vt-snap），否则新页快照会拍到隐藏态；
  // 同时给首屏正在动画的元素关掉动画，免得快照拍到入场中途（CSS 若没有 .vt-snap 规则，只多一个无害 class）。
  addEventListener('pagereveal', function (e) {
    if (!e.viewTransition) return;
    var vh = window.innerHeight || root.clientHeight;
    Array.prototype.forEach.call(document.querySelectorAll('[data-reveal]'), function (el) {
      if (el.classList.contains('is-in')) return;
      var r = el.getBoundingClientRect();
      if (r.top >= vh) return;
      el.classList.add('is-in');
      el.classList.add('vt-snap');
    });
    if (typeof document.getAnimations !== 'function') return;
    try {
      document.getAnimations().forEach(function (anim) {
        var el = anim.effect && anim.effect.target;
        if (!el || !el.getBoundingClientRect || el === root || el === document.body) return;
        var r = el.getBoundingClientRect();
        if (r.top >= vh || r.bottom <= 0) return;
        el.classList.add('vt-snap');
      });
    } catch (err) {}
  });
})();

/* 句对联动：悬停/聚焦/点击任一侧，同组对侧同步点亮。
   CSS :has() 是主路径；这里给不支持 :has() 的浏览器和点击/触摸固定兜底：
   被操作侧加 is-active，同容器其他侧加 is-peer；失焦/离开/点容器外时移除。 */
(function () {
  'use strict';

  var pairs = document.querySelectorAll('[data-pair]');
  if (!pairs.length) return;

  Array.prototype.forEach.call(pairs, function (pair) {
    var sides = Array.prototype.slice.call(pair.querySelectorAll('[data-side="en"], [data-side="zh"]'));
    if (sides.length < 2) return;
    var state = { hover: null, focus: null, pinned: null };

    function apply() {
      var active = state.hover || state.focus || state.pinned;
      sides.forEach(function (side) {
        var on = side.getAttribute('data-side') === active;
        side.classList.toggle('is-active', on);
        side.classList.toggle('is-peer', !!active && !on);
      });
    }

    sides.forEach(function (side) {
      var value = side.getAttribute('data-side');
      side.addEventListener('mouseenter', function () { state.hover = value; apply(); });
      side.addEventListener('mouseleave', function () {
        if (state.hover === value) state.hover = null;
        apply();
      });
      side.addEventListener('focusin', function () { state.focus = value; apply(); });
      side.addEventListener('focusout', function (e) {
        if (e.relatedTarget && side.contains(e.relatedTarget)) return;
        if (state.focus === value) state.focus = null;
        apply();
      });
      side.addEventListener('click', function () {
        state.pinned = state.pinned === value ? null : value;
        apply();
      });
    });

    // 点击容器外：取消固定；指针/焦点已不在句对上时一并清掉，避免触摸后留灯。
    document.addEventListener('click', function (e) {
      var insideSide = sides.some(function (side) { return side.contains(e.target); });
      if (insideSide || (!state.pinned && !state.hover && !state.focus)) return;
      state.pinned = null;
      state.hover = null;
      state.focus = null;
      apply();
    });
  });
})();

/* 阅读进度、目录跟随、文档预览、图集轮播与看图器：既有钩子语义保持不变。 */
(function () {
  'use strict';

  var root = document.documentElement;

  // 阅读进度条
  var bar = document.querySelector('.progress i');
  if (bar) {
    var ticking = false;
    var update = function () {
      ticking = false;
      var doc = document.documentElement;
      var max = doc.scrollHeight - window.innerHeight;
      var ratio = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
      bar.style.width = (ratio * 100).toFixed(2) + '%';
    };
    var onScroll = function () {
      if (!ticking) { ticking = true; window.requestAnimationFrame(update); }
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll, { passive: true });
    update();
  }

  // 目录跟随
  var toc = document.querySelector('.toc');
  if (toc) {
    var links = Array.prototype.slice.call(toc.querySelectorAll('a[href^="#"]'));
    var heads = links.map(function (a) {
      var id = decodeURIComponent(a.getAttribute('href').slice(1));
      return document.getElementById(id);
    }).filter(Boolean);

    if (heads.length) {
      var setActive = function (id) {
        links.forEach(function (a) {
          var on = decodeURIComponent(a.getAttribute('href').slice(1)) === id;
          a.classList.toggle('on', on);
          if (on) { a.setAttribute('aria-current', 'true'); }
          else { a.removeAttribute('aria-current'); }
        });
      };
      var spy = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) { setActive(en.target.id); }
        });
      }, { rootMargin: '-88px 0px -70% 0px', threshold: 0 });
      heads.forEach(function (h) { spy.observe(h); });
      setActive(heads[0].id);
    }
  }

  // 文档预览：点文件名看内容，右上角可复制；下载按钮单独走原文件
  var modal = document.getElementById('doc-modal');
  if (modal) {
    var panelBody = modal.querySelector('.doc-body');
    var panelTitle = modal.querySelector('.doc-title');
    var panelKind = modal.querySelector('.doc-kind');
    var copyBtn = modal.querySelector('.doc-copy');
    var lastTrigger = null;
    var copyTimer = null;

    var openModal = function (trigger) {
      var row = trigger.closest('.file-row');
      var src = row && row.querySelector('.doc-src');
      if (!src) return;
      lastTrigger = trigger;
      panelTitle.textContent = row.querySelector('.file-name').textContent;
      panelKind.textContent = row.querySelector('.file-kind').textContent;
      panelBody.textContent = src.textContent.replace(/\u00a0/g, ' ');
      modal.hidden = false;
      root.style.overflow = 'hidden';
      panelBody.scrollTop = 0;
      copyBtn.textContent = '复制';
      copyBtn.focus();
    };

    var closeModal = function () {
      modal.hidden = true;
      root.style.overflow = '';
      if (lastTrigger) { lastTrigger.focus(); lastTrigger = null; }
    };

    var copyText = function (text, done) {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () { fallback(text, done); });
      } else { fallback(text, done); }
    };

    var fallback = function (text, done) {
      var area = document.createElement('textarea');
      area.value = text;
      area.setAttribute('readonly', '');
      area.style.position = 'fixed';
      area.style.top = '-1000px';
      document.body.appendChild(area);
      area.select();
      try { document.execCommand('copy'); } catch (e) {}
      document.body.removeChild(area);
      done();
    };

    Array.prototype.forEach.call(document.querySelectorAll('.file-open'), function (btn) {
      btn.addEventListener('click', function () { openModal(btn); });
    });

    Array.prototype.forEach.call(modal.querySelectorAll('[data-doc-close]'), function (el) {
      el.addEventListener('click', closeModal);
    });

    copyBtn.addEventListener('click', function () {
      copyText(panelBody.textContent, function () {
        copyBtn.textContent = '已复制';
        clearTimeout(copyTimer);
        copyTimer = setTimeout(function () { copyBtn.textContent = '复制'; }, 1600);
      });
    });

    document.addEventListener('keydown', function (e) {
      if (modal.hidden) return;
      if (e.key === 'Escape') { closeModal(); }
    });
  }

  // 图片轮播 + 提示词弹框
  var galleries = Array.prototype.slice.call(document.querySelectorAll('.gallery'));
  var promptModal = document.getElementById('prompt-modal');
  if (galleries.length && promptModal) {
    var pmImg = promptModal.querySelector('.pm-img');
    var pmTitle = promptModal.querySelector('.pm-title');
    var pmMeta = promptModal.querySelector('.pm-meta');
    var pmPrompt = promptModal.querySelector('.pm-prompt');
    var pmDots = promptModal.querySelector('.pm-dots');
    var pmMedia = promptModal.querySelector('.pm-media');
    var pmPrev = promptModal.querySelector('.pm-nav.prev');
    var pmNext = promptModal.querySelector('.pm-nav.next');
    var pmCopy = promptModal.querySelector('.pm-copy');
    var pmClose = promptModal.querySelector('.pm-close');
    var cur = null;
    var curIdx = 0;
    var copyTimer2 = null;
    var lastHit = null;

    var copyRaw = function (text, done) {
      var area = document.createElement('textarea');
      area.value = text;
      area.setAttribute('readonly', '');
      area.style.position = 'fixed';
      area.style.top = '-1000px';
      document.body.appendChild(area);
      area.select();
      var ok = false;
      try { ok = document.execCommand('copy'); } catch (e) {}
      document.body.removeChild(area);
      if (!ok && navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, done);
        return;
      }
      done();
    };

    var syncDots = function () {
      pmDots.innerHTML = '';
      if (cur.slides.length < 2) return;
      cur.slides.forEach(function (slide, i) {
        var dot = document.createElement('button');
        dot.type = 'button';
        dot.className = 'pm-dot' + (i === curIdx ? ' on' : '');
        dot.setAttribute('aria-label', '第 ' + (i + 1) + ' 张');
        dot.addEventListener('click', function () { cur.show(i); });
        pmDots.appendChild(dot);
      });
    };

    // 没有提示词的图（参考图、过程图）不进提示词弹框，走普通看图器
    var imgViewer = null;
    var ivGallery = null, ivIdx = 0;
    var ivFill = function () {
      if (!imgViewer || !ivGallery) return;
      var slide = ivGallery.slides[ivIdx];
      ivGallery.setPos(ivIdx);
      var img = slide.querySelector('.gslide-img');
      var ivImg = imgViewer.querySelector('.iv-img');
      ivImg.src = img.currentSrc || img.src;
      ivImg.alt = img.alt;
      imgViewer.querySelector('.iv-cap').textContent = slide.querySelector('.gslide-cap').textContent;
      if (!promptModal.hidden && cur === ivGallery) { curIdx = ivIdx; fill(slide); }
      var single = ivGallery.slides.length < 2;
      imgViewer.querySelector('.iv-nav.prev').hidden = single;
      imgViewer.querySelector('.iv-nav.next').hidden = single;
    };
    var openImageViewer = function (gallery, idx) {
      if (!imgViewer) {
        imgViewer = document.createElement('div');
        imgViewer.className = 'img-viewer';
        imgViewer.hidden = true;
        imgViewer.innerHTML = '<div class="iv-backdrop" data-iv-close></div>' +
          '<button class="iv-close" type="button" data-iv-close aria-label="关闭">×</button>' +
          '<button class="iv-nav prev" type="button" aria-label="上一张">‹</button>' +
          '<img class="iv-img" alt="">' +
          '<p class="iv-cap"></p>' +
          '<button class="iv-nav next" type="button" aria-label="下一张">›</button>';
        document.body.appendChild(imgViewer);
        imgViewer.querySelector('.iv-close').addEventListener('click', closeImageViewer);
        imgViewer.querySelector('.iv-backdrop').addEventListener('click', closeImageViewer);
        imgViewer.querySelector('.iv-nav.prev').addEventListener('click', function () { ivIdx = (ivIdx - 1 + ivGallery.slides.length) % ivGallery.slides.length; ivFill(); });
        imgViewer.querySelector('.iv-nav.next').addEventListener('click', function () { ivIdx = (ivIdx + 1) % ivGallery.slides.length; ivFill(); });
      }
      ivGallery = gallery; ivIdx = idx;
      ivFill();
      imgViewer.hidden = false;
      root.style.overflow = 'hidden';
      imgViewer.querySelector('.iv-close').focus();
    };
    var closeImageViewer = function () {
      if (!imgViewer) return;
      imgViewer.hidden = true;
      root.style.overflow = promptModal.hidden ? '' : 'hidden';
    };
    var hasPrompt = function (slide) {
      var raw = slide.querySelector('.gslide-raw');
      return !!(raw && raw.textContent.trim());
    };

    var placeNav = function () {
      if (!pmImg.naturalWidth || promptModal.hidden) return;
      var mr = pmMedia.getBoundingClientRect();
      var ir = pmImg.getBoundingClientRect();
      if (!ir.width) return;
      pmPrev.style.left = Math.max(8, Math.round(ir.left - mr.left + 10)) + 'px';
      pmNext.style.right = Math.max(8, Math.round(mr.right - ir.right + 10)) + 'px';
    };
    pmImg.addEventListener('load', placeNav);
    window.addEventListener('resize', placeNav);

    var stepCur = function (delta) {
      if (!cur || cur.slides.length < 2) return;
      cur.show(curIdx + delta);
    };
    pmPrev.addEventListener('click', function () { stepCur(-1); });
    pmNext.addEventListener('click', function () { stepCur(1); });

    var wheelLock = 0;
    pmMedia.addEventListener('wheel', function (e) {
      if (!cur || cur.slides.length < 2) return;
      if (Math.abs(e.deltaY) < 4 && Math.abs(e.deltaX) < 4) return;
      e.preventDefault();
      var now = Date.now();
      if (now - wheelLock < 380) return;
      wheelLock = now;
      stepCur((e.deltaY || e.deltaX) > 0 ? 1 : -1);
    }, { passive: false });

    pmMedia.addEventListener('mousemove', function (e) {
      var ir = pmImg.getBoundingClientRect();
      if (!ir.width) return;
      pmMedia.classList.toggle('show-prev', e.clientX < ir.left + ir.width * .16);
      pmMedia.classList.toggle('show-next', e.clientX > ir.right - ir.width * .16);
    });
    pmMedia.addEventListener('mouseleave', function () {
      pmMedia.classList.remove('show-prev', 'show-next');
    });
    pmImg.addEventListener('click', function () {
      if (cur) { openImageViewer(cur, curIdx); }
    });

    var fill = function (slide) {
      var img = slide.querySelector('.gslide-img');
      pmImg.src = img.currentSrc || img.src;
      pmImg.alt = img.alt;
      pmTitle.textContent = slide.querySelector('.gslide-cap').textContent;
      pmMeta.textContent = slide.querySelector('.gslide-meta').textContent;
      pmPrompt.innerHTML = slide.querySelector('.gslide-prompt').innerHTML;
      pmPrompt.scrollTop = 0;
      var rawEl = slide.querySelector('.gslide-raw');
      var hasRaw = !!(rawEl && rawEl.textContent.trim());
      pmCopy.hidden = !hasRaw;
      if (!hasRaw && !pmPrompt.textContent.trim()) {
        pmPrompt.textContent = '这是一张参考图，不是生成图，没有提示词可复制。';
      }
      pmCopy.textContent = '复制提示词';
      syncDots();
    };

    var openPrompt = function (gallery, idx, hit) {
      cur = gallery; curIdx = idx; lastHit = hit;
      var single = gallery.slides.length < 2;
      pmPrev.hidden = single;
      pmNext.hidden = single;
      fill(gallery.slides[idx]);
      gallery.setPos(idx);
      promptModal.hidden = false;
      root.style.overflow = 'hidden';
      placeNav();
      pmClose.focus();
    };

    var closePrompt = function () {
      promptModal.hidden = true;
      root.style.overflow = '';
      if (lastHit) { lastHit.focus(); lastHit = null; }
      cur = null;
    };

    var posFor = function (i, n, idx) {
      if (i === idx) return 'active';
      if (n < 2) return 'hidden';
      if (n === 2) return i === (idx + 1) % 2 ? 'prev' : 'hidden';
      if (i === (idx - 1 + n) % n) return 'prev';
      if (i === (idx + 1) % n) return 'next';
      return 'hidden';
    };

    var deckLayouts = [];

    galleries.forEach(function (el) {
      var slides = Array.prototype.slice.call(el.querySelectorAll('.gslide'));
      if (!slides.length) return;
      var track = el.querySelector('.gallery-track');
      var cap = el.querySelector('.gallery-cap');
      var capText = el.querySelector('.gallery-cap-text');
      var capMeta = el.querySelector('.gallery-cap-meta');
      var idx = 0;
      var capTimer = 0;

      var arOf = function (slide) {
        var v = parseFloat(slide.style.getPropertyValue('--ar'));
        return v > 0 ? v : 1.5;
      };

      // 让画布跟着当前这张图的比例走：中间卡按比例占宽，两侧只做小缩略，互不遮挡
      var layout = function () {
        if (!track) return;
        var W = track.clientWidth;
        if (!W) return;
        var narrow = window.matchMedia('(max-width: 720px)').matches;
        var maxH = narrow ? Math.min(W / arOf(slides[idx]), 620) : Math.min(460, W * .92);
        var a = arOf(slides[idx]);
        var aw = narrow ? W : Math.min(W * .62, maxH * a);
        var ah = aw / a;
        track.style.height = Math.round(ah) + 'px';
        var gutter = Math.max(0, (W - aw) / 2 - 14);
        slides.forEach(function (slide) {
          var sa = arOf(slide);
          var pos = slide.dataset.pos;
          if (pos === 'active') {
            slide.style.width = Math.round(aw) + 'px';
            slide.style.height = Math.round(ah) + 'px';
            slide.style.left = '0px';
            slide.style.right = '0px';
          } else if (narrow) {
            slide.style.width = '0px';
            slide.style.height = '0px';
          } else {
            var tw = Math.max(56, Math.min(W * .2, gutter, ah * .8 * sa));
            var th = tw / sa;
            slide.style.width = Math.round(tw) + 'px';
            slide.style.height = Math.round(th) + 'px';
            if (pos === 'prev') { slide.style.left = Math.round((W - aw) / 2 - 14 - tw) + 'px'; slide.style.right = 'auto'; }
            if (pos === 'next') { slide.style.left = Math.round((W + aw) / 2 + 14) + 'px'; slide.style.right = 'auto'; }
          }
        });
      };

      var gallery = {
        el: el, slides: slides,
        setPos: function (i) {
          idx = (i + slides.length) % slides.length;
          slides.forEach(function (slide, k) {
            slide.dataset.pos = posFor(k, slides.length, idx);
          });
          var t = slides[idx].querySelector('.gslide-cap').textContent;
          var m = slides[idx].querySelector('.gslide-meta').textContent;
          if (capText.textContent !== t || capMeta.textContent !== m) {
            if (cap) cap.classList.add('is-fading');
            clearTimeout(capTimer);
            capTimer = setTimeout(function () {
              capText.textContent = t;
              capMeta.textContent = m;
              if (cap) cap.classList.remove('is-fading');
            }, 150);
          }
          layout();
        },
        show: function (i) {
          this.setPos(i);
          if (cur === this) { curIdx = idx; fill(slides[idx]); }
        },
        layout: layout
      };

      el._gallery = gallery;
      deckLayouts.push(layout);
      gallery.setPos(0);

      el.querySelector('.gallery-arrow.prev').addEventListener('click', function () {
        gallery.setPos(idx - 1);
      });
      el.querySelector('.gallery-arrow.next').addEventListener('click', function () {
        gallery.setPos(idx + 1);
      });

      slides.forEach(function (slide, i) {
        var hit = slide.querySelector('.gslide-hit');
        hit.addEventListener('click', function () {
          var pos = slide.dataset.pos;
          if (pos === 'active') {
            if (hasPrompt(slide)) { openPrompt(gallery, i, hit); }
            else { openImageViewer(gallery, i); }
          }
          else { gallery.setPos(i); }
        });
      });
    });

    var relayout = function () { deckLayouts.forEach(function (fn) { fn(); }); };
    window.addEventListener('resize', relayout);
    if (document.fonts && document.fonts.ready) { document.fonts.ready.then(relayout); }

    Array.prototype.forEach.call(document.querySelectorAll('.post-figure'), function (fig) {
      var hit = fig.querySelector('.pf-hit');
      if (!hit) return;
      var single = { slides: [fig], setPos: function () {}, show: function () {} };
      fig._gallery = single;
      hit.addEventListener('click', function () {
        if (hasPrompt(fig)) { openPrompt(single, 0, hit); }
        else { openImageViewer(single, 0); }
      });
    });

    Array.prototype.forEach.call(promptModal.querySelectorAll('[data-pm-close]'), function (el) {
      el.addEventListener('click', closePrompt);
    });

    pmCopy.addEventListener('click', function () {
      var raw = cur ? cur.slides[curIdx].querySelector('.gslide-raw').textContent : '';
      copyRaw(raw, function () {
        pmCopy.textContent = '已复制';
        clearTimeout(copyTimer2);
        copyTimer2 = setTimeout(function () { pmCopy.textContent = '复制提示词'; }, 1600);
      });
    });

    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        if (imgViewer && !imgViewer.hidden) { closeImageViewer(); return; }
        if (!promptModal.hidden) { closePrompt(); }
        return;
      }
      var isPrev = e.key === 'ArrowLeft';
      var isNext = e.key === 'ArrowRight';
      if (!isPrev && !isNext) return;
      // 看图器打开时，方向键操作看图器（单图时不动）
      if (imgViewer && !imgViewer.hidden && ivGallery) {
        if (ivGallery.slides.length < 2) return;
        e.preventDefault();
        ivIdx = (ivIdx + (isNext ? 1 : -1) + ivGallery.slides.length) % ivGallery.slides.length;
        ivFill();
        return;
      }
      if (!promptModal.hidden && cur && cur.slides.length > 1) {
        e.preventDefault();
        cur.show(curIdx + (isNext ? 1 : -1));
      }
    });
  }
})();

/* 词表索引：按族筛选。脚本没跑时筛选条不出现（模板里带 hidden），各族照常全部展开。 */
(function () {
  'use strict';

  var bar = document.querySelector('[data-term-filters]');
  if (!bar) return;
  var buttons = bar.querySelectorAll('[data-term-filter]');
  var families = document.querySelectorAll('.term-family[data-family]');
  if (!buttons.length || !families.length) return;

  function apply(value) {
    Array.prototype.forEach.call(buttons, function (btn) {
      var on = btn.getAttribute('data-term-filter') === value;
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    Array.prototype.forEach.call(families, function (el) {
      el.hidden = value !== '' && el.getAttribute('data-family') !== value;
    });
  }

  Array.prototype.forEach.call(buttons, function (btn) {
    btn.addEventListener('click', function () {
      apply(btn.getAttribute('data-term-filter'));
    });
  });

  bar.hidden = false;
})();

/* 词表：复制「能要什么」。没有 clipboard 或非安全上下文时，按钮保持 hidden。 */
(function () {
  'use strict';

  var buttons = document.querySelectorAll('[data-copy]');
  if (!buttons.length || !navigator.clipboard || !navigator.clipboard.writeText) return;

  Array.prototype.forEach.call(buttons, function (btn) {
    var label = btn.textContent;
    btn.hidden = false;
    btn.addEventListener('click', function () {
      navigator.clipboard.writeText(btn.getAttribute('data-copy') || '').then(function () {
        btn.textContent = '已复制';
        btn.setAttribute('data-copied', '1');
        setTimeout(function () {
          btn.textContent = label;
          btn.removeAttribute('data-copied');
        }, 1600);
      }, function () {});
    });
  });
})();
