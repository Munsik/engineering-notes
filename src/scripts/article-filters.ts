function setup(archive: HTMLElement) {
  const form = archive.querySelector<HTMLFormElement>('[data-filters]')!;
  const filters = [...form.querySelectorAll('select')];
  const area = form.querySelector<HTMLSelectElement>('select[name=area]')!;
  const series = form.querySelector<HTMLSelectElement>('select[name=series]')!;
  const tag = form.querySelector<HTMLSelectElement>('select[name=tag]');
  const count = archive.querySelector<HTMLElement>('[data-count]')!;
  const empty = archive.querySelector<HTMLElement>('[data-empty]')!;
  const rows = [...archive.querySelectorAll<HTMLElement>('[data-entry]')];
  const en = document.documentElement.lang === 'en';

  function render(push: boolean) {
    for (const option of series.options) {
      const unavailable = !!(option.value && area.value && option.dataset.area !== area.value);
      option.disabled = option.hidden = unavailable;
      if (unavailable && option.selected) series.value = '';
    }
    let n = 0;
    for (const row of rows) {
      const data = row.dataset;
      row.hidden = !!((area.value && data.area !== area.value) ||
        (series.value && data.series !== series.value) ||
        (tag?.value && !data.tags?.split(' ').includes(tag.value)));
      if (!row.hidden) n++;
    }
    count.textContent = en ? `${n} ${n === 1 ? 'article' : 'articles'}` : `글 ${n}편`;
    empty.hidden = n !== 0;

    const url = new URL(location.href);
    const query = new URLSearchParams();
    for (const { name, value } of filters) {
      if (value) {
        url.searchParams.set(name, value);
        query.set(name, value);
      } else url.searchParams.delete(name);
    }
    if (url.href !== location.href) {
      if (push) history.pushState(null, '', url);
      else history.replaceState(history.state, '', url);
    }
    // The desktop language selector already keeps the query when changing the path.
    for (const link of document.querySelectorAll<HTMLAnchorElement>('.home-language a')) {
      link.search = query.toString();
    }
  }
  function restore() {
    const params = new URLSearchParams(location.search);
    for (const field of filters) {
      field.value = params.get(field.name) ?? '';
      if (field.selectedIndex < 0) field.value = '';
    }
    render(false);
  }
  form.addEventListener('change', () => render(true));
  form.addEventListener('reset', event => {
    event.preventDefault();
    for (const field of filters) field.value = '';
    render(true);
  });
  window.addEventListener('popstate', restore);
  window.addEventListener('pageshow', restore);
  restore();
  form.hidden = false;
}

document.querySelectorAll<HTMLElement>('[data-archive]').forEach(setup);
