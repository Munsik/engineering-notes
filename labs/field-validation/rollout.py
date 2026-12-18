import threading
import time

from lab import api, docker, net, rm, run, save, tmp, wait
from policy import clock, view
from server import members

idx = "logs-enfv.live-default"
file = tmp / "live/continuity.log"


def identity():
    return next(
        a["id"]
        for a in members()
        if a["local_metadata"]["host"]["hostname"] == "canary"
    )


def count():
    return api(idx + "/_count?ignore_unavailable=true")["count"]


def send():
    with file.open("a", buffering=1) as f:
        while not stop.is_set():
            f.write(f"{len(times):06}|" + ("x" * 248) + "\n")
            times.append(elapsed())
            stop.wait(0.1)


def elapsed():
    return round(clock() - origin, 3)


def replace(version):
    docker("stop", "-t", "30", net + "canary")
    rm("canary")
    run(
        "canary",
        "docker.elastic.co/elastic-agent/elastic-agent:" + version,
        "--user",
        "0",
        "--hostname",
        "canary",
        "-v",
        net + "canary:/usr/share/elastic-agent/state",
        "-v",
        str(tmp / "live") + ":/fixture:ro",
    )


def poll():
    c = count()
    snapshots.append([elapsed(), len(times), c, view()])
    return snapshots[-1]


if __name__ == "__main__":
    assert not file.exists() and count() == 0
    original = identity()
    stop = threading.Event()
    snapshots, changes, times = [], [], []
    origin = clock()
    thread = threading.Thread(target=send)
    thread.start()
    try:
        wait(lambda: poll()[2] > 0, 60)
        print(snapshots[-1])
        for version in ["9.5.5", "9.5.4"] * 2:
            prior = poll()
            start = elapsed()
            print("switch", version, start)
            replace(version)
            launched = elapsed()
            print("container", launched)
            while True:
                t, n, c, state = poll()
                if c > prior[1] and state.get("canary", [None, None, None])[1:3] == [
                    "online",
                    version,
                ]:
                    break
                if elapsed() - start > 145:
                    raise TimeoutError(snapshots[-1])
                time.sleep(0.5)
            changes.append(
                {
                    "version": version,
                    "start": start,
                    "launched": launched,
                    "observed": t,
                    "sent_before": prior[1],
                    "same_id": identity() == original,
                }
            )
            print(changes[-1])
            time.sleep(4)
    finally:
        stop.set()
        thread.join()
    wait(lambda: poll()[2] >= len(times), 80)
    time.sleep(6)
    api(idx + "/_refresh", method="POST")
    res = api(
        idx + "/_search",
        {
            "size": 10000,
            "track_total_hits": True,
            "_source": ["message", "agent.version"],
        },
    )["hits"]
    rows = [
        [int(h["_source"]["message"].split("|")[0]), h["_source"]["agent"]["version"]]
        for h in res["hits"]
    ]
    assert len(rows) == res["total"]["value"]
    save(
        "rollout.json",
        {
            "changes": changes,
            "send_s": times,
            "polls": snapshots,
            "received": sorted(rows),
        },
    )
    print(len(times), len(rows), len({i for i, v in rows}))
