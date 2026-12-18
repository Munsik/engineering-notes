import requests
from kibana import kb
from lab import pw

from cluster import save
from identity import install, test


def setup():
    r = requests.post(
        kb + "/internal/security/service_account",
        auth=("elastic", pw),
        headers={
            "kbn-xsrf": "test",
            "elastic-api-version": "1",
            "x-elastic-internal-origin": "Kibana",
        },
        json={"name": "notes-managed", "roles": ["ops-writer"]},
        timeout=30,
    )
    if not r.ok:
        raise RuntimeError(r.status_code, r.text[:280])
    print("created", r.status_code)


def execute():
    import identity

    identity.principal = "kibana/notes-managed"
    for name, idx in [
        ("managed-grant", "ops-allowed"),
        ("managed-forbid", "ops-denied"),
    ]:
        install(name, idx, True)
    rows = []
    for i in range(2):
        for name, idx in [
            ("managed-grant", "ops-allowed"),
            ("managed-forbid", "ops-denied"),
            ("ops-control", "ops-denied"),
        ]:
            a = test(name, idx)
            print(a)
            rows.append(a)
            save("roles", rows)
    print(identity.account(False))
    for i in range(2):
        a = test("managed-grant", "ops-allowed")
        print(a)
        rows.append(a)
        save("roles", rows)


if __name__ == "__main__":
    setup()
    execute()
