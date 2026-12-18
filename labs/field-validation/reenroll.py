"""Optional separate test after rollout.py. This intentionally creates an additional enrollment."""

from lab import api, docker, net, rm, save, wait
from rollout import idx
from server import enroll, members, ver


def entries():
    return [
        {"version": ver(a), "status": a["status"], "revision": a.get("policy_revision")}
        for a in members()
        if a["local_metadata"]["host"]["hostname"] == "canary"
    ]


if __name__ == "__main__":
    assert len(entries()) == 1
    revision = entries()[0]["revision"]
    docker("stop", "-t", "30", net + "canary")
    rm("canary")
    enroll("canary", "9.5.5")
    wait(
        lambda: (
            len(entries()) > 1
            and all(
                a["status"] == "online" and a["revision"] == revision for a in entries()
            )
        ),
        90,
    )
    data = api(
        idx + "/_search",
        {"size": 0, "aggs": {"versions": {"terms": {"field": "agent.version"}}}},
    )
    save(
        "reenroll.json",
        {"agents": entries(), "versions": data["aggregations"]["versions"]},
    )
