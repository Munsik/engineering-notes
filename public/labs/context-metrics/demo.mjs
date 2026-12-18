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
put('foot',t('07편에 기록된 앞 세 절로 시작합니다. #2는 순서를 바꿔 보기 위한 예비 카드입니다. 실제 4위는 알 수 없습니다. 점수는 이 연습의 라벨이며 모델을 호출하지 않습니다.',
  'The first three sections come from note 07. Section #2 is a spare card, not a known fourth hit. Grades are for this exercise. No model is called.'));
const names = ['',t('접근 방식 · DBGate','Access via DBGate'),t('신청 방법 · 기본 4시간','Request access · 4 hours by default'),t('접속 오류 코드','Error codes'),t('조회 결과 반출','Export results')];
const labels = t(['A 기록된 순서','B 접근 방식 먼저','C 두 근거 모두','D 신청 방법 먼저'],
  ['A Recorded','B Access first','C Both facts','D Duration first']);
let order = [...presets[0]];
labels.forEach((label,i) => {
  const b = document.createElement('button');
  b.textContent = label;
  b.onclick = () => {order = [...presets[i]]; $('cut').value = $('limit').value = '3'; draw();};
  $('examples').append(b);
});
function draw() {
  const k = Number($('cut').value);
  const n = Math.min(k,Number($('limit').value));
  $('limit').value = String(n);
  for (const o of $('limit').options) o.disabled = Number(o.value) > k;
  [...$('examples').children].forEach((b,i) => b.setAttribute('aria-pressed',String(order.join('')===presets[i] && k===3 && n===3)));
  const result = score(order, grades, k);
  $('cards').replaceChildren();
  order.forEach((id,i) => {
    const row = document.createElement('li');
    row.className = i<n ? 'sent' : i>=k ? 'out' : '';
    const status = i<n ? t('전달','Sent') : i>=k ? t('평가 밖','Outside K') : t('검색만','Retrieved only');
    const part = result.contributions[i]?.value.toFixed(3) ?? '–';
    row.innerHTML = '<b>'+(i<k ? i+1 : '·')+'</b><div>#'+id+' '+names[id]+'<small>'+status+' · '+t('평점 ','Grade ')+grades[id]+' · DCG + '+part+'</small></div>';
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
  const reason = missing.map(id => '#'+id+(order.indexOf(id)<k ? t('은 검색됐지만 전달되지 않았습니다.',' was retrieved but omitted.') : t('은 상위 K개 밖입니다.',' is outside K.'))).join(' ');
  put('feedback',t('전달한 필수 사실 ','Required facts sent ')+(2-missing.length)+'/2. '+
    (reason || t('접근 방식과 기본 시간을 모두 전달했습니다. 답변의 정확성은 별도로 확인하세요.',
      'Both facts reached the model. Check the answer separately.')));
}
$('cut').onchange = $('limit').onchange = draw;
draw();
