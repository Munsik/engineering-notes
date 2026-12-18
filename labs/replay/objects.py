"""Execute the repository's scripts in disposable spaces. Do not log API keys."""

import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import requests
from kibana import kb
from lab import api, pw, save, tmp


def k(path, body=None, method=None, space=""):
    url = kb + ("/s/" + space if space else "") + "/api/" + path
    r = requests.request(
        method or ("GET" if body is None else "POST"),
        url,
        auth=("elastic", pw),
        json=body,
        headers={"kbn-xsrf": "lab"},
        timeout=60,
    )
    if not r.ok:
        raise ValueError(path, r.status_code, r.text[:360])
    return r.json() if r.text else {}


def trial(r, token):
    src = "replay-source-" + str(r)
    dst = "replay-target-" + str(r)
    work = tmp / (src + "-fixed")
    shutil.copytree("../change/dashboards-as-code", work, dirs_exist_ok=True)
    out = []
    for s in [src, dst]:
        k("spaces/space", {"id": s, "name": s})
        (work / "environments" / f"{s}.env").write_text("SPACE=" + s + "\n")
    try:

        def call(s, script, *args, expected=0):
            path = (
                Path("../change/kibana-objects/" + script + ".sh").resolve()
                if "saved-objects" in script
                else work / "scripts" / (script + ".sh")
            )
            t = time.monotonic()
            p = subprocess.run(
                ["bash", str(path), *args],
                cwd=work,
                env={
                    **os.environ,
                    "SPACE": s,
                    "KIBANA_URL": kb,
                    "KIBANA_API_KEY": token,
                },
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
            msg = re.sub(r"updated_by=\S+", "updated_by=redacted", p.stdout.strip())
            item = {
                "step": script,
                "space": s,
                "status": p.returncode,
                "ms": round(1000 * (time.monotonic() - t), 2),
                "out": msg[:580],
            }
            print(item)
            out.append(item)
            save("results/objects" + str(r) + ".json", out)
            if p.returncode != expected:
                raise ValueError(item)

        k(
            "data_views/data_view",
            {"data_view": {"title": "replay-events-*", "id": "replay-view"}},
            space=src,
        )
        call(src, "export-saved-objects", "index-pattern", "views.ndjson")
        for _ in range(2):
            call(dst, "import-saved-objects", "views.ndjson")
            views = k("data_views", space=dst)["data_view"]
            out.append({"titles": [v["title"] for v in views]})
        id = "web-logs-overview"
        call(src, "deploy", src)
        call(src, "export", id, src)
        call(dst, "deploy", dst, expected=1)
        assert "HTTP 409" in out[-1]["out"]
        dest = id + "-" + dst
        (work / "dashboards" / (id + ".json")).rename(
            work / "dashboards" / (dest + ".json")
        )
        id = dest
        call(dst, "deploy", dst)
        call(dst, "verify", dst)
        call(dst, "drift", dst)
        doc = k("dashboards/" + id, space=dst)["data"]
        if doc.get("access_control") == {"access_mode": "default"}:
            del doc["access_control"]
        doc["title"] += " changed"
        k("dashboards/" + id, doc, "PUT", dst)
        call(dst, "drift", dst, expected=1)
        call(dst, "deploy", dst)
        call(dst, "verify", dst)
        call(dst, "drift", dst)
    finally:
        for s in (dst, src):
            k("spaces/space/" + s, method="DELETE")


if __name__ == "__main__":
    for r in [1, 2]:
        key = api("_security/api_key", {"name": "replay", "expiration": "10m"})
        try:
            trial(r, key["encoded"])
        finally:
            api("_security/api_key", {"ids": [key["id"]]}, "DELETE")
