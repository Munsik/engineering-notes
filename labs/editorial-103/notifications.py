"""Check what can be recovered from the 9.6.0 minute summary. No network."""
from collections import Counter
import json
from pathlib import Path
import re


def expand(series):
    bins = set()
    for service, text in series.items():
        for item in text.partition('(')[0].replace(',', ' ').split():
            m = re.fullmatch(r'(\d+)(?:-(\d+))?i?', item)
            if not m:
                raise ValueError(item)
            first, last = int(m[1]), int(m[2] or m[1])
            if not 31 <= first <= last <= 57:
                raise ValueError(item)
            bins.update((service, t) for t in range(first, last + 1))
    return bins


def check():
    path = Path(__file__).resolve().parents[1]/'detection/silencing/results/ech-9.6.0.json'
    data = json.loads(path.read_text())
    minutes = data['notifications_by_policy_minute']
    rep = expand(minutes['rep1 every_time'])
    pst = expand(minutes['pst3 per_status_interval 3m'])
    for series, counts in [(rep, [19,22,19,10,20]), (pst, [7,8,7,4,7])]:
        actual = Counter(service for service, t in series)
        if actual != dict(zip(('alpha','beta','gamma','delta','eps'), counts)):
            raise ValueError(actual)
    actions = data['alert_actions_counts_since_0829']
    fire, notified = actions['fire'], actions['notified']
    throttled = sum(map(int, re.findall(r' (\d+)',actions['suppress']['throttled policy'])))
    if (sum(fire.values()), sum(notified.values()), throttled) != (153,150,129):
        raise ValueError('Check policy sums')
    if (fire['int3'],notified['int3'],notified['rep1'],notified['pst3']) != (19,16,97,36):
        raise ValueError('Check int3, rep1 and pst3')
    # Hypothetical only. Even granting an identical window and one receipt per call,
    # two different histories give the very same 90 bins and 97 calls.
    for first in (54, 55):
        history = Counter(rep)
        history.update((s, first) for s in ('alpha','beta','gamma','eps'))
        history.update((s, first+1) for s in ('alpha','beta','gamma'))
        at54 = sum(v for (s,t),v in history.items() if t == 54)
        if set(history) != rep or sum(history.values()) != 97 or at54 != (8 if first == 54 else 4):
            raise ValueError('Counterexample failed')
    print('Service-minute bins: rep1=90, pst3=33. Fire=153, notified=150, throttled=129.')
    print('Synthetic histories: either 8 or 4 receipts at 08:54 under the same summary.')


if __name__ == '__main__':
    check()
