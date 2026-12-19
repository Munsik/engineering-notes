"""Test counts with synthetic audit documents only. No login attempts."""


def exercise(call):
    fields = ["user.name", "event.action", "source.ip", "elasticsearch.audit.opaque_id",
              "elasticsearch.audit.request.id", "elasticsearch.audit.layer", "elasticsearch.audit.action"]
    body = {"settings": {"number_of_shards": 1, "number_of_replicas": 0},
            "mappings": {"properties": {k: {"type": "keyword"} for k in fields}}}
    call("PUT", "group-demo", body)
    for i in range(11):
        data = {"user.name": "reviewer", "event.action": "authentication_failed",
                "source.ip": f"192.0.2.{1 + i % 2}",
                "elasticsearch.audit.opaque_id": "kibana:application:security_login" if i < 8 else None}
        call("PUT", f"group-demo/_doc/{i}", data, status=201)
    for i, k in enumerate(["joined", None]):
        for j, (layer, event, user) in enumerate([("security_config_change", "change_enable_user", "target"),
                                                  ("transport", "access_granted", "actor" if k else "other")]):
            data = {"elasticsearch.audit.layer": layer, "event.action": event, "user.name": user,
                    "elasticsearch.audit.request.id": k, "elasticsearch.audit.action": "cluster:admin/xpack/security/test"}
            call("PUT", f"group-demo/_doc/v{i}{j}", data, status=201)
    call("POST", "group-demo/_refresh")

    def check(q, values):
        response = call("POST", "_query", {"query": q})
        assert response["values"] == values, response

    failed = 'FROM group-demo | WHERE event.action == "authentication_failed"'
    check(failed + " | STATS failures = COUNT(*) BY user.name, source.ip | SORT source.ip"
          " | KEEP user.name, source.ip, failures", [["reviewer", "192.0.2.1", 6], ["reviewer", "192.0.2.2", 5]])
    check(failed + ' | EVAL via_kibana_login = elasticsearch.audit.opaque_id LIKE "*kibana:application:security_login*"'
          " | STATS failures = COUNT(*), sources = COUNT_DISTINCT(source.ip),"
          " kibana_login = COUNT(CASE(via_kibana_login, 1, null)) BY user.name"
          " | WHERE failures > 10 | KEEP user.name, failures, sources, kibana_login", [["reviewer", 11, 2, 8]])
    select = ('(elasticsearch.audit.layer == "security_config_change" OR (event.action == "access_granted"'
              ' AND elasticsearch.audit.action LIKE "cluster:admin/xpack/security/*"))')
    group = (' | EVAL change = CASE(elasticsearch.audit.layer == "security_config_change", event.action),'
             ' target = CASE(elasticsearch.audit.layer == "security_config_change", user.name),'
             ' actor = CASE(event.action == "access_granted", user.name)'
             ' | STATS change = VALUES(change), target = VALUES(target), actor = VALUES(actor)'
             ' BY elasticsearch.audit.request.id | WHERE change IS NOT NULL'
             ' | SORT elasticsearch.audit.request.id NULLS LAST'
             ' | KEEP elasticsearch.audit.request.id, change, target, actor')
    match = ["joined", "change_enable_user", "target", "actor"]
    check("FROM group-demo | WHERE " + select + group, [match, [None, "change_enable_user", "target", "other"]])
    check("FROM group-demo | WHERE elasticsearch.audit.request.id IS NOT NULL AND " + select + group, [match])
