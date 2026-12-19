const t = (ko, en) => document.documentElement.lang.startsWith('en') ? en : ko;

// The browser can follow the fragment before the two diagrams above it
// replace their source text. Correct the initial jump once, after layout.
function alignInitialExercise() {
  const hash = location.hash;
  if (!['#triage-lab', '#rule-lab', '#placement-lab', '#key-takeaway'].includes(hash)) return;
  if (performance.getEntriesByType('navigation')[0]?.type === 'back_forward') return;
  const target = document.getElementById(hash.slice(1));
  if (!target) return;

  const diagrams = [...document.querySelectorAll('pre.mermaid')]
    .filter(node => node.compareDocumentPosition(target) & Node.DOCUMENT_POSITION_FOLLOWING);
  const controls = new AbortController();
  const observer = new MutationObserver(afterDiagrams);
  const stop = () => {
    controls.abort();
    observer.disconnect();
  };
  // Never pull a reader back after they navigate, interact or start scrolling.
  for (const event of ['wheel', 'touchstart', 'pointerdown', 'keydown', 'hashchange', 'pagehide']) {
    window.addEventListener(event, stop, { passive: true, signal: controls.signal });
  }
  function afterDiagrams() {
    if (diagrams.some(node => !node.hasAttribute('data-processed'))) return;
    observer.disconnect();
    document.fonts.ready.then(() => requestAnimationFrame(() => {
      if (!controls.signal.aborted && location.hash === hash) {
        target.scrollIntoView({ block: 'start', behavior: 'instant' });
      }
      stop();
    }));
  }
  for (const node of diagrams) observer.observe(node, { attributes: true, attributeFilter: ['data-processed'] });
  afterDiagrams();
}

// Keep each Mermaid SVG unique (it owns IDs for labels and arrowheads).
// Reserve its space in the article while the reader pans the actual diagram.
function addTreeViewer(tree, index) {
  const trigger = document.createElement('button');
  trigger.type = 'button';
  trigger.className = 'sd-enlarge';
  trigger.textContent = t('그림 확대', 'Enlarge diagram');
  trigger.setAttribute('aria-label', t('그림 ' + (index + 1) + ' 확대', 'Enlarge diagram ' + (index + 1)));
  trigger.setAttribute('aria-haspopup', 'dialog');
  tree.before(trigger);
  trigger.addEventListener('click', () => {
    const svg = tree.querySelector('svg');
    if (!svg) return;
    const viewer = document.createElement('dialog');
    viewer.className = 'sd-viewer';
    viewer.setAttribute('aria-label', t('그림', 'Diagram'));
    const toolbar = document.createElement('div');
    toolbar.textContent = t('그림을 밀어서 이동하세요.', 'Swipe to explore the diagram.');
    const close = document.createElement('button');
    close.type = 'button';
    close.textContent = t('닫기', 'Close');
    toolbar.append(close);
    const placeholder = document.createElement('div');
    placeholder.style.height = tree.getBoundingClientRect().height + 'px';
    tree.replaceWith(placeholder);
    const pane = document.createElement('div');
    pane.className = 'sd-pan';
    pane.tabIndex = 0;
    pane.append(tree);
    viewer.append(toolbar, pane);
    document.body.append(viewer);
    viewer.addEventListener('close', () => {
      placeholder.replaceWith(tree);
      viewer.remove();
      trigger.focus({ preventScroll: true });
    }, { once: true });
    close.addEventListener('click', () => viewer.close());
    viewer.showModal();
    const entry = svg.querySelector('g.node')?.getBoundingClientRect();
    pane.scrollLeft = (entry ? entry.left + entry.width / 2 - pane.getBoundingClientRect().left : pane.scrollWidth / 2) - pane.clientWidth / 2;
  });
}

if (typeof HTMLDialogElement !== 'undefined' && HTMLDialogElement.prototype.showModal) {
  document.querySelectorAll('main pre.mermaid').forEach(addTreeViewer);
}

alignInitialExercise();

// A result links to the article's static guidance, never to a predicted answer.
export function linkTakeaway(parent) {
  const takeaway = document.getElementById('key-takeaway');
  if (!takeaway) return;
  if (takeaway.dataset.next) {
    const action = document.createElement('p');
    action.className = 'sd-action';
    action.textContent = takeaway.dataset.next;
    parent.append(action);
  }
  const link = document.createElement('a');
  link.className = 'sd-takeaway-link';
  link.href = '#key-takeaway';
  link.textContent = t('실무에 적용할 핵심 판단 보기', 'See the key takeaway');
  parent.append(link);
}
