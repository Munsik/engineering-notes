"""Check the saved API responses against expected outcomes, not elapsed time."""
from pathlib import Path
import json
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def verify(rows):
    data = {r["step"]: r for r in rows}
    require(len(data) == len(rows) == 43, "missing or repeated step")
    def result(step):
        return data[step]["result"]
    exceptions = dict(old_write=201, new_write=400, same_generation=400,
                      restored_write=201, insert=201, add_missing=201)
    exceptions["primary-false"] = 503
    for step, row in data.items():
        require(row["status"] == exceptions.get(step, 200), step)
    require(result("version")["version"]["number"] == "9.6.0", "version")
    require(result("license")["license"]["type"] == "basic", "license")
    for index, field in enumerate(("keyword", "long", "keyword"), 1):
        mapping = result("fields")[f"auditroll-{index:06d}"]["mappings"]
        require(mapping["amount"]["mapping"]["amount"]["type"] == field, index)
    for step in ("old_write","old_after_template","new_write","same_generation","restored_write"):
        row = data[step]
        require((row["method"],row["route"],row["body"]) ==
                ("PUT","auditroll/_doc/1?refresh=true",{"amount":"pending"}),step)
    for step in ("new_write","same_generation"):
        require(result(step)["error"]["type"] == "document_parsing_exception",step)
    require(result("counts")["_shards"]["failed"] == 0, "alias shards")
    buckets = result("counts")["aggregations"]["per_index"]["buckets"]
    require({b["key"]:b["doc_count"] for b in buckets} ==
            {"auditroll-000001":1,"auditroll-000003":1},"alias count")
    for phase, color, role, hits in [
        ("baseline","green","",1), ("replica","yellow","r",1),
        ("primary","red","p",1), ("restored","green","",1), ("complete","green","",2)
    ]:
        report = result(phase+"-health")
        require(not report["timed_out"] and report["status"] == color and
                report["unassigned_shards"] == int(bool(role)), phase)
        missing = [s["prirep"] for s in result(phase+"-shards") if s["state"]=="UNASSIGNED"]
        require(missing == list(role),phase)
        for partial in ("true","false"):
            step = phase+"-"+partial
            require(data[step]["route"] == "auditread-*/_search?allow_partial_search_results="+partial
                    and data[step]["body"] == {"query":{"match_all":{}},"track_total_hits":True,"size":0}, step)
            answer = result(step)
            if step == "primary-false":
                require("missing shards" in answer["error"]["caused_by"]["reason"],step)
                continue
            require(answer["_shards"]["failed"] == int(role=="p") and not answer["timed_out"]
                    and answer["hits"]["total"] == {"value":hits,"relation":"eq"},step)
    require(result("explain")["node_allocation_decisions"][0]["deciders"][0]["decider"]=="filter","constraint")


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent
    signatures = []
    for n in (1,2):
        rows = [json.loads(s) for s in (path/f"run{n}.jsonl").read_text().splitlines()]
        verify(rows)
        signatures.append([(r["step"],r["method"],r["route"],r["body"],r["status"]) for r in rows])
    require(signatures[0]==signatures[1],"non-identical requests or status changes")
    print("Two runs of 43 calls. Same inputs and statuses. Mapping, alias, shard and exact hit assertions passed.")
