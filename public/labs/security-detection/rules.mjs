// One completed attempt, one outcome. An unavailable approval is not a denial.
export function classify(result, forbidden, scope) {
  if (result === 'blocked') return 'blocked';
  if (result !== 'delivered') return 'review';
  if (forbidden || scope === 'mismatch') return 'high';
  return scope === 'match' ? 'no_hit' : 'review';
}

// Return failed requirements, so an analyst can inspect why a case was missed.
// The ground truth (loss) is used only in score(), never in detection.
export function failed(event, rule) {
  const missing = [];
  if (event.result !== 'delivered') missing.push(event.result);
  const policy = (rule.approval && event.scope === 'mismatch')
    || (rule.personal && event.tenant === 'personal');
  if ((rule.approval || rule.personal) && !policy) missing.push('policy');
  if (rule.read && event.prior !== 'linked') missing.push(event.prior);
  if (rule.bulk && event.rows < 1000) missing.push('bulk');
  if (rule.path && event.hops < 3) missing.push('path');
  return missing;
}

export function score(events, rule) {
  return events.map(event => {
    const missing = failed(event, rule);
    const hit = !missing.length;
    const label = event.loss ? (hit ? 'tp' : 'fn') : (hit ? 'fp' : 'tn');
    return { event, hit, label, missing };
  });
}
