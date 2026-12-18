import time

import requests

from cluster import call, clock, d, health, net, ready, save, url, wait


def observe(t):
    a = health()
    a["seconds"] = round(clock() - t, 3)
    for idx in ["single", "paired"]:
        try:
            a[idx] = requests.get(
                url + idx + "/_doc/1?preference=_local", timeout=0.8
            ).status_code
        except requests.Timeout:
            a[idx] = "timeout"
    return a


def track(n):
    start = clock()
    rows = []
    while clock() - start < 100:
        a = observe(start)
        rows.append(a)
        if a["number_of_nodes"] == n and (
            a["status"] == "red" if n == 2 else a["status"] == "green"
        ):
            return rows
        time.sleep(0.4)
    raise TimeoutError(rows[-1])


def setup():
    for idx, replicas in [("single", 0), ("paired", 1)]:
        sett = {
            "number_of_replicas": replicas,
            "routing.allocation.include._name": "n1,n3" if replicas else "n3",
            "unassigned.node_left.delayed_timeout": "1m",
        }
        call(idx, {"settings": sett}, "PUT")
        call(idx + "/_doc/1?refresh=true", {"seq": 1}, "PUT")
    wait(ready)


if __name__ == "__main__":
    from cluster import verify_lab

    verify_lab()
    setup()
    rows = []
    for rep in (1, 2):
        a = {"initial": observe(clock())}

        d("network", "disconnect", net, net + "n3")
        try:
            a["loss"] = track(2)
            a["state"] = d("inspect", "--format", "{{.State.Status}}", net + "n3")
            a["shards"] = call(
                "_cat/shards/single,paired?format=json&h=index,prirep,state,node,unassigned.reason"
            )
        finally:
            d("network", "connect", "--alias", "n3", net, net + "n3")
        a["join"] = track(3)
        print(rep, a["loss"][-1], a["join"][-1])
        rows.append(a)
        save("partition", rows)
        time.sleep(3)
    for idx in ["single", "paired"]:
        call(idx, method="DELETE")
