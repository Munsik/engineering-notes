"""Try a read and a write on both sides of an audit exclusion."""
import secrets


def exercise(call):
    call("PUT", "_cluster/settings", {"persistent": {"xpack.security.audit.enabled": True}})
    call("PUT", "_security/role/ingest_test", {"indices": [
        {"names": ["sample-*", "other-*"], "privileges": ["read", "write"]}]})
    actor = "lab-forwarder"
    call("PUT", "_security/user/" + actor,
         {"password": secrets.token_hex(16), "roles": ["ingest_test"]}, private=True)
    for index in ("sample-a", "other-a"):
        call("PUT", index, {"settings": {"number_of_replicas": 0}})
    key = "xpack.security.audit.logfile.events.ignore_filters.test."
    for i in range(3):
        if i == 1:
            call("PUT", "_cluster/settings", {"persistent": {
                key + "users": [actor], key + "indices": ["sample-*"]}})
        if i == 2:
            call("PUT", "_cluster/settings", {"persistent": {key + "actions": ["indices:data/write/*"]}})
        for index in ("sample-a", "other-a"):
            call("PUT", f"{index}/_doc/{i}?refresh=true", {"phase": i}, status=201, user=actor)
            hits = call("POST", index + "/_search", {"query": {"term": {"phase": i}}}, user=actor)
            assert hits["hits"]["total"] == {"value": 1, "relation": "eq"}
            assert hits["hits"]["hits"][0]["_source"] == {"phase": i}
