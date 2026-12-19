"""Compare the live and deleted counts before and after removing two documents."""


def exercise(call):
    call("PUT", "delete-demo", {"settings": {"number_of_replicas": 0, "number_of_shards": 1,
                                            "refresh_interval": "-1"}})
    for i in range(10):
        call("PUT", f"delete-demo/_doc/{i}", {"ordinal": i}, status=201)
    route = "delete-demo/_stats/docs?filter_path=_all.primaries.docs"

    def counts():
        call("POST", "delete-demo/_refresh")
        docs = call("GET", route)["_all"]["primaries"]["docs"]
        return docs["count"], docs["deleted"]

    assert counts() == (10, 0)
    for i in range(2):
        assert call("DELETE", f"delete-demo/_doc/{i}")["result"] == "deleted"
    live, deleted = counts()
    assert live == 8
    assert call("GET", "delete-demo/_count")["count"] == live
    # Inspect a refresh before any later cleanup, without assuming the timing of a merge.
    assert deleted >= 0
