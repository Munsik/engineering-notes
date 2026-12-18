import json
import subprocess
import time

import requests

from lab import api, es, net, save

idx = "enfv-review"
api(
    idx,
    {
        "mappings": {
            "properties": {
                x: {"type": "keyword"} for x in ["department", "ticket", "contact"]
            }
        }
    },
    "PUT",
)
for i in range(4):
    api(
        f"{idx}/_create/{i}?refresh=true",
        {
            "ticket": str(i),
            "department": "AB"[i % 2],
            "contact": f"{i}@example.invalid",
        },
    )
rows = []
start = time.time()
for r in (1, 2):
    for dls, fls in [(False, False), (True, False), (False, True), (True, True)]:
        priv = {"names": [idx], "privileges": ["read"]}
        if dls:
            priv["query"] = {"term": {"department": "A"}}
        if fls:
            priv["field_security"] = {"grant": ["department", "ticket"]}
        name = f"enfv-{r}-{int(dls)}{int(fls)}"
        key = api(
            "_security/api_key",
            {
                "name": name,
                "expiration": "10m",
                "role_descriptors": {"review": {"indices": [priv]}},
            },
        )
        h = {"Authorization": "ApiKey " + key["encoded"], "X-Opaque-Id": name}

        def read(h=h):
            return requests.get(es + "/" + idx + "/_search", headers=h, timeout=15)

        try:
            res = read()
            hits = res.json()["hits"]["hits"]
            denied = requests.put(
                es + "/" + idx + "/_create/probe",
                json={"ticket": "probe"},
                headers=h,
                timeout=15,
            )
        finally:
            invalid = api("_security/api_key", {"ids": [key["id"]]}, "DELETE")
        revoked = read()
        rows.append(
            {
                "name": name,
                "privileges": priv,
                "read": res.status_code,
                "hits": [x["_source"] for x in hits],
                "write": denied.status_code,
                "invalidated": key["id"] in invalid["invalidated_api_keys"],
                "retry": revoked.status_code,
            }
        )
        assert (res.status_code, denied.status_code, revoked.status_code) == (
            200,
            403,
            401,
        )
time.sleep(2)
events = []
logs = subprocess.check_output(
    ["docker", "logs", "--since", str(start), net + "es"],
    stderr=subprocess.STDOUT,
    text=True,
)
for line in logs.splitlines():
    try:
        a = json.loads(line)
    except ValueError:
        continue
    if str(a.get("opaque_id", "")).startswith("enfv-"):
        events.append(
            {
                k: a.get(k)
                for k in ["opaque_id", "event.action", "action", "request.name"]
            }
        )
save("access.json", {"cases": rows, "audit": events})
print(len(rows), len(events))
api(idx, method="DELETE")
