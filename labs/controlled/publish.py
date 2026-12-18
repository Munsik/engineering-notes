"""Strip the disposable stack's URLs and preserve IDs used for joins."""

import json

from lab import save, tmp


def publish():
    raw = json.loads((tmp / "events.json").read_text())
    for x in raw["notes-96-ua-notify"]:
        item = x["data"]
        data = json.loads(item.pop("payload_json"))
        for alert in data["alerts"]:
            alert.pop("alert_url", None)
        item["payload"] = data
    assert len(raw["notes-96-ua-notify"]) >= 12
    save("results/events.json", raw)


if __name__ == "__main__":
    publish()
