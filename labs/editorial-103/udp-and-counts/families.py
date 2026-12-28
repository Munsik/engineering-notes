"""Compare Linux IPv4 and IPv6 UDP accounting on fresh loopback sockets."""
import json
import platform
import socket
from pathlib import Path


def sample(port):
    keys, vals = [row.split()[1:] for row in Path('/proc/net/snmp').read_text().splitlines()
                  if row.startswith('Udp:')]
    v4 = dict(zip(keys, vals))['RcvbufErrors']
    v6 = dict(row.split() for row in Path('/proc/net/snmp6').read_text().splitlines())['Udp6RcvbufErrors']
    rows = [row.split() for row in Path('/proc/net/udp6').read_text().splitlines()[1:]
            if row.split()[1].endswith(f':{port:04X}')]
    assert len(rows) == 1
    return [int(v4), int(v6), int(rows[0][-1])]


with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as rx, socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as tx:
    rx.bind(('::1', 0))
    rx.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4096)
    address = rx.getsockname()
    start = sample(address[1])
    sent = [i for i in range(64) if tx.sendto(bytes([i]) * 256, address) == 256]
    end = sample(address[1])
    received = []
    rx.setblocking(False)
    while True:
        try:
            received.append(rx.recv(512)[0])
        except BlockingIOError:
            break
    print(json.dumps(dict(kernel=platform.release(), python=platform.python_version(),
                          rcvbuf=rx.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF),
                          sent=sent, received=received, start=start, end=end)))
    missing = len(set(sent) - set(received))
    assert 0 < missing < len(sent) == 64
    assert [b-a for a,b in zip(start, end)] == [0, missing, missing]
