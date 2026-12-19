"""Record incremental file counts around two consecutive force merge requests."""


def exercise(call):
    call("PUT", "_snapshot/lab", {"type": "fs", "settings": {"location": "isolated"}})
    call("PUT", "segments", {"settings": {"number_of_replicas": 0, "number_of_shards": 1,
                                        "refresh_interval": "-1"}})
    for i in range(4):
        call("PUT", f"segments/_doc/{i}?refresh=true", {"ordinal": i}, status=201)
    call("PUT", "segments/_settings", {"index.blocks.write": True})

    def snapshot(name, merged):
        r = call("GET", "segments/_stats/segments?filter_path=_all.primaries.segments.count")
        count = r["_all"]["primaries"]["segments"]["count"]
        assert count == 1 if merged else count > 1
        r = call("PUT", f"_snapshot/lab/{name}?wait_for_completion=true",
                 {"indices": "segments", "include_global_state": False})
        assert r["snapshot"]["state"] == "SUCCESS"
        r = call("GET", f"_snapshot/lab/{name}/_status?filter_path=snapshots.stats")
        stats = r["snapshots"][0]["stats"]
        assert stats["total"]["size_in_bytes"] > 0
        return stats["incremental"]["size_in_bytes"]

    assert snapshot("initial", False) > 0
    assert snapshot("unchanged", False) == 0
    for name in ("merged", "repeated"):
        call("POST", "segments/_forcemerge?max_num_segments=1")
        size = snapshot(name, True)
        if name == "merged":
            assert size > 0
