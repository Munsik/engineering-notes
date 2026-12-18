from kibana import fleet
from lab import wait
from server import ensure, members


def install():
    version = "2.5.1"
    print("filestream", version)
    name = "canary"
    body = {
        "name": "enfv-files",
        "namespace": "default",
        "policy_id": ensure(name),
        "package": {"name": "filestream", "version": version},
        "inputs": [
            {
                "type": "filestream",
                "enabled": True,
                "streams": [
                    {
                        "enabled": True,
                        "data_stream": {
                            "type": "logs",
                            "dataset": "filestream.filestream",
                        },
                        "vars": {
                            "use_logs_stream": {"value": False, "type": "bool"},
                            "paths": {"value": ["/fixture/*.log"], "type": "text"},
                            "data_stream.dataset": {
                                "value": "enfv.live",
                                "type": "text",
                            },
                            "check_interval": {"value": "1s", "type": "text"},
                        },
                    }
                ],
            }
        ],
    }
    print(fleet("package_policies", body)["item"]["name"])


if __name__ == "__main__":
    install()
    ident = ensure("canary")
    target = fleet("agent_policies/" + ident)["item"]["revision"]
    wait(
        lambda: any(
            a["policy_id"] == ident
            and a.get("policy_revision") == target
            and a["status"] == "online"
            for a in members()
        )
    )
