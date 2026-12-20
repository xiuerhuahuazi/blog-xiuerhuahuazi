(() => {
  const toc = document.querySelector('.toc-panel');
  if (!toc) return;
  for (const link of toc.querySelectorAll('a.l2[href^="#"]')) {
    const fragment = link.getAttribute('href');
    const section = document.getElementById(fragment.slice(1));
    const heading = section?.querySelector(':scope > .sec-head');
    if (!heading) continue;
    const anchor = document.createElement('a');
    anchor.className = 'reader-section-link';
    anchor.href = fragment;
    anchor.textContent = '本节链接';
    anchor.setAttribute('aria-label', '本节链接：' + (section.querySelector('h2')?.textContent.trim() || link.textContent.trim()));
    heading.append(anchor);
    let reset;
    const spoken = document.createElement('span');
    spoken.className = 'reader-copy-status';
    spoken.setAttribute('role', 'status');
    heading.append(spoken);
    anchor.addEventListener('click', async event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || !navigator.clipboard?.writeText) return;
      event.preventDefault();
      try {
        await navigator.clipboard.writeText(anchor.href);
        anchor.textContent = '已复制';
        spoken.textContent = '已复制本节链接';
        clearTimeout(reset);
        reset = setTimeout(() => {
          anchor.textContent = '本节链接';
          spoken.textContent = '';
        }, 2200);
      } catch (_) {
        location.hash = fragment;
        anchor.textContent = '从地址栏复制';
        clearTimeout(reset);
        reset = setTimeout(() => { anchor.textContent = '本节链接'; spoken.textContent = ''; }, 3500);
        spoken.textContent = '无法复制，可从地址栏复制本节链接';
      }
    });
  }
})();
