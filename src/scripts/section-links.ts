// Starlight keeps the fragment when changing locale. Resolve the other
// language's slug on arrival, without adding a second history entry.
const aliasData = document.querySelector<HTMLTemplateElement>('[data-section-aliases]');
const aliases = new Map<string, string>(JSON.parse(aliasData?.dataset.sectionAliases ?? '[]'));

function fragment() {
  try { return decodeURIComponent(location.hash.slice(1)); }
  catch { return ''; }
}

function preserveTarget() {
  const id = fragment();
  const target = document.getElementById(id);
  for (const link of document.querySelectorAll<HTMLAnchorElement>('.home-language a')) {
    link.hash = target && (target.matches('[data-asset], [data-topic-id], h2, #start') || id.startsWith('group-')) ? id : '';
  }
}

function alignInitialSection() {
  const id = fragment();
  if (!id || performance.getEntriesByType('navigation')
    .some(entry => (entry as PerformanceNavigationTiming).type === 'back_forward')) return;
  const original = document.getElementById(id);
  const target = original ?? document.getElementById(aliases.get(id) ?? '');
  if (!target || !target.closest('main')) return;
  if (!original) {
    const url = new URL(location.href);
    url.hash = target.id;
    history.replaceState(history.state, '', url);
  }

  // A Mermaid block above the destination changes height when the SVG is
  // inserted. Do not wait for unrelated diagrams below the requested section.
  const diagrams = [...document.querySelectorAll('main pre.mermaid')].filter(node =>
    node.compareDocumentPosition(target) & Node.DOCUMENT_POSITION_FOLLOWING);
  if (!diagrams.length && original) return;

  const hash = location.hash;
  const controls = new AbortController();
  const observer = new MutationObserver(align);
  const stop = () => {
    observer.disconnect();
    controls.abort();
    window.clearTimeout(timeout);
  };
  const timeout = window.setTimeout(stop, 10000);
  for (const event of ['wheel', 'touchstart', 'pointerdown', 'keydown', 'hashchange', 'pagehide']) {
    window.addEventListener(event, stop, { passive: true, signal: controls.signal });
  }
  function align() {
    if (diagrams.some(node => !node.hasAttribute('data-processed'))) return;
    observer.disconnect();
    document.fonts.ready.then(() => requestAnimationFrame(() => {
      if (!controls.signal.aborted && hash === location.hash) {
        target?.scrollIntoView({ block: 'start', behavior: 'instant' });
      }
      stop();
    }));
  }
  for (const node of diagrams) observer.observe(node, { attributes: true, attributeFilter: ['data-processed'] });
  align();
}

alignInitialSection();
preserveTarget();
window.addEventListener('hashchange', preserveTarget);

// Pagefind includes a copy of the article title for matches in the introduction.
// Keep its link and excerpt actionable while distinguishing it from the title.
const search = document.getElementById('starlight__search');
if (search) {
  const intro = document.documentElement.lang === 'en' ? 'Introduction' : '글 도입부';
  new MutationObserver(() => {
    const matches = search.querySelectorAll<HTMLAnchorElement>('.pagefind-ui__result-nested a[href$="#_top"]');
    for (const link of matches) {
      const title = link.closest('.pagefind-ui__result-inner')?.querySelector<HTMLAnchorElement>(':scope > .pagefind-ui__result-title a');
      // Preserve the text node that Pagefind reuses when the query changes.
      const text = link.firstChild;
      if (title && text instanceof Text && text.data !== intro &&
        title.textContent?.trim() === text.data.trim() && title.pathname === link.pathname) {
        text.data = intro;
      }
    }
  }).observe(search, { childList: true, subtree: true, characterData: true });
}
