"""Reopen immutable evidence from a full checkout. This is not a prose validator."""
import csv
from collections import Counter
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REVIEW = ROOT / "planning/reviews/evidence-103"


def read(name):
    with (REVIEW / (name+".tsv")).open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def archived():
    counts = Counter()
    names = set()
    files = {}
    for row in read("records"):
        path, ref = row["path"], row["ref"]
        assert re.fullmatch(r"[a-f0-9]{40}", ref) and path.startswith("labs/") and ".." not in Path(path).parts
        def git(*args):
            return subprocess.check_output(["git", *args],cwd=ROOT).decode()
        obj = git("rev-parse",ref+":"+path).strip()
        assert obj == row["git_blob"], path
        s = git("cat-file","blob",obj)
        lines = s.strip().splitlines()
        kind = row["structure"]
        if kind in ("array","object"):
            value = json.loads(s)
            assert isinstance(value, list if kind == "array" else dict)
            n = len(value)
        elif kind == "json-lines":
            value = [json.loads(line) for line in lines]
            n = len(value)
        else:
            assert kind in ("table-lines-without-header","text-lines")
            value = lines
            n = len(lines) - int(kind == "table-lines-without-header")
        assert n == int(row["count"]), path
        counts[row["kind"]] += 1
        names.update(row["articles"].split(","))
        files.setdefault(path,[]).append(value)
    assert names == {r["slug"] for r in read("matrix")[:68]}
    print("Referenced artifacts",dict(counts),len(names),"articles")
    return files


def trials(files):
    def one(path):
        record, = files["labs/"+path]
        return record

    for run in (1,2):
        readiness = one(f"editorial-103/readiness/run{run}.jsonl")
        assert len(readiness)==43
        states = {r["step"]:r for r in readiness}
        if run == 1:
            requests = [(r["method"],r["route"],r["body"],r["status"]) for r in readiness]
        assert requests == [(r["method"],r["route"],r["body"],r["status"]) for r in readiness]
        assert [states[k]["status"] for k in ("new_write","same_generation","restored_write")] == [400,400,201]
        assert states["primary-true"]["result"]["_shards"]["failed"] == 1
        assert states["primary-false"]["status"]==503
        assert states["complete-true"]["result"]["hits"]["total"]["value"]==2
        changes = one(f"replay/results/objects{run}.json")
        assert [x["status"] for x in changes if x.get("step")=="drift"] == [0,1,0]
        assert sum("HTTP 409" in x.get("out","") for x in changes)==1
        audit = one(f"editorial-103/audit/run{run}.ndjson")
        assert len(audit)==22 and audit[0][5]["version"]["number"]=="9.6.0"
        assert len(one(f"editorial-103/audit/run{run}.events.json"))==34
        for kind in ("balanced","throughput","scale","latency","memory","persisted","kafka"):
            for hold in ([0] if kind in ("throughput","scale","latency") else [0,10]):
                row = one(f"field-validation/samples/{kind}-{run}-{hold}.json")
                assert (row["kind"],row["round"],row["hold"]) == (kind,run,hold)
                assert row["total"] == row["unique"] == row["n"] == 16000
                assert not row["missing"] and not row["extra"]
        batch = one(f"replay/results/ml{run}.json")
        assert len(batch["cases"]) == 16 and batch["incident"] == 492
        assert len(batch["cases"]["11"]["forecast"])==6
        assert round(batch["cases"]["11"]["forecast"][-1]["forecast_prediction"],2)==149.29
        assert [batch["cases"][k]["other25"] for k in ("06base","06")] == [3,0]
        for job in batch["cases"].values():
            assert job["stats"]["state"]=="closed"
            records=job["records"].get("records",[])
            assert len(records)==job["records"]["count"]
            focus = batch["start"]+3600000*batch["incident"]
            assert max((x["record_score"] for x in records if x["timestamp"]==focus),default=0)==job["score"]

        access = one(f"replay/results/access{run}.json")
        assert [sorted(v["docs"]) for v in access["matrix"]]==[["0","2"],["0","1","2","3"]]
        assert all(v["status"]==200 and v["after_invalidate"]==401 for v in access["matrix"])
        assert access["service_key"] == {"create":200,"before":200,"delete_with_token":400,
                                        "after_delete":200,"after_revoke":401}
        assert [v[1] for v in access["expiry"]][-2:]==[200,401]
        custom=one(f"replay/results/custom{run}.json")
        assert [list(row.values()) for row in custom["rows"]]==[[False],[False,True],[False,True,False]]
        major=one(f"replay/results/major{run}.json")
        assert major["same_uuid"] and major["after"]["seq"]==list(range(12))
        failures=one(f"replay/results/failure{run}.json")
        assert failures["sent"]==300 and failures["failure_store_used"]==60
        assert failures["reindex"]["created"]==60 and failures["after"]["data_stream_docs"]==300
        assert failures["after"]["docs_with_user.name"]==270
        counter=one(f"ops-checks/results/counter{run}.json")
        assert counter["original"]["values"]==counter["guarded"]["values"]
        assert [x[-1] for x in counter["guarded"]["values"]]==[3,None]
        expressions=one(f"replay/results/language{run}.json")
        assert len(expressions)==7 and len(set(expressions["bool"]))==677
        assert all(sorted(values)==sorted(expressions["bool"]) for values in expressions.values())
        ml=one("repeat-96/ech-ml.json")[run-1]
        assert len(ml[0]["jobs"])==5 and all(
            j["data_counts"]["processed_record_count"]==4032 for j in ml[0]["jobs"])
        assert [x["count"] for x in ml[1:]]==[12,4,1,3,5]
        assert all(x["count"]==len(x["records"]) for x in ml[1:])
        sample=one(f"replay/results/web{run}.json")["jobs"]["advanced"]["top"]
        assert sample["count"]==118 and len(sample["records"])==5
        top=sample["records"]
        assert round(top[0]["record_score"],2)==99.62
        assert (top[-1]["timestamp"],top[-1]["detector_index"])==(1797069600000,0)
        assert round(top[-1]["record_score"],2)==[77.05,84.74][run-1]
        assert sum(v["record_score"] >= 80 for v in top)==[4,5][run-1]
        restart=one("repeat-96/local-restart.json")["rounds"][run-1]
        assert [[p["status"] for p in q["probes"]] for q in restart["search"]]==[
            [200,200],[200,400],[200,200]]
        assert all(restart["restored"][k]["count"]["response"]["count"]==800
                   for k in ("protected","single"))
        verdict=one(f"replay/results/verdict{run}.json")
        assert verdict["response"]["values"] == [[5,3,2,2,"mix",60,66.7,40],[2,0,0,None,"pending",0,None,100]]
        remote = one("repeat-96/local-remote.json")["runs"][run-1]["copies"]
        assert [(x["response"]["created"],x["response"]["version_conflicts"])
                for x in remote] == [(4500,0),(0,4500)]

    udp = one("editorial-103/udp/counts.json")
    assert len(udp["runs"])==2
    for run in udp["runs"]:
        assert [(v["actual"],len(v["sent"]),len(v["read"]),v["after"]-v["before"]) for v in run] == [
            (8192,64,9,55),(262144,64,64,0)]
    print("Request sequences, drift, audit, delivery, ML and receive queue records checked")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    trials(archived())
