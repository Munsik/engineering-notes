const t = (ko, en) => document.documentElement.lang.startsWith('en') ? en : ko;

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

// A shared exercise URL can land a reader several screens below the article title.
export function addLabContext(lab) {
  const trail = document.querySelector('.en-trail a:last-child');
  const heading = document.querySelector('h1#_top');
  if (!lab || !heading || lab.querySelector('.lab-context')) return;
  const line = document.createElement('div');
  line.className = 'lab-context not-content';
  line.setAttribute('data-pagefind-ignore', '');
  const title = document.createElement('span');
  title.textContent = heading.textContent.trim();
  const start = document.createElement('a');
  start.href = '#_top';
  start.textContent = t('글 처음부터 읽기', 'Read from the start');
  line.append(title);
  if (trail) line.append(trail.cloneNode(true));
  line.append(start);
  lab.prepend(line);
}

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
