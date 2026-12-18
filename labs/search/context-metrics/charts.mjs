// Shared by both translations. Derive the plotted contributions and ranks from the lab.
import {readFileSync, writeFileSync} from 'node:fs';
import {score} from '../../../public/labs/context-metrics/score.mjs';

const read = path => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
const {rankings} = read('run1.json');
const {queries} = read('../retrieval-layer/corpus.json');
const evaluate = (id, method) => {
  const {relevant} = queries[Number(id.slice(1)) - 1];
  const grades = Object.fromEntries(relevant.map(key => [key, 1]));
  const order = method === 'ideal' ? relevant : rankings[id][method];
  return score(order, grades, 3, 1);
};

const ink = '#172e47', muted = '#475e74', teal = '#00695f', blue = '#225aaa';
const rect = (x, y, w, h, color, r = 8) =>
  `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${color}"/>`;
const label = (x, y, value, color = ink, size = 22, anchor = 'middle') =>
  `<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" fill="${color}">${value}</text>`;
const fmt = n => n.toFixed(3);

function chart(name, height, title, elements) {
  const url = new URL(`../../../src/assets/search/context-${name}.svg`, import.meta.url);
  const xml = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 ${height}" width="640" height="${height}" role="img">
<title>${title}</title>
${rect(0, 0, 640, height, '#f5f8fc', 14)}
<g font-family="system-ui, sans-serif" font-weight="600">
${elements.join('\n')}
</g>
</svg>
`;
  if (process.argv.includes('--write')) writeFileSync(url, xml);
  else if (readFileSync(url, 'utf8') !== xml) throw Error(`Regenerate ${name} with charts.mjs --write`);
}

// The ideal bar is the scoring reference, never an observed search.
const db = evaluate('s23', 2);
const ideal = evaluate('s23', 'ideal');
const bars = [];
for (const [i, row] of [db, ideal].entries()) {
  const y = 22 + i * 72;
  bars.push(label(20, y + 34, i ? 'IDCG' : 'DCG', muted, 22, 'start'),
    rect(102, y, 417, 52, '#e1e9f3'), label(618, y + 34, fmt(row.dcg), ink, 24, 'end'));
  let x = 102;
  for (const {rank, value} of row.contributions) {
    if (!value) continue;
    const width = Math.round(417 * value / db.ideal);
    bars.push(rect(x, y, width, 52, rank === 3 ? teal : rank === 1 ? blue : '#43458d', 4),
      label(x + width / 2, y + 33, `${rank} → ${fmt(value)}`, 'white', 21));
    x += width;
  }
}
bars.push(label(320, 195, `nDCG@3 = ${fmt(db.dcg)} / ${fmt(db.ideal)} ≈ ${fmt(db.ndcg)}`, ink, 24));
chart('dcg', 220, 's23 · RRF · DCG@3 / IDCG@3', bars);

// Highlight each relevant result with its rank. Dashes mark nonrelevant slots.
const grid = [label(202, 36, 'RRF'), label(490, 36, 'RRF + reranker')];
for (const [i, id] of ['s26', 's06', 's12'].entries()) {
  const y = 54 + i * 68;
  grid.push(label(49, y + 35, id, muted, 24));
  for (const m of [2, 3]) {
    for (const {rank, grade} of evaluate(id, m).contributions) {
      const x = 91 + 288 * (m - 2) + (rank - 1) * 76;
      grid.push(rect(x, y, 70, 52, grade ? teal : '#e1e9f3'),
        label(x + 35, y + 35, grade ? rank : '–', grade ? 'white' : muted, 26));
    }
  }
  grid.push(`<path d="M330 ${y+26}h31m-10 -10 10 10 -10 10" fill="none" stroke="${muted}" stroke-width="3"/>`);
}
chart('ranks', 260, 'RRF / RRF + reranker · Top 3', grid);
