"""Capture the project's sender on IPv4 loopback, then model downstream storage."""
import contextlib
import io
import json
from pathlib import Path
import platform
import re
import socket
import sys
from types import SimpleNamespace
import send


def seq(data):
    return int(re.search(rb' seq=(\d+) ', data)[1])


def capture(fail):
    success, errors, packets = [], [], []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as tx, \
            socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rx:
        rx.bind(('127.0.0.1', 0))
        rx.settimeout(0.3)

        class Sender:
            def sendto(self, data, address):
                i = seq(data)
                if i == fail:
                    data += b'x' * 66000
                try:
                    n = tx.sendto(data, address)
                except OSError as e:
                    errors.append([i, len(data), e.errno])
                    raise
                success.append(i)
                return n

        send.socket = SimpleNamespace(AF_INET=socket.AF_INET, SOCK_DGRAM=socket.SOCK_DGRAM,
                                      socket=lambda *args: Sender())
        sys.argv = ['send.py', '--run', 'example', '--host', '127.0.0.1', '--port',
                    str(rx.getsockname()[1]), '--seconds', '1', '--rate', '5']
        with contextlib.redirect_stdout(io.StringIO()):
            send.main()
        while True:
            try:
                packets.append(rx.recv(65535))
            except socket.timeout:
                break
    received = list(map(seq, packets))
    stored = received if fail is None else [i for i in received if i not in (2, 4)] + [5]
    missing = sorted(set(success) - set(stored))
    retried = stored + missing
    return dict(fail=fail, summary=json.loads(Path('sent-example.json').read_text()),
                success=success, errors=errors, packets=[b.decode() for b in packets],
                model=dict(stored=stored, missing=missing, retried=retried,
                           unique=sorted(set(retried))))


if __name__ == '__main__':
    print(json.dumps(dict(python=platform.python_version(), machine=platform.machine(),
                          cases=[capture(i) for i in (None, 2, 4)])))
