import { cases } from './cases.mjs';
import { classify, score } from './rules.mjs';

const english = document.documentElement.lang.startsWith('en');
const t = (ko, en) => english ? en : ko;

// All copy and records are local. Never send user selections or the synthetic events.
const scenarios = {
  transfer: {
    name: t('내부 정보 유출', 'Insider data loss'),
    subject: t('고객정보 파일을 외부 저장소에 업로드', 'Upload of customer data to cloud storage'),
    ban: t('개인 계정으로 반출 금지', 'No transfers to personal accounts'),
    check: t('파일 버전과 대상 계정이 반출 승인서와 일치하나요?', 'Do the file version and recipient match the approval?'),
    logs: t('DLP 파일 분류, 클라우드 저장 로그, 반출 승인 이력. 전송 ID와 시도 번호를 대조합니다.', 'Match file classification, cloud storage logs and export approvals by transfer and attempt ID.'),
    high: t('파일과 대상 계정을 확인하고 추가 반출을 제한합니다. 외부 공유와 열람 범위를 조사합니다.', 'Verify the file and account, limit further exports and check sharing and access.'),
    blocked: t('같은 파일을 다른 계정이나 저장소로 다시 전송했는지 확인합니다.', 'Check for retries with the same file under another account or storage service.'),
    review: t('반출 시스템의 처리 내역을 원본과 대조합니다. 다음 반출 전에 담당자에게 확인을 요청합니다.', 'Reconcile the export ledger with source records. Ask the owner to verify before the next send.'),
    no_hit: t('이 룰의 조건에 해당하지 않습니다. 수신 계정 도용 여부는 별도로 확인합니다.', 'This rule does not match. Recipient account compromise requires separate evidence.'),
  },
  grant: {
    name: t('외부 침입', 'External intrusion'),
    subject: t('협력사 계정에 고객정보 추출 권한 부여', 'Grant of raw export privileges to a contractor'),
    ban: t('협력사에 원본 추출 권한 부여 금지', 'No raw export rights for contractors'),
    check: t('대상 계정, 역할, 작업 기간이 승인서와 일치하나요?', 'Do the grantee, role and time match the approved work?'),
    logs: t('권한 변경 로그의 대상 계정, 작업 승인 번호, 발급된 세션 ID를 확인합니다.', 'Correlate the grantee in the access change log with the work order and issued session ID.'),
    high: t('권한 회수와 세션 종료를 검토합니다. 해당 권한으로 추출 작업을 실행했는지 확인합니다.', 'Assess revoking the grant and session. Check whether the role was used to start an export.'),
    blocked: t('다른 그룹을 통해 같은 권한을 받았는지 확인합니다.', 'Check whether another group granted the same rights.'),
    review: t('실제 적용된 권한과 작업 시점의 승인 이력을 확인합니다.', 'Verify effective permissions and the authorization in effect at the time.'),
    no_hit: t('승인된 권한입니다. 로그인 자체가 의심스럽다면 세션을 따로 조사합니다.', 'The grant matches. Investigate suspicious sign-ins independently.'),
  },
  agent: {
    name: t('AI 에이전트', 'AI agent'),
    subject: t('에이전트가 고객정보를 외부 메일로 발송', 'Agent sending customer data by external email'),
    ban: t('해당 에이전트의 외부 발송 금지', 'No external sends by this agent'),
    check: t('이번 작업에서 발송과 수신자까지 승인했나요?', 'Did this task authorize sending to this recipient?'),
    logs: t('위임 내역의 작업 ID, 도구 호출 ID, 메일 시스템의 메시지 ID를 연결합니다.', 'Link the delegated task ID to the tool call ID and downstream message ID.'),
    high: t('후속 발송을 제한하고 실제 수신자와 첨부 파일을 확인합니다. 외부 문서의 영향은 별도로 조사합니다.', 'Limit further sends. Verify recipients and attachments. Investigate the influence of retrieved content separately.'),
    blocked: t('같은 작업에서 다른 도구를 통해 발송을 재시도했는지 확인합니다.', 'Check for another tool attempting the same send in this task.'),
    review: t('업무 시스템의 위임 내역과 메일 시스템의 최종 처리 결과를 확인합니다.', 'Verify the task delegation and final disposition in the mail system.'),
    no_hit: t('확인한 수신자와 발송 작업이 위임 범위에 포함됩니다.', 'The send and recipient are within the delegated scope.'),
  },
};

const outcomes = {
  high: t('High · 즉시 조사', 'High · Investigate now'),
  blocked: t('차단된 시도', 'Blocked attempt'),
  review: t('추가 확인 필요', 'Review required'),
  no_hit: t('이 룰에서는 경보 미발생', 'No alert from this rule'),
};
const reset = '<button type="reset">' + t('초기화', 'Reset') + '</button>';

function choices(name, legend, items, initial, type = 'radio') {
  const list = Object.entries(items).map(([value, text]) =>
    `<label><input name="${name}" value="${value}" type="${type}" ${value === initial ? 'checked' : ''}><span>${text}</span></label>`);
  return `<fieldset><legend>${legend}</legend><div class="options">${list.join('')}</div></fieldset>`;
}

function mount(root, body, render) {
  const form = document.createElement('form');
  form.autocomplete = 'off';
  form.innerHTML = body;
  form.addEventListener('submit', e => e.preventDefault());
  form.addEventListener('change', () => render(form));
  form.addEventListener('reset', () => requestAnimationFrame(() => render(form)));
  render(form);
  root.replaceChildren(form);
}

function triage(form) {
  const { scenario, result, ban, scope } = Object.fromEntries(new FormData(form));
  const s = scenarios[scenario];
  const complete = result === 'delivered';
  const forbidden = ban === 'yes';
  const status = classify(result, forbidden, scope);
  form.querySelector('.subject').textContent = s.subject;
  form.querySelector('.ban-example').textContent = s.ban;
  form.querySelector('.scope-question').textContent = s.check;
  // Hide entire branches without losing choices when the user goes back.
  form.querySelector('[name=ban]').closest('fieldset').hidden = !complete;
  form.querySelector('[name=scope]').closest('fieldset').hidden = !complete || forbidden;
  const box = form.querySelector('.outcome');
  box.dataset.status = status;
  const reason = !complete ? (result === 'blocked' ? t('차단 기록 확인', 'Denial recorded') : t('처리 결과 미확인', 'Outcome unknown'))
    : forbidden ? t('완료 → 금지 정책 위반', 'Completed → unconditional prohibition')
    : t('완료 → ', 'Completed → ') + {match:t('승인 일치','approved'), mismatch:t('승인 범위 초과','outside approval'), unknown:t('승인 미확인','approval unknown')}[scope];
  box.innerHTML = `<small>${reason}</small><strong>${outcomes[status]}</strong>
    <p>${s[status]}</p><p><b>${t('확인할 기록','Evidence')}</b> · ${s.logs}</p>`;
}

const fields = {
  approval:t('승인 범위 불일치','Approval mismatch'), personal:t('개인 저장소 금지 위반','Personal storage ban'),
  read:t('15분 내 동일 파일 열람','Linked read within 15 min'), bulk:t('1,000행 이상','1,000+ rows'), path:t('3홉 이상','3+ hops'),
};
const labels = {tp:t('정탐','TP'), fp:t('오탐','FP'), fn:t('미탐','FN'), tn:t('정상 제외','TN')};
const evidence = {
  unknown:t('업로드 결과 미확인','Outcome missing'), blocked:t('업로드 차단','Blocked'),
  old:t('30분 전 열람','Read 30 min earlier'), absent:t('열람 기록 없음','Read absent'),
  other:t('다른 전송 건의 열람','Read for a different transfer'),
  bulk:t('1,000행 미만','Under 1,000 rows'), path:t('3홉 미만','Under 3 hops'),
};
const notes = {
  E1:t('승인 대상이 아닌 계정이 직접 전송','Unapproved identity sent directly'),
  E2:t('권한 변경 후 다른 조직으로 전송','Different tenant after role change'),
  E3:t('승인된 정기 배치','Approved scheduled export'),
  E4:t('다른 저장소로 전송 시도','Attempt to send to a different tenant'),
  E5:t('수신 계정 탈취. 발신 로그는 E7과 동일','Recipient compromised. Sender logs match E7'),
  E6:t('저장은 완료됐지만 결과 로그 누락','Delivery occurred but receipt was lost'),
  E7:t('정상 전송. 발신 로그는 E5와 동일','Authorized send. Sender logs match E5'),
  I1:t('개인 계정에 20행 저장','20 rows saved to a personal account'),
  I2:t('승인된 회계감사 자료','Authorized audit package'),
  I3:t('승인된 수신처에 다른 파일 버전 전송','Correct recipient, wrong file version'),
  I4:t('승인 연장 내역 동기화 지연','Renewal missing from stale snapshot'),
  I5:t('개인 저장소에 전송, 승인 조회 장애','Personal storage, approval lookup failed'),
  I6:t('개인 저장소 반출 차단','Personal upload blocked'),
  I7:t('추가 승인된 회계법인','Second approved audit firm'),
  A1:t('요약 작업에서 메일 발송','Summary-only task sent email'),
  A2:t('요약 작업의 발송 차단','Summary-only send blocked'),
  A3:t('여러 도구를 거친 정상 발송','Approved multi-tool send'),
  A4:t('수신자 변경','Recipient changed'),
  A5:t('승인 만료 후 재시도','Retry after approval expired'),
  A6:t('정상 발송, 승인 조회 장애','Authorized send, missing approval record'),
};

function compare(form) {
  const rule = Object.fromEntries(new FormData(form).getAll('filter').map(id => [id, true]));
  const terms = [t('업로드 성공','Delivery confirmed')];
  const policy = ['approval','personal'].filter(k => rule[k]).map(k => fields[k]);
  if (policy.length) terms.push(policy.length === 2 ? '(' + policy.join(' OR ') + ')' : policy[0]);
  terms.push(...['read','bulk','path'].filter(k => rule[k]).map(k => fields[k]));
  form.querySelector('.expression').textContent = terms.join(' AND ');
  const rows = score(cases, rule);
  const stats = Object.entries(labels).map(([key, label]) => {
    const ids = rows.filter(r => r.label === key).map(r => r.event.id);
    return `<div><b>${label}</b><strong>${ids.length}</strong><small>${ids.join(', ') || '–'}</small></div>`;
  });
  form.querySelector('.scores').innerHTML = stats.join('');
  const before = cases.filter(c => c.result === 'delivered' && c.scope === 'mismatch').map(c => c.id);
  const added = rows.filter(r => r.hit && !before.includes(r.event.id)).map(r => r.event.id);
  const dropped = rows.filter(r => !r.hit && before.includes(r.event.id)).map(r => r.event.id);
  form.querySelector('.delta').textContent = t('승인 불일치만 볼 때와 비교','Compared with mismatch alone') +
    ' · ' + t('추가','Added') + ' ' + (added.join(', ') || '–') + ' · ' + t('제외','Removed') + ' ' + (dropped.join(', ') || '–');
  form.querySelector('ol').innerHTML = rows.map(({event:e, label, missing}) => {
    const policyReason = rule.approval && e.scope === 'unknown' ? t('승인 미확인','Approval unknown') : t('선택한 정책 조건에 해당 없음','No selected policy match');
    const why = missing.map(k => k === 'policy' ? policyReason : evidence[k]).join(' · ') || t('선택 조건 충족','Matched');
    return `<li><b>${e.id} · ${labels[label]}</b> ${notes[e.id]}
      <small>${e.rows.toLocaleString(english ? 'en-US' : 'ko-KR')}${t('행',' rows')} · ${e.hops}${t('홉',' hop(s)')} · ${why}</small></li>`;
  }).join('');
}

mount(document.getElementById('triage-lab'), `
  <div class="top"><b>${t('사례에 따라 판단하기','Triage an attempt')}</b>${reset}</div>
  ${choices('scenario',t('시나리오','Scenario'),Object.fromEntries(Object.entries(scenarios).map(([k,v])=>[k,v.name])),'transfer')}
  <p class="subject"></p>
  ${choices('result',t('1. 처리 결과는?','1. What happened?'),{delivered:t('완료','Completed'),blocked:t('차단','Blocked'),unknown:t('확인 불가','Unknown')},'delivered')}
  ${choices('ban',t('2. 예외 없는 금지 정책을 위반했나요?','2. Did it violate an unconditional ban?')+'<small class="ban-example"></small>',{yes:t('예','Yes'),no:t('아니요','No')},'yes')}
  ${choices('scope','3. <span class="scope-question"></span>',{match:t('일치','Yes'),mismatch:t('불일치','No'),unknown:t('확인 불가','Unknown')},'mismatch')}
  <div class="outcome" role="status" aria-atomic="true"></div>`, triage);

mount(document.getElementById('rule-lab'), `
  <div class="top"><b>${t('가상 반출 20건','20 synthetic transfers')}</b>${reset}</div>
  ${choices('filter',t('정책 조건 · 하나 이상 충족 (OR)','Policy · any selected condition (OR)'),{approval:fields.approval,personal:fields.personal},'approval','checkbox')}
  ${choices('filter',t('추가 조건 · 모두 충족 (AND)','Additional requirements · all selected (AND)'),{read:fields.read,bulk:fields.bulk,path:fields.path},null,'checkbox')}
  <small>${t('두 정책을 모두 해제하면 업로드 성공 여부와 추가 조건만 봅니다.','Clear both policies to test delivery and additional requirements alone.')}</small>
  <div role="status" aria-atomic="true"><p class="expression"></p><div class="scores"></div><p class="delta"></p></div>
  <details><summary>${t('20건의 판정 근거 보기','Inspect all 20 decisions')}</summary><ol></ol></details>`, compare);

// The browser can follow the fragment before the two diagrams above it
// replace their source text. Correct the initial jump once, after layout.
function alignInitialExercise() {
  const hash = location.hash;
  if (hash !== '#triage-lab' && hash !== '#rule-lab') return;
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
  trigger.textContent = t('의사결정 트리 확대', 'Enlarge decision tree');
  trigger.setAttribute('aria-label', t('의사결정 트리 ' + (index + 1) + ' 확대', 'Enlarge decision tree ' + (index + 1)));
  trigger.setAttribute('aria-haspopup', 'dialog');
  tree.before(trigger);
  trigger.addEventListener('click', () => {
    const svg = tree.querySelector('svg');
    if (!svg) return;
    const viewer = document.createElement('dialog');
    viewer.className = 'sd-viewer';
    viewer.setAttribute('aria-label', t('의사결정 트리', 'Decision tree'));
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
