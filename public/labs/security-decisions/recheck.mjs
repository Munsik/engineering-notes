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
  const prompt = el(host, 'p', t('두 번째 기준의 결과를 예상해 보세요.', 'Predict the second result.'));
  const options = el(host, 'div', '', 'rc-choices');
  options.setAttribute('role','group');
  options.setAttribute('aria-label', prompt.textContent);
  const panel = el(host, 'div', '', 'rc-result');
  panel.setAttribute('aria-live', 'polite');
  const values = ['1','0','?'];
  const wording = v => data.outcomes[values.indexOf(v)];
  function select() {
    facts.textContent = data.rows[picker.value].inputs;
    panel.replaceChildren();
    for (const b of options.children) b.setAttribute('aria-pressed','false');
  }
  values.forEach(v => {
    const b = el(options, 'button', wording(v));
    b.onclick = () => {
      select();
      b.setAttribute('aria-pressed','true');
      const r = data.rows[picker.value];
      el(panel,'strong', v===r.after ? t('예상과 같습니다.', 'Prediction matched.') :
        t('예상과 달랐습니다.', 'The result differs from your prediction.'));
      [r.before,r.after].forEach((value,i)=>{
        const line = el(panel, 'div', '', 'rc-line');
        el(line,'span',data.methods[i]);
        el(line,'b',wording(value));
      });
      el(panel,'p',data.reference+' · '+r.reference,'rc-ref');
      el(panel,'p',r.trace,'rc-trace');
      const next = el(panel,'button',t('다음 사례', 'Next case'));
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
