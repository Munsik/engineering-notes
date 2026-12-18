import {score,grades,presets} from './score.mjs';
const en = new URLSearchParams(location.search).get('lang') === 'en';
const t = (ko,english) => en ? english : ko;
const $ = id => document.getElementById(id);
const put = (id,value) => { $(id).textContent = value; };
document.documentElement.lang = t('ko','en');
if (en) {
  $('lang').href = '?lang=ko';
  put('lang','한국어');
  $('back').href = '../../en/search/12-context-metrics/';
}
document.title = t('RAG 검색 지표 실습','RAG ranking lab') + ' | Engineering Notes';
put('title',t('운영 DB에 어떻게 접속하고, 기본 승인은 몇 시간인가요?',
  'How do I access the production DB, and for how long by default?'));
put('intro',t('화살표로 절을 옮겨 보세요. 상위 K개를 채점하고 그중 초록색으로 표시한 절만 모델에 전달합니다.',
  'Move sections with the arrows. Scores use the first K results. Only the green rows reach the model.'));
put('budget',t('모델에 넘길 절 수','Sections sent'));
put('foot',t('06편의 운영 DB 질문(s23)을 Elasticsearch 9.6.0에서 검색한 순위입니다. 4개 절은 모두 같은 매뉴얼에 속합니다. 모델 입력은 앞에서부터 선택한 원문으로 가정합니다. 새 검색이나 LLM 호출은 없습니다.',
  'Recorded rankings for question s23 from note 06 on Elasticsearch 9.6.0. All four sections belong to one manual. Input is simulated by taking a prefix of the results. No live retrieval or LLM call.'));
put('rubric', t('평점 기준','Judgments'));
$('mode').options[0].textContent = t('실측 집계 · 0 / 1','Measured · 0 / 1');
$('mode').options[1].textContent = t('등급 연습 · 0 / 2 / 3','Practice · 0 / 2 / 3');
const names = ['',t('접근 방식 · DBGate','Access via DBGate'),t('신청 방법 · 기본 4시간','Request access · 4 hours by default'),t('접속 오류 코드','Error codes'),t('조회 결과 반출','Export results')];
const labels = t(['실측 · RRF','실측 · 재정렬','연습 · 접근 먼저','연습 · 시간 먼저'],
  ['Measured · RRF','Measured · Rerank','Practice · Access first','Practice · Duration first']);
let order = [...presets[0]];
labels.forEach((label,i) => {
  const b = document.createElement('button');
  b.textContent = label;
  b.onclick = () => {order = [...presets[i]]; $('mode').value = i<2 ? 'binary' : 'graded'; $('cut').value = $('limit').value = '3'; draw();};
  $('examples').append(b);
});
function draw() {
  const k = Number($('cut').value);
  const n = Math.min(k,Number($('limit').value));
  $('limit').value = String(n);
  for (const o of $('limit').options) o.disabled = Number(o.value) > k;
  [...$('examples').children].forEach((b,i) => b.setAttribute('aria-pressed',String(order.join('')===presets[i])));
  const binary = $('mode').value === 'binary';
  const rubric = binary ? {'1':1,'2':1,'3':0,'4':0} : grades;
  const recorded = presets.slice(0,2).includes(order.join(''));
  put('origin',recorded && binary ? t('저장된 순위와 원래 라벨로 계산합니다.','Using recorded ranks and original labels.') :
    t('순서 또는 평점을 바꿔 본 연습입니다.','Practice with a different order or grades.'));
  const result = score(order, rubric, k, binary ? 1 : 2);
  $('cards').replaceChildren();
  order.forEach((id,i) => {
    const row = document.createElement('li');
    row.className = i<n ? 'sent' : i>=k ? 'out' : '';
    const status = i<n ? t('전달','Sent') : i>=k ? t('평가 밖','Outside K') : t('검색만','Retrieved only');
    const part = result.contributions[i]?.value.toFixed(3) ?? '–';
    row.innerHTML = '<b>'+(i<k ? i+1 : '·')+'</b><div>#'+id+' '+names[id]+'<small>'+status+' · '+t('평점 ','Grade ')+rubric[id]+' · DCG + '+part+'</small></div>';
    const controls = document.createElement('div');
    for (const delta of [-1,1]) {
      const to = i + delta;
      const b = document.createElement('button');
      b.textContent = delta<0 ? '↑' : '↓';
      b.setAttribute('aria-label','#'+id+' '+(delta<0?t('위로','up'):t('아래로','down')));
      b.disabled = to<0 || to>=order.length;
      b.onclick = () => {
        [order[i],order[to]] = [order[to],order[i]];
        draw();
        const pair = $('cards').children[to].querySelectorAll('button');
        const next = pair[delta<0 ? 0 : 1];
        (next.disabled ? pair[delta<0 ? 1 : 0] : next).focus();
      };
      controls.append(b);
    }
    row.append(controls);
    $('cards').append(row);
  });
  $('metrics').replaceChildren();
  for(const name of ['Hit','RR','Precision','Recall','AP','nDCG']) {
    const v = result[name.toLowerCase()];
    const item = document.createElement('div');
    item.innerHTML = '<small>'+name+'@'+k+'</small><b>'+v.toFixed(3)+'</b><meter aria-label="'+name+'" value="'+v+'"></meter>';
    $('metrics').append(item);
  }
  put('calc','nDCG = DCG / IDCG = '+result.dcg.toFixed(3)+' / '+result.ideal.toFixed(3)+' = '+result.ndcg.toFixed(3));
  const missing = ['1','2'].filter(id => !order.slice(0,n).includes(id));
  const reason = missing.map(id => '#'+id+(order.indexOf(id)<k ? t(' 절은 검색됐지만 전달되지 않았습니다.',' was retrieved but omitted.') : t(' 절은 상위 K개 밖입니다.',' is outside K.'))).join(' ');
  put('feedback',t('전달한 필수 사실 ','Required facts sent ')+(2-missing.length)+'/2. '+
    (reason || t('접근 방식과 기본 시간을 모두 전달했습니다. 답변의 정확성은 별도로 확인하세요.',
      'Both facts reached the model. Check the answer separately.')));
}
$('mode').onchange = $('cut').onchange = $('limit').onchange = draw;
draw();

put('rules',t('채점 기준과 점수 읽는 법','Scoring and interpretation'));
for (const [name,ko,english] of [
  ['Hit','정답을 하나라도 찾으면 1, 모두 놓치면 0입니다. 두 번째 근거는 보지 않습니다.',
    'One relevant hit earns 1, a miss earns 0. A second fact adds nothing.'],
  ['RR','첫 정답 순위의 역수입니다. 1위면 1, 3위면 1/3, 없으면 0입니다. 여러 질문의 평균이 MRR입니다.',
    'Reciprocal rank of the first hit. First earns 1, third earns 1/3, a miss earns 0. Mean RR is MRR.'],
  ['Precision','찾은 정답 수를 K로 나눕니다. 정답이 두 개이면 Precision@3은 최대 2/3입니다.',
    'Relevant hits divided by K. Two positives cap Precision@3 at 2/3.'],
  ['Recall','찾은 정답 수를 전체 정답 수인 2로 나눕니다. 0.5면 하나를 놓쳤습니다.',
    'Relevant hits divided by the two known positives. A score of 0.5 means one is missing.'],
  ['AP','정답이 나온 순위마다 그 지점의 정밀도를 합해 2로 나눕니다. 첫 정답 뒤의 누락도 감점됩니다. 질문별 평균이 MAP입니다.',
    'Sum precision at relevant ranks and divide by two. Missing later results costs points. Mean AP is MAP.'],
  ['nDCG','실측은 관련 절마다 1점입니다. 등급 연습에서는 평점 3은 7점, 2는 3점을 받고 뒤에 나오면 깎입니다. 합을 이상적인 순위의 점수로 나눕니다. 1이어도 전달한 절은 따로 확인하세요.',
    'Measured positives earn 1. Practice grades 3 and 2 earn 7 and 3 before rank discount. Divide by the ideal sum. Even at 1, check which passages were sent.']
]) {
  const term = document.createElement('dt');
  term.textContent = name;
  const explanation = document.createElement('dd');
  explanation.textContent = t(ko,english);
  $('glossary').append(term,explanation);
}
