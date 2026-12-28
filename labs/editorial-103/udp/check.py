"""Small local control for receive-queue accounting. No external destination."""
import json
import platform
import socket
import sys
from pathlib import Path

if not __debug__:
    raise ValueError("Enable assertions")


def snapshot():
    rows = [r.split()[1:] for r in Path("/proc/net/snmp").read_text().splitlines() if r.startswith("Udp:")]
    return int(dict(zip(*rows))["RcvbufErrors"])


def once(requested):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as rx, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as tx:
        rx.bind(("127.0.0.1", 0))
        rx.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, requested)
        rx.settimeout(0.15)
        before = snapshot()
        sent, read = [], []
        for i in range(64):
            assert tx.sendto(i.to_bytes(4, "big"), rx.getsockname()) == 4
            sent.append(i)
        try:
            while True:
                read.append(int.from_bytes(rx.recv(4), "big"))
        except TimeoutError:
            pass
        return dict(requested=requested, actual=rx.getsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF),
                    sent=sent, read=read, before=before, after=snapshot())


def validate(rows):
    assert len(rows) == 2
    for run in rows:
        assert [r["requested"] for r in run] == [4096, 131072]
        for r in run:
            assert r["sent"] == list(range(64))
            assert set(r["read"]).issubset(r["sent"]) and len(set(r["read"])) == len(r["read"])
            missing = len(set(r["sent"]) - set(r["read"]))
            delta = r["after"] - r["before"]
            print(r["requested"], r["actual"], len(r["read"]), missing, delta)
            assert missing == delta, "Check for other traffic or a different kernel accounting path"


if len(sys.argv) > 1:
    output = Path(sys.argv[1])
    results = dict(system=platform.system(), kernel=platform.release(), arch=platform.machine(),
                   python=platform.python_version(), runs=[[once(4096), once(131072)] for _ in range(2)])
    with output.open("x") as f:
        print(json.dumps(results, indent=2), file=f)
else:
    results = json.loads(Path(__file__).with_name("counts.json").read_text())
validate(results["runs"])
