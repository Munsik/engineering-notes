"""Bound one UDP read, not the kernel socket queue or a package setting."""
import hashlib
import json
import platform
import socket
import sys
from pathlib import Path


def capture():
    rows = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rx, socket.socket(
            socket.AF_INET, socket.SOCK_DGRAM) as tx:
        rx.bind(('127.0.0.1', 0))
        tx.bind(('127.0.0.1', 0))
        rx.connect(tx.getsockname())
        tx.connect(rx.getsockname())
        rx.settimeout(2)
        for limit in (10240, 10241):
            for i, size in enumerate((10239, 10240, 10241), 1):
                payload = str(i).encode() + b'x' * (size - 4) + b'END'
                sent = tx.send(payload)
                data, _, flags, _ = rx.recvmsg(limit)
                rows.append([limit, sent, len(data), data[:1].decode(), data[-3:].decode(),
                             bool(flags & socket.MSG_TRUNC), hashlib.sha256(data).hexdigest()])
    return dict(system=platform.system(), python=platform.python_version(), rows=rows)


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['--capture']):
        raise SystemExit('python3 -B udp.py [--capture]')
    for i in (1, 2):
        path = Path(__file__).with_name(f'udp{i}.json')
        if sys.argv[1:]:
            with path.open('x') as f:
                print(json.dumps(capture(), indent=2), file=f)
        rows = json.loads(path.read_text())['rows']
        assert len(rows) == 6
        for j, (limit, sent, size, first, last, cut, digest) in enumerate(rows):
            assert (limit, sent, first) == (10240 + j // 3, 10239 + j % 3, str(1 + j % 3))
            assert (size, last, cut) == ((10240, 'xEN', True) if j == 2 else (sent, 'END', False))
            expected = (first + 'x' * (sent - 4) + 'END').encode()
            assert hashlib.sha256(expected[:limit]).hexdigest() == digest
        print(i, [r[:6] for r in rows])
