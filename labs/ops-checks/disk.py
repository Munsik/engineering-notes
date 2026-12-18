import time

import requests

from cluster import call, clock, d, net, save, url


def sample(t):
    stats = call("_nodes/n1/stats/fs?filter_path=nodes.*.fs.total")
    fs = next(iter(stats["nodes"].values()))["fs"]["total"]
    settings = call("water/_settings?flat_settings=true")["water"]["settings"]
    return {
        "seconds": round(clock() - t, 3),
        "available": fs["available_in_bytes"],
        "total": fs["total_in_bytes"],
        "block": settings.get("index.blocks.read_only_allow_delete"),
    }


def until(flag):
    t = clock()
    rows = []
    while clock() - t < 100:
        row = sample(t)
        rows.append(row)
        if (row["block"] == "true") == flag:
            return rows
        time.sleep(0.5)
    raise TimeoutError(rows[-1])


def write():
    r = requests.put(url + "water/_doc/test", json={"test": 1}, timeout=12)
    j = r.json()
    return [
        r.status_code,
        j.get("result") or j["error"]["type"],
        j.get("error", {}).get("reason", ""),
    ]


if __name__ == "__main__":
    from cluster import verify_lab

    verify_lab()
    call(
        "water",
        {
            "settings": {
                "number_of_replicas": 0,
                "routing.allocation.require._name": "n1",
            }
        },
        "PUT",
    )
    rows = []
    for rep in (1, 2):
        a = {"initial": sample(clock()), "before": write()}
        fill = a["initial"]["available"] // 1048576 - 8
        assert 0 < fill < 256
        a["fill_mib"] = fill
        try:
            d(
                "exec",
                net + "n1",
                "dd",
                "if=/dev/zero",
                "of=data/fixture",
                "bs=1M",
                "count=" + str(fill),
            )
            a["rise"] = until(True)
            a["during"] = write()
        finally:
            d("exec", net + "n1", "rm", "-f", "data/fixture")
        a["fall"] = until(False)
        a["after"] = write()
        print(a["rise"][-1], a["during"], a["fall"][-1], a["after"])
        rows.append(a)
        save("water", rows)
    call("water", method="DELETE")
