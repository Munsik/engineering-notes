// Mermaid replaces its placeholders after native fragment navigation. Only
// diagrams above the requested section can push that section off screen.
const fragments = new Set(['#triage-lab', '#rule-lab', '#placement-lab', '#key-takeaway']);

function alignAfterDiagrams(hash: string) {
  if (!hash) return;
  let id: string;
  try {
    id = decodeURIComponent(hash.slice(1));
  } catch {
    return; // Malformed percent escape in an incoming URL.
  }
  const target = document.getElementById(id);
  if (!target) return;
  // Old section URLs point to an empty span in its own paragraph. These
  // aliases move with the heading when a diagram above finishes loading.
  const alias = target.matches('main .sl-markdown-content p > span[id]:only-child:empty')
    && !target.parentElement?.textContent?.trim();
  if (!fragments.has(hash) && !alias && !target.matches('main .sl-markdown-content :is(h2,h3,h4,h5,h6)')) return;
  const pending = Array.from(document.querySelectorAll('main pre.mermaid:not([data-processed])'))
    .filter(node => node.compareDocumentPosition(target) & Node.DOCUMENT_POSITION_FOLLOWING);
  if (!pending.length) return;

  const controls = new AbortController();
  const observer = new MutationObserver(() => {
    if (pending.some(node => !node.hasAttribute('data-processed'))) return;
    observer.disconnect();
    document.fonts.ready.then(() => requestAnimationFrame(() => {
      if (!controls.signal.aborted && location.hash === hash && target.isConnected) {
        target.scrollIntoView({ block: 'start', behavior: 'instant' });
      }
      stop();
    }));
  });
  function stop() {
    controls.abort();
    observer.disconnect();
  }
  // Respect a new destination or any input from a reader who has moved on.
  const options = { passive: true, signal: controls.signal };
  for (const event of ['wheel', 'touchstart', 'pointerdown', 'keydown', 'pagehide']) {
    window.addEventListener(event, stop, options);
  }
  window.addEventListener('hashchange', () => { if (location.hash !== hash) stop(); }, options);
  for (const node of pending) observer.observe(node, { attributeFilter: ['data-processed'] });
}

const navigation = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming | undefined;
if (navigation?.type !== 'back_forward') alignAfterDiagrams(location.hash);

document.addEventListener('click', event => {
  if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
  const link = event.target instanceof Element && event.target.closest<HTMLAnchorElement>('a[href]');
  if (!link || !link.hash || (link.target && link.target !== '_self')) return;
  if (link.origin === location.origin && link.pathname === location.pathname && link.search === location.search) {
    alignAfterDiagrams(link.hash);
  }
});
