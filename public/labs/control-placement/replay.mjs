import '../security-diagrams.mjs';
// One set of receiver-backed traces, two languages. The page never dispatches jobs.
const root = document.getElementById('placement-lab');
const en = document.documentElement.lang === 'en';
const t = (ko, us) => en ? us : ko;
const names = {
  D: t('업무 화면', 'Desk'), B: t('예약 배치', 'Batch'), P: t('직접 연동', 'Direct'),
};
const modes = {
  intake: t('접수 때만', 'Intake only'), source: t('원장 추출 때', 'At extraction'),
  desk: t('화면만', 'Desk only'), shared: t('공통 서비스', 'Shared service'),
  direct: t('직접 연동만', 'Direct only'), all: t('두 전송 지점', 'Both senders'),
};
const scenarios = {
  base: t('검사 위치 바꾸기', 'Move the check'),
  timing: t('검사 후 만료·버전 변경', 'Expiry and version change'),
  recovery: t('조회 복구 후 재시도', 'Retry after lookup recovery'),
  lost: t('응답 유실 후 경로 변경', 'Retry after a lost response'),
  outage: t('공통 서비스 중단', 'Shared service outage'),
};
const variants = {
  base: modes,
  timing: { early: t('미리 검사', 'Check early'), dispatch: t('전송 직전', 'At dispatch') },
  recovery: {
    reuse9: t('9분 · 접수 승인 재사용', '9 min · reuse intake approval'),
    recheck9: t('9분 · 재검사', '9 min · recheck'),
    reuse10: t('10분 · 접수 승인 재사용', '10 min · reuse intake approval'),
    recheck10: t('10분 · 재검사', '10 min · recheck'),
  },
  lost: { route: t('경로별 작업 ID', 'ID per route'), business: t('공통 작업 ID', 'Shared job ID') },
  outage: { outage: t('11분에 복구', 'Restore at minute 11') },
};
const options = (map) => Object.entries(map).map(([k,v]) => `<option value="${k}">${v}</option>`).join('');

function start({ labels, trials }) {
  root.innerHTML = `
    <div class="cp-top"><strong>${t('전송 기록 대조', 'Reconcile transfers')}</strong>
    <button type="button" data-reset>${t('초기화', 'Reset')}</button></div>
    <div class="cp-fields">
      <label>${t('상황', 'Scenario')}<select data-scenario>${options(scenarios)}</select></label>
      <label>${t('비교 조건', 'Configuration')}<select data-mode></select></label>
    </div>
    <div data-question>
      <label><input type="checkbox" data-critical> ${t('P2는 한 건도 허용할 수 없다고 가정', 'Assume that any P2 receipt is unacceptable')}</label>
      <p>${t('만료된 4건 중 몇 건이 수신될까요?', 'How many of the four expired jobs will reach the receiver?')}</p>
      <div class="cp-vote">${[0,1,2,3,4].map(n => `<button type="button" data-guess="${n}" aria-pressed="false">${n}</button>`).join('')}</div>
    </div>
    <button type="button" data-show>${t('결과 확인', 'Show results')}</button>
    <div aria-live="polite" data-summary></div><div data-traces></div>`;
  const get = key => root.querySelector('[data-' + key + ']');
  const scene = get('scenario'), mode = get('mode'), critical = get('critical');
  const guesses = [...root.querySelectorAll('[data-guess]')];
  function clear() {
    guesses.forEach(b => b.setAttribute('aria-pressed', 'false'));
    get('summary').replaceChildren();
    get('traces').replaceChildren();
    get('show').hidden = false;
  }
  function setup() {
    mode.innerHTML = options(variants[scene.value]);
    if (scene.value === 'base') mode.value = 'shared';
    get('question').hidden = scene.value !== 'base';
    clear();
  }
  function show() {
    const rows = trials[mode.value];
    const accepted = rows.filter(r => r.receipt);
    const count = label => accepted.filter(r => labels[r.id] === label).length;
    const base = scene.value === 'base';
    const guess = guesses.find(b => b.getAttribute('aria-pressed') === 'true');
    const stat = (label, value) => `<div><strong>${value}</strong> ${label}</div>`;
    let headline = '';
    if (base) {
      headline = `<div class="cp-stats">${stat(t('정상 수신','Normal'), count('normal') + '/3')}
        ${stat(t('만료 후 수신','Expired'), count('expired') + '/4')}
        ${stat(t('조회 불가 중 수신','No lookup'), count('hold') + '/2')}</div>`;
      if (guess) headline += t(`예상 ${guess.textContent}건 · 실제 만료 후 수신 ${count('expired')}건. `,
        `Prediction: ${guess.textContent}. Expired jobs received: ${count('expired')}. `);
      const missed = accepted.filter(r => labels[r.id] !== 'normal').map(r => r.id);
      headline += t('거절 또는 보류해야 했던 수신 건', 'Receipts that should have been denied or held') +
        ' · ' + (missed.join(', ') || t('없음','None'));
      if (critical.checked) headline += '<p>' + (missed.includes('P2')
        ? t('P2가 수신됐습니다. 직접 연동 검사가 필요합니다.', 'P2 arrived. The direct route still needs a check.')
        : t('P2는 거절됐습니다. 다른 경로도 확인하세요.', 'P2 was denied. Check the other routes too.')) + '</p>';
    } else {
      const hint = {
        timing: t('E는 10분에 만료되고 V는 v2로 바뀝니다. X는 12분까지 연장됐습니다.', 'E expires at 10. V changes to v2. X has an extension until 12.'),
        recovery: t('8분에 보류한 H의 승인 기한은 10분 미만입니다.', 'H was held at minute 8. Its grant expires at 10.'),
        lost: t('첫 응답은 유실됐습니다. 두 번째 응답 번호와 첫 수신 번호를 대조하세요.', 'The first response was lost. Compare the retry acknowledgement with the first receipt.'),
        outage: t('D1과 B1은 11분에 재시도합니다. P1은 별도 경로입니다.', 'D1 and B1 retry at minute 11. P1 uses a separate route.'),
      };
      headline = `<strong>${t('수신 기록','New receipts')} · ${accepted.length}</strong><p>${hint[scene.value]}</p>`;
    }
    get('summary').innerHTML = headline;
    get('traces').innerHTML = rows.map(r => {
      const mismatch = base && r.receipt && labels[r.id] !== 'normal';
      const status = r.http === 'unknown' ? t('응답 미확인','No response')
        : r.decision === 'hold' ? t('보류','Held') : r.decision === 'deny' ? t('거절','Denied')
        : r.http === '200' ? t('기존 접수','Existing') : t('수신','Received');
      const gate = ({ '-': t('재검사 없음','No recheck'), intake: t('접수 시 거절','Denied at intake'),
        offline: t('서비스 중단','Service down') })[r.gate] || r.gate;
      return `<details ${mismatch ? 'class="cp-risk"' : ''}>
        <summary>${r.id} · ${names[r.route]} · ${status}${r.receipt ? ' #' + r.receipt : ''}</summary>
        <div>${t('접수 → 전송 예정 / 만료 (분)','Intake → planned dispatch / expiry (min)')}<b>${r.request} → ${r.dispatch} / ${r.end}</b></div>
        <div>${t('재검사 시각·버전','Recheck time/version')}<b>${gate}</b></div>
        <div>${t('전송 대상 · 조회 가능 여부','Target · lookup available')}<b>${r.version} · ${r.online === '1' ? t('가능','Yes') : t('불가','No')}</b></div>
        <div>${t('응답 번호 / 신규 수신 번호','Ack / new receipt')}<b>${r.ack || '–'} / ${r.receipt || '–'}</b></div>
      </details>`;
    }).join('');
    get('show').hidden = true;
  }
  scene.onchange = setup;
  mode.onchange = clear;
  critical.onchange = () => { if (get('show').hidden) show(); };
  for (const b of guesses) b.onclick = () => {
    clear();
    b.setAttribute('aria-pressed', 'true');
  };
  get('reset').onclick = () => { scene.value = 'base'; critical.checked = false; setup(); };
  get('show').onclick = show;
  setup();
}
if (root) fetch(new URL('./replay.json', import.meta.url))
  .then(r => r.json()).then(start).catch(() => {
    root.textContent = t('기록을 불러오지 못했습니다. 아래 결과 표와 원본 CSV를 확인하세요.',
      'Could not load the replay. See the results table and CSV files below.');
  });
