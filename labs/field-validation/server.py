from kibana import fleet
from lab import api, net, run, tmp, wait


def policy(name, logs=False):
    return {
        "name": name,
        "namespace": "default",
        "monitoring_enabled": ["logs"] if logs else [],
        "inactivity_timeout": 1209600,
    }


def ensure(name):
    for item in fleet("agent_policies")["items"]:
        if item["name"] == name:
            return item["id"]
    return fleet("agent_policies?sys_monitoring=false", policy(name))["item"]["id"]


def members():
    return fleet("agents")["items"]


def ver(a):
    return (
        a.get("local_metadata", {}).get("elastic", {}).get("agent", {}).get("version")
    )


def enroll(name, version):
    ident = ensure(name)
    key = fleet("enrollment_api_keys", {"policy_id": ident})["item"]["api_key"]

    feed = tmp / "live"
    feed.mkdir(exist_ok=True)
    run(
        name,
        "docker.elastic.co/elastic-agent/elastic-agent:" + version,
        "--user",
        "0",
        "--hostname",
        name,
        "-e",
        "FLEET_ENROLL=1",
        "-e",
        "FLEET_URL=http://fs:8220",
        "-e",
        "FLEET_INSECURE=true",
        "-e",
        "FLEET_ENROLLMENT_TOKEN=" + key,
        "-v",
        net + name + ":/usr/share/elastic-agent/state",
        "-v",
        str(feed) + ":/fixture:ro",
    )


if __name__ == "__main__":
    output = next(x for x in fleet("outputs")["items"] if x["is_default"])
    if output["hosts"] != ["http://es:9200"]:
        fleet(
            "outputs/" + output["id"],
            {
                "hosts": ["http://es:9200"],
                "type": "elasticsearch",
                "name": output["name"],
                "is_default": True,
            },
            "PUT",
        )
    if not fleet("fleet_server_hosts")["items"]:
        fleet(
            "fleet_server_hosts",
            {"name": "enfv", "host_urls": ["http://fs:8220"], "is_default": True},
        )
    fid = ensure("server")
    print("created policy")
    if not any(x["name"] == "enfv-server" for x in fleet("package_policies")["items"]):
        v = "1.6.1"
        print("fleet_server", v)
        fleet(
            "package_policies",
            {
                "name": "enfv-server",
                "namespace": "default",
                "policy_id": fid,
                "package": {"name": "fleet_server", "version": v},
                "inputs": [
                    {"type": "fleet-server", "enabled": True, "streams": [], "vars": {}}
                ],
            },
        )
    token = api(
        "_security/service/elastic/fleet-server/credential/token", method="POST"
    )["token"]["value"]
    run(
        "fs",
        "docker.elastic.co/elastic-agent/elastic-agent:9.5.5",
        "--user",
        "0",
        "-e",
        "FLEET_SERVER_ENABLE=1",
        "-e",
        "FLEET_SERVER_HOST=0.0.0.0",
        "-e",
        "FLEET_SERVER_ELASTICSEARCH_HOST=http://es:9200",
        "-e",
        "FLEET_SERVER_SERVICE_TOKEN=" + token,
        "-e",
        "FLEET_SERVER_POLICY_ID=" + fid,
        "-e",
        "FLEET_SERVER_INSECURE_HTTP=true",
        "-e",
        "FLEET_INSECURE=true",
        "-e",
        "FLEET_URL=http://fs:8220",
    )
    wait(
        lambda: any(
            a["policy_id"] == fid and a["status"] == "online" for a in members()
        ),
        180,
    )
    print("server online")
    for name in ["canary", "control"]:
        enroll(name, "9.5.4")
    wait(lambda: len([a for a in members() if a["status"] == "online"]) >= 3)
    print(
        [
            (
                a.get("policy_revision"),
                ver(a),
                a["local_metadata"]["elastic"]["agent"]["upgradeable"],
            )
            for a in members()
        ]
    )
