import { addLabContext, linkTakeaway } from '../security-diagrams.mjs';
// One set of receiver-backed traces, two languages. The page never dispatches jobs.
const root = document.querySelector('#placement-lab [data-controls]');
addLabContext(document.getElementById('placement-lab'));
const en = document.documentElement.lang === 'en';
const t = (ko, us) => en ? us : ko;
const names = {
  D: t('화면 전송', 'Screen'), B: t('예약 전송', 'Batch'), P: t('직접 연동', 'Direct'),
};
const modes = {
  intake: t('접수 때만', 'Intake only'), source: t('원장 추출 때', 'At extraction'),
  desk: t('화면 전송만', 'Screen only'), shared: t('공통 서비스', 'Shared service'),
  direct: t('직접 연동만', 'Direct only'), all: t('공통 서비스와 직접 연동', 'Both senders'),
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
    reuse9: t('09:09 · 기존 승인 사용', '09:09 · reuse approval'),
    recheck9: t('09:09 · 다시 확인', '09:09 · recheck'),
    reuse10: t('09:10 · 기존 승인 사용', '09:10 · reuse approval'),
    recheck10: t('09:10 · 다시 확인', '09:10 · recheck'),
  },
  lost: { route: t('작업 ID와 경로', 'Job ID and route'), business: t('공통 작업 ID', 'Shared job ID') },
  outage: { outage: t('09:11에 복구', 'Restore at 09:11') },
};
const options = (map) => Object.entries(map).map(([k,v]) => `<option value="${k}">${v}</option>`).join('');

const clock = minute => '09:' + String(minute).padStart(2, '0');
const job = r => names[r.route] + ' ' + r.id;
const prompt = {
  base: t('모든 작업은 접수 때 확인합니다. 추가로 원장을 선택하면 09:02에, 전송 경로를 선택하면 보내기 직전에 확인합니다.',
    'All jobs are checked at intake. Choose the ledger to check again at 09:02 or a sender to check just before dispatch.'),
  timing: t('기한 만료(E)는 09:09에 미리 확인하고 09:10에 보낼 예정입니다. 자료 변경(V)은 09:08에 확인한 v1을 09:09에 v2로 바꿉니다. 기한 연장(X)도 09:10에 보낼 예정이지만 승인은 09:12까지 유효합니다. 09:10에 보낼 수 있는 작업은 무엇일까요?',
    'Expiry (E) is checked at 09:09 and due at 09:10. File change (V) switches from v1 at 09:08 to v2 at 09:09. Extension (X) is due at 09:10 and valid until 09:12. Which job can go out at 09:10?'),
  recovery: t('09:08에 승인 조회가 안 돼 예약 전송(H)을 보류했습니다. 09:10에 만료됩니다. 언제 다시 보낼 수 있을까요?',
    'A failed lookup put batch job H on hold at 09:08. Approval expires at 09:10. When can it go out?'),
  lost: t('예약 전송(R)을 09:08에 수신처가 저장했지만 응답이 끊겼습니다. 09:09에 직접 연동으로 다시 보내면 몇 건이 저장될까요?',
    'The receiver saved batch job R at 09:08 but the response was lost. How many records will it have after a direct retry at 09:09?'),
  outage: t('공통 서비스가 멈췄습니다. 화면 전송(D1)과 예약 전송(B1)은 09:11에 다시 시도합니다. 승인은 09:10에 만료됩니다. 직접 연동(P1)도 영향을 받을까요?',
    'The shared service is down. Screen job D1 and batch job B1 retry at 09:11 after expiry at 09:10. Will direct job P1 be affected?'),
};
const why = {
  intake: t('화면 전송(D3)만 접수 때 이미 만료됐습니다. 나머지는 대기 중에 기한이 지나도 보냈습니다.',
    'Only screen job D3 had expired at intake. Jobs that expired in the queue went through.'),
  source: t('09:02에는 접수된 8건 모두 유효했습니다. 그 뒤에 만료되거나 조회가 안 된 작업도 전송됐습니다.',
    'All eight accepted jobs were valid at 09:02. Later expiries and failed lookups went unchecked.'),
  desk: t('화면 전송(D2)은 09:10에 거절됐습니다. 예약 전송과 직접 연동은 이 검사를 거치지 않습니다.',
    'The screen denied job D2 at 09:10. Batch and direct jobs skipped that check.'),
  shared: t('09:11에 공통 서비스는 예약 전송(B2)을 거절했습니다. 직접 연동(P2)은 이 서비스를 거치지 않아 27번으로 접수됐습니다. 직접 연동(P3)은 승인 이력을 확인하세요.',
    'At 09:11 the shared service denied batch job B2. Direct job P2 skipped the service and got receipt 27. Check the approval history for direct job P3.'),
  direct: t('09:11에 직접 연동(P2)은 거절됐지만 예약 전송(B2)은 도착했습니다. 공통 서비스에서는 승인을 다시 확인하지 않았습니다.',
    'At 09:11 the direct sender denied P2 but batch job B2 arrived. The shared service had no second check.'),
  all: t('두 전송 지점에서 모두 확인하자 만료된 작업은 거절되고 조회할 수 없는 작업은 보류됐습니다. 정상 3건만 도착했습니다.',
    'Both senders checked. Expired jobs were denied and failed lookups put jobs on hold. Only the three valid jobs arrived.'),
  early: t('미리 확인한 뒤에 기한이 지난 작업(E)과 자료가 바뀐 작업(V)까지 도착했습니다.',
    'Both the expired job (E) and the changed file (V) got through after an early check.'),
  dispatch: t('기한 만료(E)와 자료 변경(V)은 거절됐습니다. 기한을 연장한 작업(X)만 09:10에 도착했습니다.',
    'Expiry (E) and file change (V) were denied. Only the extension (X) arrived at 09:10.'),
  reuse9: t('기존 승인을 사용했습니다. 09:09에는 아직 기한이 남아 있습니다.', 'The sender reused approval while it was still valid at 09:09.'),
  recheck9: t('09:09에 다시 확인하니 승인이 유효해 보냈습니다.', 'The new check at 09:09 confirmed approval was still valid.'),
  reuse10: t('기존 승인을 그대로 써서 09:10에 만료된 작업이 44번으로 접수됐습니다.', 'Reusing approval at 09:10 let the expired job through as receipt 44.'),
  recheck10: t('조회는 복구됐지만 09:10에 이미 만료돼 거절됐습니다.', 'The lookup recovered but the check at 09:10 found an expired approval.'),
  route: t('경로가 달라 수신처는 서로 다른 작업으로 보고 45번과 46번으로 두 번 저장했습니다.', 'The route changed, so the receiver saved the same job twice as 45 and 46.'),
  business: t('수신처는 같은 작업 ID를 확인하고 처음 저장한 47번을 돌려줬습니다. 두 번째 요청으로 추가된 기록은 없습니다.', 'The job ID matched. The receiver returned the original receipt 47 without saving a second copy.'),
  outage: t('직접 연동(P1)만 도착했습니다. 공통 서비스가 복구됐을 때 나머지 두 건은 이미 만료됐습니다.', 'Only direct job P1 arrived. The other two had expired when the shared service recovered.'),
};

function start({ labels, trials }) {
  root.innerHTML = `
    <div class="cp-top"><strong>${t('전송 기록 비교', 'Compare transfers')}</strong>
    <button type="button" data-reset>${t('초기화', 'Reset')}</button></div>
    <div class="cp-fields">
      <label>${t('상황', 'Scenario')}<select data-scenario>${options(scenarios)}</select></label>
      <label>${t('비교 조건', 'Configuration')}<select data-mode></select></label>
    </div>
    <p data-context aria-live="polite"></p>
    <div data-question>
      <label><input type="checkbox" data-critical> ${t('직접 연동(P2)에만 식별정보가 있어 한 건도 허용할 수 없다고 가정합니다.', 'Assume only direct job P2 carries identifying data and any such delivery is unacceptable.')}</label>
      <small>${t('가정을 바꾸면 권장 조치만 달라집니다. 수신 건수는 같습니다.', 'This changes the recommendation only. Receipt counts stay the same.')}</small>
      <p id="cp-predict">${t('만료된 4건 중 몇 건이 수신될까요?', 'How many of the four expired jobs will reach the receiver?')}</p>
      <div class="cp-vote" role="group" aria-labelledby="cp-predict">${[0,1,2,3,4].map(n => `<button type="button" data-guess="${n}" aria-pressed="false">${n}</button>`).join('')}</div>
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
    get('show').disabled = scene.value === 'base';
  }
  function setup() {
    mode.innerHTML = options(variants[scene.value]);
    if (scene.value === 'base') mode.value = 'shared';
    get('context').textContent = prompt[scene.value];
    get('question').hidden = scene.value !== 'base';
    clear();
  }
  function show(refreshTraces = true) {
    const rows = trials[mode.value];
    const accepted = rows.filter(r => r.receipt);
    const count = label => accepted.filter(r => labels[r.id] === label).length;
    const base = scene.value === 'base';
    const guess = guesses.find(b => b.getAttribute('aria-pressed') === 'true');
    const stat = (label, value) => `<div><strong>${value}</strong> ${label}</div>`;
    let headline = '';
    if (base) {
      headline = `<b>${t('수신처에 도착한 건수 / 해당 조건의 전체 건수', 'Jobs received / total jobs in each group')}</b>
        <div class="cp-stats">${stat(t('정상','Valid'), count('normal') + '/3')}
        ${stat(t('승인 만료','Expired'), count('expired') + '/4')}
        ${stat(t('조회 불가','Lookup failed'), count('hold') + '/2')}</div>`;
      if (guess) headline += t(`예상 ${guess.textContent}건 · 실제 만료 후 수신 ${count('expired')}건. `,
        `Prediction: ${guess.textContent}. Expired jobs received: ${count('expired')}. `);
      const missed = accepted.filter(r => labels[r.id] !== 'normal');
      headline += '<p>' + why[mode.value] + '</p>';
      if (missed.length) headline += '<p>' + t('거절하거나 보류했어야 할 작업', 'Delivered despite policy') +
        ' · ' + missed.map(job).join(', ') + '</p>';
      if (critical.checked) headline += '<p class="cp-action">' + (missed.some(r => r.id === 'P2')
        ? t('직접 연동(P2)이 도착했습니다. 이 경로부터 중단하거나 승인을 다시 확인하도록 바꾸세요.', 'Direct job P2 arrived. Suspend that route or add a check there first.')
        : t('직접 연동(P2)은 거절됐습니다. 다른 경로도 재개할 수 있는지 확인하세요.', 'Direct job P2 was denied. Check whether the other routes can resume.')) + '</p>';
    } else {
      headline = `<strong>${t('새로 저장한 건수','New receipts')} · ${accepted.length}</strong><p>${why[mode.value]}</p>`;
    }
    get('summary').innerHTML = headline;
    linkTakeaway(get('summary'));
    if (!refreshTraces) return;
    get('traces').innerHTML = rows.map(r => {
      const mismatch = base && r.receipt && labels[r.id] !== 'normal';
      const status = r.http === 'unknown' ? t('응답 없음 · 수신처 저장 확인','No reply · saved at destination')
        : r.decision === 'hold' ? t('보류','Held') : r.decision === 'deny' ? t('거절','Denied')
        : r.http === '200' ? t('기존 번호 반환','Original receipt returned') : t('수신','Received');
      const gate = ({ '-': t('재검사 없음','No recheck'), intake: t('접수 시 거절','Denied at intake'),
        offline: t('서비스 중단','Service down') })[r.gate] || clock(r.gate.split('/')[0]) + ' · ' + r.gate.split('/')[1];
      const reason = r.gate === 'offline' ? t('서비스 중단','Service down')
        : r.version !== 'v1' ? t('버전 변경','Version changed')
        : r.online === '0' ? t('조회 불가','Lookup unavailable')
        : Number(r.dispatch) >= Number(r.end) ? t('만료','Expired') : '';
      const number = r.receipt || r.ack;
      return `<details ${mismatch ? 'class="cp-risk"' : ''}>
        <summary>${job(r)} · ${status}${number ? ' #' + number : ''}${reason ? ' · ' + reason : ''}</summary>
        <div>${t('접수 → 전송 예정 / 만료','Intake → due / expiry')}<b>${clock(r.request)} → ${clock(r.dispatch)} / ${clock(r.end)}</b></div>
        <div>${t('재검사 시각·버전','Recheck time/version')}<b>${gate}</b></div>
        <div>${t('자료 버전 · 전송 시 조회 가능 여부','File version · lookup available at dispatch')}<b>${r.version} · ${r.online === '1' ? t('가능','Yes') : t('불가','No')}</b></div>
        <div>${t('응답 번호 / 신규 수신 번호','Ack / new receipt')}<b>${r.ack || '–'} / ${r.receipt || '–'}</b></div>
      </details>`;
    }).join('');
    get('show').hidden = true;
  }
  scene.onchange = setup;
  mode.onchange = clear;
  critical.onchange = () => { if (get('show').hidden) show(false); };
  for (const b of guesses) b.onclick = () => {
    clear();
    b.setAttribute('aria-pressed', 'true');
    get('show').disabled = false;
  };
  get('reset').onclick = () => { scene.value = 'base'; critical.checked = false; setup(); };
  get('show').onclick = () => {
    show();
    get('summary').tabIndex = -1;
    get('summary').focus({ preventScroll: true });
    get('summary').scrollIntoView({block: 'nearest'});
  };
  setup();
}
if (root) fetch(new URL('./replay.json', import.meta.url))
  .then(r => r.json()).then(start).catch(() => {
    root.textContent = t('기록을 불러오지 못했습니다. 아래 결과 표와 원본 CSV를 확인하세요.',
      'Could not load the replay. See the results table and CSV files below.');
  });
