import re
import sys
import time
from pathlib import Path

import requests
from lab import api, es, pw, save

from objects import k

sys.path.insert(0, "../security-detection")
import check_detection as test


def security(r):
    idx = "replay-security-" + str(r)
    api(
        idx,
        {
            "settings": {"number_of_replicas": 0},
            "mappings": {
                "properties": {
                    "transfer." + x: {"type": "keyword"}
                    for x in ["classification", "scope", "result", "destination_policy"]
                }
            },
        },
        "PUT",
    )
    docs = {}
    for c in test.CASES:
        d = {
            "classification": "restricted",
            "scope": test.scope(c.grant, c.event),
            "result": c.event.result,
            "destination_policy": "forbidden"
            if c.event.tenant == "personal"
            else "allowed",
        }
        docs[c.id] = d
        api(idx + "/_doc/" + c.id, {"transfer": d}, "PUT")
    api(idx + "/_refresh", method="POST")
    text = next(
        Path("../../src/content/docs/security-detection").glob("01-*")
    ).read_text()
    qs = re.findall(r"```text\n(transfer.classification:.*?)\n```", text, re.DOTALL)
    assert len(qs) == 2
    rows = []
    for q in qs:
        got = api(
            idx + "/_search",
            {"query": {"kql": {"query": q}}, "size": 20, "_source": False},
        )
        ids = sorted(x["_id"] for x in got["hits"]["hits"])
        counts = [
            sum(c.loss == a and (c.id in ids) == b for c in test.CASES)
            for a, b in [(1, 1), (0, 1), (1, 0), (0, 0)]
        ]
        rows.append(
            {"query": q, "ids": ids, "tp_fp_fn_tn": counts, "took": got["took"]}
        )
    print("kql", rows)
    save("results/kql" + str(r) + ".json", {"input": docs, "rows": rows})
    api(idx, method="DELETE")


def probe(key, path):
    return requests.get(
        es + "/" + path, headers={"Authorization": "ApiKey " + key}, timeout=15
    )


def access(r):
    s = "rights-v3-" + str(r)
    k("spaces/space", {"id": s, "name": s})
    idx = "rightsindex-" + str(r)
    api(idx, {"settings": {"number_of_replicas": 0}}, "PUT")
    for i in range(4):
        api(idx + "/_doc/" + str(i), {"dept": i % 2, "public": 1, "extra": i}, "PUT")
    api(idx + "/_refresh", method="POST")

    def role(dept, fields):
        return {
            "indices": [
                {
                    "names": [idx],
                    "privileges": ["read"],
                    "query": {"term": {"dept": dept}},
                    "field_security": {"grant": fields},
                }
            ],
            "applications": [
                {
                    "application": "kibana-.kibana",
                    "privileges": ["feature_discover_v2.read", "feature_discover.read"],
                    "resources": ["space:" + s],
                }
            ],
        }

    a = role(0, ["public"])
    b = role(1, ["extra"])
    out = []
    for combo in [{"first": a}, {"first": a, "second": b}]:
        item = api(
            "_security/api_key",
            {"name": s, "role_descriptors": combo, "expiration": "10m"},
        )
        try:
            res = probe(item["encoded"], idx + "/_search")
            x = {
                "roles": combo,
                "status": res.status_code,
                "docs": {v["_id"]: v["_source"] for v in res.json()["hits"]["hits"]},
            }
            for space in [s, "default"]:
                q = {
                    "application": "kibana-.kibana",
                    "privileges": ["feature_discover_v2.read", "feature_discover.read"],
                    "resources": ["space:" + space],
                }
                z = requests.post(
                    es + "/_security/user/_has_privileges",
                    json={"application": [q]},
                    headers={"Authorization": "ApiKey " + item["encoded"]},
                    timeout=20,
                )
                x[space] = z.json()["application"]
        finally:
            api("_security/api_key", {"ids": [item["id"]]}, "DELETE")
        x["after_invalidate"] = probe(item["encoded"], idx + "/_search").status_code
        out.append(x)
    short = api(
        "_security/api_key",
        {"name": s, "role_descriptors": {"one": a}, "expiration": "4s"},
    )
    expiry = []
    t = time.monotonic()
    for _ in range(14):
        resp = probe(short["encoded"], idx + "/_search")
        expiry.append([round(time.monotonic() - t, 3), resp.status_code])
        if resp.status_code == 401:
            break
        time.sleep(0.5)
    principal = "kibana/" + s
    api(
        "_security/role/" + s,
        {
            "cluster": ["manage_own_api_key"],
            "indices": [{"names": [idx], "privileges": ["read"]}],
        },
        "PUT",
    )
    api("_security/service/" + principal, {"roles": [s], "enabled": True}, "PUT")
    cred = api(
        "_security/service/" + principal + "/credential/token/bench", method="POST"
    )["token"]["value"]
    new = requests.post(
        es + "/_security/api_key",
        headers={"Authorization": "Bearer " + cred},
        json={"name": s, "expiration": "5m"},
        timeout=20,
    )
    child = {"create": new.status_code}
    if new.ok:
        child["before"] = probe(new.json()["encoded"], idx + "/_search").status_code
    else:
        child["error"] = new.json()["error"]["type"]
    try:
        api("_security/service/" + principal, method="DELETE")
    except ValueError as e:
        if e.args[1] != 400:
            raise
        child["delete_with_token"] = 400
        api(
            "_security/service/" + principal + "/credential/token/bench",
            method="DELETE",
        )
        api("_security/service/" + principal, method="DELETE")
    if new.ok:
        child["after_delete"] = probe(
            new.json()["encoded"], idx + "/_search"
        ).status_code
        api("_security/api_key", {"ids": [new.json()["id"]]}, "DELETE")
        child["after_revoke"] = probe(
            new.json()["encoded"], idx + "/_search"
        ).status_code
    save(
        "results/access" + str(r) + ".json",
        {"matrix": out, "expiry": expiry, "service_key": child},
    )
    print("access", r, expiry[-1], child)
    api("_security/role/" + s, method="DELETE")
    k("spaces/space/" + s, method="DELETE")
    api(idx, method="DELETE")


def custom(r):
    name = "logs-replay" + str(r) + "-default"
    path = "_component_template/logs@custom"
    old = requests.get(es + "/" + path, auth=("elastic", pw), timeout=20)
    if old.status_code != 404:
        raise ValueError("Existing component, refusing to replace")
    api("_data_stream/" + name, method="PUT")
    template = api(
        "_index_template/logs?filter_path=index_templates.index_template.composed_of"
    )
    rows = []
    try:
        for flag in [False, True, False]:
            if flag:
                api(
                    path,
                    {
                        "template": {
                            "mappings": {
                                "properties": {"proof_marker": {"type": "keyword"}}
                            }
                        }
                    },
                    "PUT",
                )
            elif rows:
                api(path, method="DELETE")
            if rows:
                api(name + "/_rollover", {}, "POST")
            ds = api("_data_stream/" + name)["data_streams"][0]
            state = {}
            for rec in ds["indices"]:
                idx = rec["index_name"]
                state[idx] = bool(
                    api(
                        idx + "/_mapping?filter_path=*.mappings.properties.proof_marker"
                    )
                )
            rows.append(state)
        print("custom", r, rows)
        save("results/custom" + str(r) + ".json", {"template": template, "rows": rows})
    finally:
        api("_data_stream/" + name, method="DELETE")
        if requests.get(es + "/" + path, auth=("elastic", pw), timeout=20).ok:
            api(path, method="DELETE")


if __name__ == "__main__":
    for label in sys.argv[1:]:
        for r in [1, 2]:
            {"access": access, "custom": custom, "security": security}[label](r)
