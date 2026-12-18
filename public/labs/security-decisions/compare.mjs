import '../security-diagrams.mjs';
import { criteria } from './criteria.mjs';

// The static tables work without JavaScript. Compare settled observations only.
const lab = document.querySelector('[data-decisions]');
if (lab) {
  const en = document.documentElement.lang.startsWith('en');
  const t = (ko, us) => en ? us : ko;
  const rows = [...lab.querySelectorAll('tbody tr')];
  const methods = JSON.parse(lab.dataset.methods);
  const options = JSON.parse(lab.dataset.outcomes);
  const results = JSON.parse(lab.dataset.decisions);
  const keys = Object.keys(results);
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
  const bar = make('div','',host,'sd-bar');
  make('strong',t('내 판단과 비교하기','Compare your call'),bar);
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
  const question = make('p', t('선택한 기준은 이 사례를 어떻게 판정할까요?', 'What will this rule decide?'),host);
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
      votes.forEach(b=>b.setAttribute('aria-pressed',String(b===btn)));
      panel.replaceChildren();
    };
    return btn;
  });
  function change(){
    guess=undefined;
    panel.replaceChildren();
    votes.forEach(b=>b.setAttribute('aria-pressed','false'));
    const cells=rows[which.selectedIndex].cells;
    hint.textContent=hints[mode.selectedIndex][Number(en)];
    evidence.textContent=cells[1].textContent.trim();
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
    make('strong',name(i)+' · '+label(seen[j]),panel);
    make('p',hint.textContent,panel,'sd-reason');
    if(seen[j]==='?' && evidence.textContent.includes(t('미확인','Unknown'))) make('p',t('판정에 필요한 값이 빠졌습니다. 위 기록에서 미확인으로 표시한 항목을 확인하세요.','The rule needs evidence that is missing. Check the fields marked Unknown.'),panel);
    if(guess) make('p',guess===seen[j]?t('예상과 같습니다.','Your prediction matched.'):
      t('예상한 결과','Your prediction')+' · '+label(guess),panel);
    make('p',t('업무 기준에 따른 판정','Policy reference')+' · '+label(answer),panel);
    make('p',seen[j]===answer?t('이 사례에서는 업무 기준과 일치합니다.','This case matches the policy.'):
      t('업무 기준과 다릅니다. 아래에서 다른 기준의 결과를 비교해 보세요.','This differs from policy. Compare the other rules below.'),panel);
    methods.forEach((m,k)=>{
      const tile=make('div','',panel,'sd-tile');
      if (k===j) tile.classList.add('sd-current');
      make('span',m,tile);
      make('b',label(seen[k]),tile);
    });
    const changed=keys.map((k,n)=>results[k][j+1]!==results[k][0]?name(n):null).filter(Boolean);
    make('p', t('전체 사례 중 업무 기준과 다른 판정','Decisions differing from policy')+
      ' · '+changed.length+' / '+keys.length,panel);
    if(changed.length) make('p',changed.join(' · '),panel);
    const next=make('button',t('같은 사례에 다음 기준 적용','Try the next rule on this case'),panel);
    next.onclick=()=>{
      mode.selectedIndex=(j+1)%methods.length;
      change();
      mode.focus();
    };
    panel.tabIndex=-1;
    panel.focus({preventScroll:true});
    panel.scrollIntoView({block:'nearest'});
  };
  start();
}
