"""Deterministic local queue checkpoints using barriers. No external side effects."""
from queue import Queue
from threading import Event, Thread


def trial(folder, cases):
    results = {}
    for key, (stage,) in cases.items():
        q = Queue()
        q.put('job-1')
        accepted = ['job-1']
        ledger, timeline = {}, ['accepted']
        claimed, release = Event(), Event()

        def worker():
            job = q.get()
            timeline.append('claimed')
            claimed.set()
            if not release.wait(15):
                raise RuntimeError('Barrier timeout')
            ledger[job] = 'applied'
            timeline.append('external commit')
            q.task_done()

        if stage == 'cancel':
            ledger[q.get()] = 'cancelled'
            q.task_done()
            timeline.append('cancelled before claim')
        else:
            thread = Thread(target=worker)
            thread.start()
            if not claimed.wait(15):
                raise RuntimeError('Worker timeout')
        # Stop new work. The worker has already claimed the existing request.
        stopped = revoked = True
        timeline.append('intake closed and delegation revoked')
        if stage not in ('cancel', 'claimed'):
            release.set()
            thread.join()
            if ledger.get('job-1') != 'applied':
                raise RuntimeError(ledger)
            if stage in ('corrected', 'retry'):
                ledger['job-1'] = 'corrected'
                timeline.append('correction verified')
        schedule = ['job-1/retry'] if stage == 'retry' else []
        visible = {} if stage == 'unknown' else ledger.copy()
        active = [] if stage == 'cancel' or not thread.is_alive() else ['job-1']
        visible_ok = all(v in ('cancelled', 'corrected') for v in visible.values())
        initial = stopped and revoked and q.empty() and visible_ok
        final = int(initial)
        if active or schedule:
            final = 0
        elif set(accepted) != set(visible):
            final = None
        timeline.append('checkpoint')
        row = dict(accepted=accepted, queue_size=q.qsize(), in_flight=active, retries=schedule,
                   receipts=visible, before=int(initial), after=final, timeline=timeline)
        if stage == 'claimed':
            release.set()
            thread.join()
            if ledger.get('job-1') != 'applied':
                raise RuntimeError(ledger)
        row['eventual_ledger'] = ledger.copy()
        results[key] = row
    return results
