"""Synthetic deployment evidence only. No HTTP requests or Elasticsearch node."""
import json

candidate = {"processors": [{"set": {"field": "tagged", "value": "new"}}]}
old = {"processors": [{"set": {"field": "tagged", "value": "old"}}]}
for case, put, stored, tag, expected in (
    ("normal", 200, candidate, "new", True),
    ("rejected", 400, old, "old", False),
    ("missing", 200, candidate, None, False),
    ("changed", 200, old, "old", False),
    ("recovered", 200, candidate, "new", True),
):
    source = {"msg": "ok"}
    result = dict(source)
    if tag is not None:
        result["tagged"] = tag
    baseline = result.get("msg") == source["msg"]
    proceed = baseline and put == 200 and stored == candidate and result.get("tagged") == "new"
    print(json.dumps(dict(case=case, pipeline="example", input=source, put=put,
                          stored=stored, output=result, baseline=baseline,
                          proceed=proceed, expected=expected), sort_keys=True))
    if proceed != expected:
        raise SystemExit(case)
