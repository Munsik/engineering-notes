import datetime
import json
from pathlib import Path

from alerts import iso, k, sample, save, time


def finish():
    last = json.loads(Path("results/explicit.json").read_text())[-1]
    stop = (
        datetime.datetime.fromisoformat(last["schedule"]["custom"]["start"]).timestamp()
        + 165
    )
    states = []
    while time.time() < stop:
        states.append(
            [
                iso(time.time()),
                {
                    x["title"]: x["status"]
                    for x in k("maintenance_window/_find")["maintenanceWindows"]
                },
            ]
        )
        save("window-status", states)
        time.sleep(14)
    save("alerts", sample())
    print("captured")


if __name__ == "__main__":
    finish()
