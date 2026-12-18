import time

from kibana import fleet
from lab import save
from server import ensure, members, policy, ver

clock = time.monotonic


def view():
    agents = {}
    for a in members():
        host = a["local_metadata"]["host"]["hostname"]
        if host in ("canary", "control"):
            if host in agents:
                raise RuntimeError("Duplicate Fleet hostname: " + host)
            agents[host] = [
                a.get("policy_revision"),
                a["status"],
                ver(a),
                a["local_metadata"]["elastic"]["agent"]["upgradeable"],
            ]
    return agents


if __name__ == "__main__":
    runs = []
    for logs in [True, False, True, False]:
        for name in ["canary", "control"]:
            ident = ensure(name)
            before = view()
            assert before[name][1] == "online", before
            start = clock()
            resp = fleet("agent_policies/" + ident, policy(name, logs), "PUT")["item"]
            target = resp["revision"]
            print(name, target, logs)
            row = {
                "name": name,
                "logs": logs,
                "before": before,
                "target": target,
                "ack": round(clock() - start, 3),
                "polls": [],
            }
            assert target > before[name][0]
            while True:
                now = view()
                row["polls"].append([round(clock() - start, 3), now])
                if now[name][:2] == [target, "online"]:
                    break
                if clock() - start > 100:
                    raise TimeoutError(now)
                time.sleep(0.45)
            print(row["polls"][-1])
            runs.append(row)
            save("policy.json", runs)
