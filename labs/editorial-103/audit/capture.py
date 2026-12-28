"""Capture only allowlisted audit fields on the disposable node."""
import json
import time


def collect(docker, cid, out):
    time.sleep(2)
    raw = docker("logs", cid)
    events = []
    for line in raw.splitlines():
        if not line.startswith("{"):
            continue
        e = json.loads(line)
        if e.get("user.name") != "lab-forwarder" or e.get("event.action") != "access_granted":
            continue
        events.append({k: e[k] for k in ("event.action", "action", "indices", "opaque_id",
                                       "user.name", "request.id") if k in e})
    assert events, "No matching events"
    out.with_suffix(".events.json").write_text(json.dumps(events, indent=2) + "\n")
