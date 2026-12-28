"""Synthetic policy scope only. No Kibana requests, KQL execution or delivery."""
import json

tag = "notes-96-route"
both = [tag, "ops"]
for case, labels, routes, policy, kql_matches, expected in [
    ("baseline", ["notes-96"], [tag], [tag], None, True),
    ("one_shared", ["notes-96"], [tag], both, None, True),
    ("label_only", ["notes-96", tag], [], both, None, False),
    ("condition_false", ["notes-96"], [tag], both, False, False),
    ("condition_true", ["notes-96"], [tag], both, True, True),
    ("unscoped", ["notes-96"], [tag], [], None, True),
]:
    tag_match = not policy or bool(set(routes).intersection(policy))
    in_scope = tag_match and kql_matches is not False
    if in_scope != expected:
        raise ValueError(case)
    print(json.dumps(dict(case=case, rule_tags=labels, routing_tags=routes,
                          policy_tags=policy, kql_matches=kql_matches,
                          expected=expected, in_scope=in_scope)))
