import { linkTakeaway } from '../security-diagrams.mjs';

// Replay the two measured decisions for each input. No external requests.
const block = document.querySelector('[data-recheck]');
if (block) {
  const data = JSON.parse(block.dataset.recheck);
  const en = document.documentElement.lang.startsWith('en');
  const t = (ko, us) => en ? us : ko;
  const el = (parent, tag, text, cls) => {
    const node = document.createElement(tag);
    node.textContent = text;
    if (cls) node.className = cls;
    parent.append(node);
    return node;
  };
  const host = block.querySelector('[data-replay]');
  host.replaceChildren();
  const keys = Object.keys(data.rows);
  const top = el(host, 'div', '', 'rc-line');
  el(top, 'strong', t('같은 입력, 두 가지 기준', 'One input, two rules'));
  const reset = el(top, 'button', t('초기화', 'Reset'));
  const label = el(host, 'label', t('사례 선택', 'Select a case'));
  const picker = el(label, 'select', '');
  keys.forEach(key => picker.add(new Option(key+' · '+data.rows[key].name, key)));
  const facts = el(host, 'p', '', 'rc-input');
  const prompt = el(host, 'p', t('두 번째 기준의 결과를 예상해 보세요. 선택하면 저장된 두 결과가 나옵니다.', 'Predict the second result to see both recorded outcomes.'));
  const options = el(host, 'div', '', 'rc-choices');
  options.setAttribute('role','group');
  options.setAttribute('aria-label', prompt.textContent);
  const panel = el(host, 'div', '', 'rc-result');
  panel.setAttribute('aria-live', 'polite');
  const id = block.id.slice(-2);
  const values = ['1','0','?'];
  const wording = v => data.outcomes[values.indexOf(v)];
  function select() {
    facts.replaceChildren();
    for (const fact of data.rows[picker.value].display.split(' · ')) el(facts,'span',fact);
    panel.replaceChildren();
    for (const b of options.children) b.setAttribute('aria-pressed','false');
  }
  values.forEach(v => {
    const b = el(options, 'button', wording(v));
    b.onclick = () => {
      select();
      b.setAttribute('aria-pressed','true');
      const r = data.rows[picker.value];
      let verdict=data.reference+' · '+r.reference;
      if(id==='28') verdict+=' · '+(r.after==='?' ? t('경보 여부 미확인','Alert status unknown') :
        r.target==='1' ? (r.after==='1'?t('정탐','True positive'):t('미탐','False negative')) :
        (r.after==='1'?t('오탐','False positive'):t('정상 무경보','True negative')));
      if(id==='21') verdict+=' · '+(r.after==='?' ? t('차단 여부 미확인','Outcome unknown') :
        r.target==='0' ? (r.after==='1'?t('오차단','False block'):t('정상 통과','Correctly allowed')) :
        (r.after==='1'?t('차단 성공','Blocked'):t('차단 실패','Missed block')));
      el(panel,'strong',verdict,'rc-ref');
      el(panel,'p',r.trace,'rc-trace');
      [r.before,r.after].forEach((value,i)=>{
        const line = el(panel, 'div', '', 'rc-line');
        el(line,'span',data.methods[i]);
        el(line,'b',wording(value));
      });
      el(panel,'p',v===r.after ? t('두 번째 규칙의 동작을 맞혔습니다.','You predicted the second rule correctly.') :
        t('내 예상','Your prediction')+' · '+wording(v)+' → '+t('두 번째 결과','Second output')+' · '+wording(r.after),'rc-feedback');
      panel.tabIndex=-1;
      panel.focus({preventScroll:true});
      panel.scrollIntoView({block:'start'});
      const next = el(panel,'button',t('다음 사례', 'Next case'));
      linkTakeaway(panel);
      next.onclick = () => {
        picker.selectedIndex = (picker.selectedIndex+1)%keys.length;
        select();
        picker.focus();
        picker.scrollIntoView({block:'center'});
      };
    };
  });
  picker.onchange = select;
  reset.onclick = () => { picker.value = data.start; select(); };
  reset.click();
}
