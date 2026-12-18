from alerts import iso, k, save


def extra():
    from report import read

    before = read("windows")
    first = next(x for x in before if x["title"] == "unscoped-0")
    from datetime import datetime

    start = int(
        datetime.fromisoformat(first["schedule"]["custom"]["start"]).timestamp()
    )
    windows = []
    for n, off in enumerate([130, 370]):
        body = {
            "title": "ua-all-" + str(n),
            "enabled": True,
            "schedule": {"custom": {"start": iso(start + off), "duration": "90s"}},
            "scope": {"alerting_v2": {"enabled": True}},
        }
        r = k("maintenance_window", body)
        windows.append({**body, "returned_scope": r.get("scope")})
        print(windows[-1])
    save("explicit", windows)


if __name__ == "__main__":
    extra()
