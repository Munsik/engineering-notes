"""Run isolated synthetic transfers. All HTTP traffic stays on loopback."""
import csv
import http.client
import json
import multiprocessing as mp
import platform
import sqlite3
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def receiver(db, pipe):
    conn = sqlite3.connect(db)
    conn.execute("""CREATE TABLE receipts(
        number INTEGER PRIMARY KEY, trial TEXT, token TEXT, job TEXT,
        route TEXT, minute INTEGER, version TEXT, UNIQUE(trial,token))""")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            if data.get('stop'):
                self.send_response(204)
                self.end_headers()
                self.server.done = True
                return
            with conn:
                cursor = conn.execute("""INSERT INTO receipts(trial,token,job,route,minute,version)
                    VALUES (:trial,:token,:id,:route,:dispatch,:version)
                    ON CONFLICT(trial,token) DO NOTHING""", data)
                number, = conn.execute("""SELECT number FROM receipts
                    WHERE trial=:trial AND token=:token""", data).fetchone()
            if data['drop']:
                self.close_connection = True  # commit happened, no HTTP response
                return
            self.send_response(201 if cursor.rowcount else 200)
            self.end_headers()
            self.wfile.write(str(number).encode())

    with HTTPServer(('127.0.0.1', 0), Handler) as server:
        server.done = False
        pipe.send(server.server_port)
        while not server.done:
            server.handle_request()
    conn.close()


def post(port, data):
    client = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
    try:
        client.request('POST', '/', json.dumps(data))
        response = client.getresponse()
        assert response.status in (200, 201, 204)
        return response.status, response.read().decode()
    except http.client.RemoteDisconnected:
        if not data.get('drop'):
            raise
        return 0, ''
    finally:
        client.close()


def experiment(port):
    with (ROOT / 'cases.csv').open() as src:
        cases = {row['id']: {k: int(v) if v.isdigit() else v for k, v in row.items()}
                 for row in csv.DictReader(src)}
    traces = []
    routes = dict(intake='', source='DBP', desk='D', shared='DB', direct='P', all='DBP')

    def attempt(trial, job, *, mode='all', early=False, skip=False, down=False,
                local=False, drop=False, **changes):
        row = cases[job] | changes
        route = row['route']
        trace = dict(trial=trial, **row, gate='-', decision='', http='-', ack='')
        traces.append(trace)
        if row['request'] >= row['end']:
            trace.update(gate='intake', decision='deny')
            return
        if down and route in 'DB':
            trace.update(gate='offline', decision='hold')
            return
        if route in routes[mode] and not skip:
            when = 2 if mode == 'source' else row['check'] if early else row['dispatch']
            version = 'v1' if early or mode == 'source' else row['version']
            trace['gate'] = f'{when}/{version}'
            if mode != 'source' and not row['online']:
                trace['decision'] = 'hold'
                return
            if when >= row['end'] or version != 'v1':
                trace['decision'] = 'deny'
                return
        token = job + ('/' + route if local else '')
        status, ack = post(port, dict(**row, trial=trial, token=token, drop=drop))
        trace.update(decision='send', http=status or 'unknown', ack=ack)

    for mode in routes:
        for job in ('D1', 'B1', 'P1', 'D2', 'B2', 'P2', 'B3', 'P3', 'D3'):
            attempt(mode, job, mode=mode)
    for stage in ('early', 'dispatch'):
        for job in ('E', 'V', 'X'):
            attempt(stage, job, early=stage == 'early')
    for minute in (9, 10):
        for policy in ('reuse', 'recheck'):
            trial = f'{policy}{minute}'
            attempt(trial, 'H')
            attempt(trial, 'H', online=1, check=minute, dispatch=minute, skip=policy == 'reuse')
    for token in ('route', 'business'):
        attempt(token, 'R', local=token == 'route', drop=True)
        attempt(token, 'R', local=token == 'route', route='P', check=9, dispatch=9)
    for job in ('D1', 'B1', 'P1'):
        attempt('outage', job, down=True)
    for job in ('D1', 'B1'):
        attempt('outage', job, check=11, dispatch=11)
    return traces


def save(path, rows):
    with path.open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main(dest):
    dest.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp) / 'receiver.db')
        read, write = mp.Pipe(False)
        server = mp.Process(target=receiver, args=(db, write))
        server.start()
        try:
            if not read.poll(10):
                raise TimeoutError('receiver did not start')
            port = read.recv()
            traces = experiment(port)
            post(port, {'stop': True})
            server.join(5)
            assert server.exitcode == 0
        finally:
            if server.is_alive():
                server.terminate()
                server.join()
        conn = sqlite3.connect(db)
        conn.row_factory = sqlite3.Row
        receipts = [dict(row) for row in conn.execute('SELECT * FROM receipts ORDER BY number')]
        conn.close()
    save(dest / 'sender.csv', traces)
    save(dest / 'receiver.csv', receipts)
    print(platform.system(), platform.machine(), platform.python_version(), sqlite3.sqlite_version)
    print(len(traces), 'attempts,', len(receipts), 'committed rows')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
