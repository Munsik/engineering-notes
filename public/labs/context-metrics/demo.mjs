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
  $('takeaway').href = $('back').href + '#key-takeaway';
  put('takeaway','See the key takeaway');
}
document.title = t('RAG 검색 지표 실습','RAG ranking lab') + ' | Engineering Notes';
put('title',t('운영 DB에서 데이터 좀 조회해야 합니다',
  'I need to look up some data in the production database.'));
put('intro',t('이 질문에는 접속 경로와 기본 승인 시간을 모두 안내하기로 했습니다. 상위 K개를 채점하고 초록색으로 표시한 절만 모델에 보낸다고 가정합니다. 화살표로 순서를 바꿔 보세요.',
  'The rubric requires both the access method and the default duration. We score the top K results. Green rows show the simulated model input. Use the arrows to change the order.'));
put('budget',t('모델 입력에 넣을 절 수','Sections in input'));
put('foot',t('06편의 운영 DB 질문(s23)을 Elasticsearch 9.6.0에서 검색한 순위입니다. 4개 절은 모두 같은 매뉴얼에 속합니다. 모델 입력은 앞에서부터 선택한 원문으로 가정합니다. 새 검색이나 LLM 호출은 없습니다.',
  'Recorded rankings for question s23 from note 06 on Elasticsearch 9.6.0. All four sections belong to one manual. The simulation takes whole sections in rank order, starting at the top. No live retrieval or LLM call.'));
put('rubric', t('평점 기준','Judgments'));
$('mode').options[0].textContent = t('원래 평점 · 0 / 1','Original grades · 0 / 1');
$('mode').options[1].textContent = t('등급 연습 · 0 / 2 / 3','Practice · 0 / 2 / 3');
const names = ['',t('접근 방식 · DBGate','Access via DBGate'),t('신청 방법 · 기본 4시간','Request access · 4 hours by default'),t('접속 오류 코드','Error codes'),t('조회 결과 반출','Export results')];
const labels = t(['실측 · RRF','실측 · reranking','연습 · 접근 먼저','연습 · 시간 먼저'],
  ['Measured · RRF','Measured · Rerank','Practice · Access first','Practice · Duration first']);
let order = [...presets[0]];
labels.forEach((label,i) => {
  const b = document.createElement('button');
  b.textContent = label;
  b.onclick = () => {order = [...presets[i]]; $('mode').value = i<2 ? 'binary' : 'graded'; $('cut').value = $('limit').value = '3'; draw();};
  $('examples').append(b);
});
let prediction = null;
put('question',t('이대로 보내면 필수 사실 두 가지 중 몇 가지가 모델 입력에 남을까요? 예상한 개수를 선택해 결과를 확인하세요.',
  'How many of the two required facts will reach the model? Choose a count to check your prediction.'));
put('reset',t('처음부터 다시 하기','Reset exercise'));
for (let count = 0; count <= 2; count++) {
  const choice = document.createElement('button');
  choice.textContent = count + ' / 2';
  choice.onclick = () => {
    prediction = count;
    draw();
    $('verdict').focus();
  };
  $('choices').append(choice);
}
$('reset').onclick = () => {
  prediction = null;
  $('examples').firstElementChild.click();
  $('examples').firstElementChild.focus();
};
function draw() {
  const k = Number($('cut').value);
  const n = Math.min(k,Number($('limit').value));
  $('limit').value = String(n);
  for (const o of $('limit').options) o.disabled = Number(o.value) > k;
  const binary = $('mode').value === 'binary';
  [...$('examples').children].forEach((b,i) =>
    b.setAttribute('aria-pressed',String(order.join('')===presets[i] && binary===(i<2))));
  const rubric = binary ? {'1':1,'2':1,'3':0,'4':0} : grades;
  const recorded = presets.slice(0,2).includes(order.join(''));
  put('origin',recorded && binary ? t('저장된 순위와 원래 라벨로 계산합니다.','Using recorded ranks and original labels.') :
    t('순서 또는 평점을 바꿔 본 연습입니다.','Practice with a different order or grades.'));
  const reveal = prediction !== null;
  $('predict').hidden = reveal;
  $('result').hidden = !reveal;
  $('takeaway').parentElement.hidden = !reveal;
  $('verdict').textContent = '';
  const result = score(order, rubric, k, binary ? 1 : 2);
  $('cards').replaceChildren();
  order.forEach((id,i) => {
    const row = document.createElement('li');
    row.className = i<n ? 'sent' : i>=k ? 'out' : '';
    const status = i<n ? t('전달','Sent') : i>=k ? t('평가 밖','Outside K') : t('검색만','Retrieved only');
    const part = prediction!==null && i<k ? ' · DCG + '+result.contributions[i].value.toFixed(3) : '';
    row.innerHTML = '<b>'+(i+1)+'</b><div>#'+id+' '+names[id]+'<small>'+status+' · '+t('평점 ','Grade ')+rubric[id]+part+'</small></div>';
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
  if (!reveal) {
    put('calc','');
    put('feedback','');
    return;
  }
  for(const name of ['Hit','RR','Precision','Recall','AP','nDCG']) {
    const v = result[name.toLowerCase()];
    const item = document.createElement('div');
    item.innerHTML = '<small>'+name+'@'+k+'</small><b>'+v.toFixed(3)+'</b><meter aria-label="'+name+'" value="'+v+'"></meter>';
    $('metrics').append(item);
  }
  put('calc','nDCG = DCG / IDCG = '+result.dcg.toFixed(3)+' / '+result.ideal.toFixed(3)+' = '+result.ndcg.toFixed(3));
  const missing = ['1','2'].filter(id => !order.slice(0,n).includes(id));
  if (prediction !== 'explore') {
    put('verdict',t('예상 '+prediction+'/2 · 입력에서 확인한 사실 '+(2-missing.length)+'/2',
      'Predicted '+prediction+'/2 · Observed in the input '+(2-missing.length)+'/2'));
    prediction = 'explore';
  }
  const reason = missing.map(id => '#'+id+(order.indexOf(id)<k ? t(' 절은 채점 범위에 있지만 입력에서 빠졌습니다.',' was scored but left out of the input.') : t(' 절은 상위 K개 밖입니다.',' is outside K.'))).join(' ');
  put('feedback',t('입력에 포함된 필수 사실 ','Required facts in the input ')+(2-missing.length)+'/2. '+
    (reason ? reason + t(' 빠진 절을 포함하도록 순위나 입력 범위를 조정한 뒤 다시 확인하세요.',
      ' Adjust the ranking or input limit to include the missing evidence, then check again.') : t('접속 경로와 기본 승인 시간이 모두 들어 있습니다. 답변의 정확성은 별도로 확인하세요.',
      'Both facts are in the input. Check the answer separately.')));
}
$('mode').onchange = $('cut').onchange = $('limit').onchange = draw;
draw();

put('rules',t('채점 기준과 점수 읽는 법','Scoring and interpretation'));
for (const [name,ko,english] of [
  ['Hit','정답을 하나라도 찾으면 1, 모두 놓치면 0입니다. 두 번째 근거는 보지 않습니다.',
    'Score 1 if any relevant section appears within K, otherwise 0. A second hit earns no extra credit.'],
  ['RR','첫 정답 순위의 역수입니다. 1위면 1, 3위면 1/3, 없으면 0입니다. 여러 질문의 평균이 MRR입니다.',
    'Reciprocal rank of the first hit. First earns 1, third earns 1/3, a miss earns 0. Mean RR is MRR.'],
  ['Precision','찾은 정답 수를 K로 나눕니다. 정답이 두 개이면 Precision@3은 최대 2/3입니다.',
    'Divide relevant hits by K. Only two sections are relevant, so Precision@3 can reach at most 2/3.'],
  ['Recall','찾은 정답 수를 전체 정답 수인 2로 나눕니다. 0.5면 하나를 놓쳤습니다.',
    'Divide the number of relevant sections found by two, the number we need. At 0.5 we missed one.'],
  ['AP','정답이 나온 순위마다 그 지점의 정밀도를 합해 2로 나눕니다. 첫 정답 뒤의 누락도 감점됩니다. 질문별 평균이 MAP입니다.',
    'Sum precision at relevant ranks and divide by two. Missing later results costs points. Mean AP is MAP.'],
  ['nDCG','원래 채점표에서는 관련 절마다 1점입니다. 등급 연습에서는 평점 3은 7점, 2는 3점을 받고 뒤에 나오면 깎입니다. 합을 이상적인 순위의 점수로 나눕니다. 1이어도 전달한 절은 따로 확인하세요.',
    'Each relevant section starts with 1 point under the original grades. Practice grades 3 and 2 start with 7 and 3 points. Discount by rank, add the points and divide by the best possible sum. Check the input separately.']
]) {
  const term = document.createElement('dt');
  term.textContent = name;
  const explanation = document.createElement('dd');
  explanation.textContent = t(ko,english);
  $('glossary').append(term,explanation);
}
