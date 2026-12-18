// One query. IDs must represent distinct retrieval units (e.g. sections).
// Fixed K denominator for P@K. Unjudged hits keep their rank and earn no gain.
export function score(order, grades, k, threshold = 2) {
  if (!Number.isInteger(k) || k < 1 || !Number.isInteger(threshold) || threshold < 1 ||
      !Array.isArray(order) || order.some(id => typeof id !== 'string') ||
      new Set(order).size !== order.length) throw Error('Check K, threshold and distinct string IDs');
  const labels = Object.values(grades);
  if (labels.some(x => !Number.isInteger(x) || x < 0 || x > 3)) throw Error('Use integer grades 0–3');
  const relevant = labels.filter(x => x >= threshold).length;
  if (!relevant) throw Error('No positive labels. Evaluate unanswered questions separately.');
  const gain = (grade, rank) => (2 ** grade - 1) / Math.log2(rank + 1);
  const ideal = labels.sort((a,b) => b-a).slice(0,k)
    .reduce((sum,g,i) => sum + gain(g,i+1), 0);
  let found = 0, rr = 0, ap = 0, dcg = 0;
  const unjudged = [];
  const contributions = order.slice(0,k).map((id,i) => {
    const rank = i + 1;
    const grade = Object.hasOwn(grades,id) ? grades[id] : null;
    if (grade === null) unjudged.push(id);
    if (grade >= threshold) {
      found++;
      if (found === 1) rr = 1 / rank;
      ap += found / rank;
    }
    const value = gain(grade ?? 0,rank);
    dcg += value;
    return {id,rank,grade,value};
  });
  return {hit: Number(found > 0), rr, precision: found/k, recall: found/relevant,
    ap: ap/relevant, ndcg: dcg/ideal, dcg, ideal, unjudged, contributions};
}

export const grades = {'1':2,'2':3,'3':0,'4':0};
// Measured s23, then two hypothetical orderings for practice.
export const presets = ['3412','4312','1234','2134'];
