import { addLabContext, linkTakeaway } from '../security-diagrams.mjs';
import { criteria } from './criteria.mjs';

// The static tables work without JavaScript. Compare settled observations only.
const lab = document.querySelector('[data-decisions]');
if (lab) {
  addLabContext(lab);
  const en = document.documentElement.lang.startsWith('en');
  const t = (ko, us) => en ? us : ko;
  const rows = [...lab.querySelectorAll('tbody tr')];
  const methods = JSON.parse(lab.dataset.methods);
  const options = JSON.parse(lab.dataset.outcomes);
  const results = JSON.parse(lab.dataset.decisions);
  const keys = Object.keys(results);
  const reasons = JSON.parse(lab.dataset.reasons);
  const states = ['1','0','?'];
  const label = v => options[states.indexOf(v)];
  const name = i => rows[i].cells[0].textContent.trim();
  const host = lab.querySelector('[data-console]');
  const make = (tag, text, parent, cls) => {
    const el = document.createElement(tag);
    el.textContent = text;
    if (cls) el.className = cls;
    parent.append(el);
    return el;
  };
  host.replaceChildren();
  const bar = make('div','',host,'sd-bar');
  const groups = lab.id==='decision-17';
  make('strong',groups?t('시험 5묶음','5 test groups'):
    t('가상 사례 '+keys.length+'건', keys.length+' simulated cases'),bar);
  const reset = make('button',t('초기화','Reset'),bar);
  const fields = make('div','',host,'sd-fields');
  function picker(title,items) {
    const field = make('label',title,fields);
    const select = make('select','',field);
    items.forEach((text,i) => select.add(new Option(text,i)));
    return select;
  }
  const which = picker(t('사례','Case'),rows.map((_,i)=>name(i)));
  const mode = picker(t('적용할 기준','Rule to test'),methods);
  const evidence = make('div','',host,'sd-evidence');
  const hints = criteria[lab.id.slice(-2)];
  const hint = make('p','',host,'sd-hint');
  hint.setAttribute('aria-live','polite');
  const question = make('p', t('판정을 먼저 예상해 보세요. 선택하면 저장된 실습 결과를 확인할 수 있습니다.', 'Predict the rule’s decision, then compare it with the recorded result.'),host);
  const choices = make('div','',host,'sd-buttons');
  choices.setAttribute('role','group');
  choices.setAttribute('aria-label',question.textContent);
  const reveal = make('button',t('결과와 근거 보기','Compare results'),host,'sd-show');
  const panel = make('div','',host,'sd-output');
  panel.setAttribute('aria-live','polite');
  let guess;
  const votes = states.map(v=>{
    const btn=make('button',label(v),choices);
    btn.onclick=()=>{
      guess=v;
      reveal.disabled=false;
      votes.forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
      panel.replaceChildren();
    };
    return btn;
  });
  function change(){
    guess=undefined;
    reveal.disabled=true;
    panel.replaceChildren();
    votes.forEach(b=>b.setAttribute('aria-pressed','false'));
    const cells=rows[which.selectedIndex].cells;
    hint.textContent=hints[mode.selectedIndex][Number(en)];
    evidence.replaceChildren();
    for (const fact of cells[1].textContent.trim().split(' · ')) make('span',fact,evidence);

  }
  which.onchange=mode.onchange=change;
  function start(){
    which.selectedIndex=Number(lab.dataset.start);
    mode.selectedIndex=0;
    change();
  }
  reset.onclick=start;
  reveal.onclick=()=>{
    const i=which.selectedIndex, j=mode.selectedIndex;
    const [answer,...seen]=results[keys[i]];
    panel.replaceChildren();
    const id=lab.id.slice(-2), key=keys[i], observed=seen[j];
    const truth=id==='10'||id==='28', prediction=id==='21';
    let target=label(answer);
    if(id==='17' && answer==='0') target=key==='E'?t('정상 대조군 · 분모 제외','Normal controls · excluded'):t('미탐 1건','One missed violation');
    if(id==='36' && answer==='1') target=t('해당 구간의 기록 일치','Records agree for this interval');
    if(id==='06' && answer==='0') target=t('통제 작동을 입증할 수 없음','Control operation not established');
    if(id==='20' && key==='B') target=t('이미 송금됨 · 회수 가능성 검토','Settled · assess recovery');
    let headline=t('업무 판단','Policy decision')+' · '+target;
    if(truth) {
      const status=observed==='?' ? t('경보 여부 미확인','Alert status unknown') : answer==='1' ? (observed==='1'?t('정탐','True positive'):t('미탐','False negative'))
        : (observed==='1'?t('오탐','False positive'):t('정상 무경보','True negative'));
      headline=(answer==='1'?t('조사로 확인한 위반','Confirmed violation'):t('조사로 확인한 정상 업무','Confirmed legitimate activity'))+' · '+status;
    }
    if(prediction) headline=t('차단이 필요한 전송','Must block')+' · '+
      (observed==='?'?t('차단 여부 미확인','Outcome unknown'):observed==='1'?t('차단 성공','Blocked'):t('차단 실패','Missed block'));
    const title=make('strong',headline,panel,'sd-verdict');
    title.dataset.reference=answer;
    make('p',name(i)+' · '+reasons[key],panel,'sd-reason');
    if(prediction) make('p',t('두 장치를 함께 쓸 때의 예상 동작','Expected with both controls')+' · '+target,panel);
    const result=make('p',t('선택한 기준의 결과','Selected rule output')+' · '+methods[j]+' → '+label(observed),panel,'sd-rule');
    result.dataset.value=observed;
    if (guess) make('p',guess===observed?t('선택한 규칙의 동작을 맞혔습니다.','You predicted the rule’s output correctly.'):
      t('내 예상','Your prediction')+' · '+label(guess)+' → '+t('규칙의 결과','Rule output')+' · '+label(observed),panel,'sd-feedback');
    make('p',t('같은 기록에 다른 기준을 적용하면','Other rules on the same evidence'),panel,'sd-caption');
    methods.forEach((m,k)=>{
      const tile=make('div','',panel,'sd-tile');
      if (k===j) tile.classList.add('sd-current');
      make('span',m,tile);
      make('b',label(seen[k]),tile);
    });
    const changed=keys.map((k,n)=>results[k][j+1]!==results[k][0]?name(n):null).filter(Boolean);
    make('p', (prediction ? t('병행 예상과 다른 판정','Differences from combined behavior') :
      truth ? t('전체 오탐과 미탐','False positives and misses') :
      id==='17' ? t('업무 기준과 다른 시험 묶음','Groups differing from policy') :
      t('전체 사례 중 업무 기준과 다른 판정','Decisions differing from policy'))+
      ' · '+changed.length+' / '+keys.length,panel);
    if(changed.length) make('p',changed.join(' · '),panel);
    const next=make('button',t('같은 사례에 다음 기준 적용','Try the next rule on this case'),panel);
    linkTakeaway(panel);
    next.onclick=()=>{
      mode.selectedIndex=(j+1)%methods.length;
      change();
      mode.focus({preventScroll:true});
      fields.scrollIntoView({block:'start'});
    };
    panel.tabIndex=-1;
    panel.focus({preventScroll:true});
    panel.scrollIntoView({block:'start'});
  };
  start();
}
