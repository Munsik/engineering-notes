import time

import requests
from kibana import kb
from lab import docker, es, net, pw, wait

from cluster import save
from identity import test


def tokens_enabled():
    return (
        requests.get(es, auth=("elastic", pw), timeout=10).ok
        and requests.get(kb + "/api/status", auth=("elastic", pw), timeout=12).ok
    )


def switch():
    # Local Docker lab only. Preserve encrypted Kibana state and existing account bindings.
    assert net == "enfv18" and es == "http://127.0.0.1:19600"
    r = requests.post(
        es + "/_security/oauth2/token",
        json={"grant_type": "client_credentials"},
        auth=("elastic", pw),
        timeout=15,
    )
    if r.status_code != 400:
        raise RuntimeError("expected the initial HTTP-only token service to be off")
    save("token-off", r.json())
    docker(
        "exec",
        net + "es",
        "sh",
        "-c",
        'echo "xpack.security.authc.token.enabled: true" >> config/elasticsearch.yml',
    )
    docker("restart", net + "es")
    wait(tokens_enabled, 160)
    time.sleep(8)


def check():
    import identity

    identity.principal = "kibana/notes-managed"
    rows = []
    for enabled in [True, False]:
        print(identity.account(enabled))
        time.sleep(3)
        for i in range(2):
            for name, idx in (
                [
                    ("managed-grant", "ops-allowed"),
                    ("managed-forbid", "ops-denied"),
                    ("ops-control", "ops-denied"),
                ]
                if enabled
                else [("managed-grant", "ops-allowed")]
            ):
                row = test(name, idx)
                print(row)
                rows.append(row)
                save("token-on", rows)


if __name__ == "__main__":
    switch()
    check()
