"""Test allowed, forbidden, disabled and unassigned executions with synthetic data."""

from lab import api, wait

from alerts import k
from cluster import save

principal = "kibana/notesops"


def account(enabled):
    return api(
        "_security/service/" + principal,
        {"roles": ["ops-writer"], "enabled": enabled},
        "PUT",
    )


def install(name, target, assigned):
    settings = 'settings:\n  run_as: "' + principal + '"\n' if assigned else ""
    yaml = (
        """version: "1"
name: NAME
enabled: true
{{settings}}triggers:
  - type: manual
steps:
  - name: write
    type: elasticsearch.request
    with:
      method: POST
      path: /TARGET/_doc
      body:
        marker: NAME
""".replace("NAME", name)
        .replace("{{settings}}", settings)
        .replace("TARGET", target)
    )
    return k("workflows/workflow", {"id": name, "yaml": yaml})


def count(idx):
    return api(idx + "/_count")["count"]


def test(name, idx):
    a = {"workflow": name, "before": count(idx)}
    try:
        r = k("workflows/workflow/" + name + "/run", {"inputs": {}})
    except RuntimeError as e:
        a.update(http=e.args[1], message=e.args[2][:280], after=count(idx))
        return a

    def find():
        hits = api(
            ".workflows-executions*/_search",
            {
                "query": {"term": {"id": r["workflowExecutionId"]}},
                "_source": ["status", "error.message"],
            },
        )["hits"]["hits"]
        if hits and hits[0]["_source"]["status"] in (
            "failed",
            "completed",
            "cancelled",
        ):
            return hits[0]["_source"]

    x = wait(find, 65)
    api(idx + "/_refresh", method="POST")
    return {**a, "execution": x, "after": count(idx)}


if __name__ == "__main__":
    api(
        "_security/role/ops-writer",
        {"indices": [{"names": ["ops-allowed"], "privileges": ["create_doc"]}]},
        "PUT",
    )
    print(account(True))
    for idx in ["ops-allowed", "ops-denied"]:
        api(idx, {}, "PUT")
    for name, idx in [
        ("ops-grant", "ops-allowed"),
        ("ops-forbid", "ops-denied"),
        ("ops-control", "ops-denied"),
    ]:
        install(name, idx, name != "ops-control")
    rows = []
    for i in range(2):
        for name, idx in [
            ("ops-grant", "ops-allowed"),
            ("ops-forbid", "ops-denied"),
            ("ops-control", "ops-denied"),
        ]:
            a = test(name, idx)
            print(a)
            rows.append(a)
            save("es-only", rows)
    print(account(False))
    for i in range(2):
        a = test("ops-grant", "ops-allowed")
        print(a)
        rows.append(a)
        save("es-only", rows)
