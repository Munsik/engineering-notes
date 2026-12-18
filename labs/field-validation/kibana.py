import secrets

import requests

from lab import api, pw, run, wait

kb = "http://127.0.0.1:15601"


def fleet(path, body=None, method=None):
    res = requests.request(
        method or ("GET" if body is None else "POST"),
        kb + "/api/fleet/" + path,
        auth=("elastic", pw),
        headers={"kbn-xsrf": "enfv"},
        json=body,
        timeout=180,
    )
    if not res.ok:
        raise ValueError(path, res.status_code, res.text[:240])
    return res.json()


if __name__ == "__main__":
    token = api("_security/service/elastic/kibana/credential/token", method="POST")[
        "token"
    ]["value"]
    run(
        "kb",
        "docker.elastic.co/kibana/kibana:9.6.0",
        "-p",
        "127.0.0.1:15601:5601",
        "-e",
        'ELASTICSEARCH_HOSTS=["http://es:9200"]',
        "-e",
        "ELASTICSEARCH_SERVICEACCOUNTTOKEN=" + token,
        "-e",
        "XPACK_ENCRYPTEDSAVEDOBJECTS_ENCRYPTIONKEY=" + secrets.token_hex(24),
        "-e",
        "XPACK_SECURITY_ENCRYPTIONKEY=" + secrets.token_hex(24),
        "-e",
        "TELEMETRY_ENABLED=false",
        "-e",
        "NODE_OPTIONS=--max-old-space-size=1400",
    )
    wait(lambda: requests.get(kb + "/api/status", auth=("elastic", pw)).ok, 240)
    print("ready")
    print(list(fleet("setup", {})))
    print([(x["id"], x["hosts"]) for x in fleet("outputs")["items"]])
    print([(x["id"], x["name"]) for x in fleet("agent_policies")["items"]])
