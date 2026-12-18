import os
import re
import subprocess
import time
from pathlib import Path

from kibana import kb
from lab import api, es, tmp
from server import members, ver

from cluster import save


def main():
    roles = {
        "inventory": {
            "cluster": ["monitor"],
            "applications": [
                {
                    "application": "kibana-.kibana",
                    "privileges": ["feature_fleet.read", "feature_fleetv2.read"],
                    "resources": ["space:default"],
                }
            ],
        }
    }
    out = []
    for rep in (1, 2):
        token = api(
            "_security/api_key",
            {"name": "notes-inventory", "expiration": "10m", "role_descriptors": roles},
        )
        try:
            path = tmp / ("report" + str(rep))
            path.mkdir(exist_ok=True)
            t = time.monotonic()
            proc = subprocess.run(
                ["bash", str(Path("../change/version-inventory.sh").resolve())],
                env={
                    **os.environ,
                    "API_KEY": token["encoded"],
                    "ES_URL": es,
                    "KIBANA_URL": kb,
                },
                cwd=path,
                check=True,
                capture_output=True,
                text=True,
                timeout=45,
            )
            elapsed = round(time.monotonic() - t, 3)
            report = next(path.glob("inventory-*.md")).read_text()
            report = re.sub(r"(?m)^\| [0-9a-f]{12} \|", "| node1 |", report)
            print(rep, proc.returncode, report[:420])
            out.append(
                {
                    "exit": proc.returncode,
                    "seconds": elapsed,
                    "report": report.splitlines(),
                    "fleet_check": sorted(ver(a) for a in members()),
                }
            )
            save("inventory", out)
        finally:
            api("_security/api_key", {"ids": [token["id"]]}, "DELETE")


if __name__ == "__main__":
    main()
