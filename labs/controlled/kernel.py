"""Trace UDP in the disposable receiver's network namespace."""

import base64
import json
import subprocess
import time
import zlib
from pathlib import Path
from time import monotonic as clock

import udp
from lab import api, docker, net, rm, save, wait


def kernel():
    def cat(file):
        return docker("exec", net + "rx", "cat", "/proc/net/" + file).splitlines()

    keys, values = [x.split()[1:] for x in cat("snmp") if x.startswith("Udp:")]
    result = dict(zip(keys, map(int, values)))
    sockets = [
        x.split()
        for path in ["udp", "udp6"]
        for x in cat(path)[1:]
        if x.split()[1].endswith(f":{5514:04X}")
    ]
    assert len(sockets) == 1
    result.update(
        socketDrops=int(sockets[0][-1]), rxQueue=int(sockets[0][4].split(":")[1], 16)
    )
    return result


def trial(r, mode, buf):
    tag = f"path-{r}-{mode}-{buf}"
    print("running", tag)
    api(
        tag,
        {
            "settings": {"number_of_replicas": 0, "refresh_interval": "1s"},
            "mappings": {"dynamic": False},
        },
        "PUT",
    )
    udp.receiver(tag, mode == "direct", f"{buf}KiB")
    start = kernel()
    initial = udp.stats()
    samples = []
    stop = None
    t = clock()
    p = subprocess.Popen(
        [
            "docker",
            "exec",
            net + "send",
            "python",
            "-c",
            udp.sender.replace("RATE", "8000"),
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    for tick in range(40):
        time.sleep(max(0, t + tick - clock()))
        if tick == 2 and mode == "stop":
            stop = subprocess.Popen(
                ["docker", "stop", "-t", "25", net + "u1"], stdout=subprocess.DEVNULL
            )
        stats = udp.stats()
        count = api(tag + "/_count")["count"]
        samples.append({"t": round(clock() - t, 3), "count": count, "beat": stats})
        if (
            tick >= 13
            and not stats["out"].get("active")
            and all(s["count"] == count for s in samples[-4:])
            and (not stop or stop.poll() == 0)
        ):
            break
    sent = json.loads(p.communicate(timeout=20)[0])
    if stop:
        assert stop.wait(timeout=35) == 0
    end = kernel()
    final = udp.stats()
    rm("rx")
    api(tag + "/_refresh", method="POST")
    ids = udp.seq(tag)
    delta = {k: end[k] - v for k, v in start.items()}
    payload = base64.b64encode(zlib.compress(json.dumps(ids).encode())).decode()
    save(
        "results/" + tag + ".json",
        {
            "mode": mode,
            "bufferKiB": buf,
            "run": r,
            "initial": initial,
            "final": final,
            "start": start,
            "end": end,
            "delta": delta,
            "samples": samples,
            "sent": sent,
            "stored": len(ids),
            "unique": len(set(ids)),
            "ids": payload,
        },
    )
    print(tag, len(ids), len(set(ids)), delta)
    api(tag, method="DELETE")
    if stop:
        docker("start", net + "u1")
        time.sleep(18)
        wait(lambda: udp.health("u1"), 90)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    names = set(docker("ps", "-a", "--format", "{{.Names}}").splitlines())
    if names & {net + x for x in ("u1", "u2", "rx", "send")}:
        raise RuntimeError("Reserved names in use")
    try:
        udp.up()
        wait(lambda: udp.health("u1") and udp.health("u2"), 160)
        for r in (1, 2):
            pairs = [("direct", 256), ("pair", 64), ("pair", 256), ("stop", 256)]
            for mode, buf in pairs if r == 1 else reversed(pairs):
                if not Path(f"results/path-{r}-{mode}-{buf}.json").exists():
                    trial(r, mode, buf)
    finally:
        rm("rx", "send", "u1", "u2")
