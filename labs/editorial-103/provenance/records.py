"""Reopen immutable evidence from a full checkout. This is not a prose validator."""
import csv
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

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
        for key, failures in (("replica-true", 0), ("primary-true", 1)):
            row = states[key]
            assert row["status"] == 200 and row["body"]["size"] == 0
            assert row["result"]["hits"]["total"] == {"value": 1, "relation": "eq"}
            assert row["result"]["hits"]["hits"] == []
            assert row["result"]["_shards"]["failed"] == failures
        yellow = one(f"operations/yellow-write/raw/run{run}.jsonl")
        assert len(yellow) == 19
        by_step = {row["step"]: row for row in yellow}
        assert len(by_step) == 19
        writes = [by_step["write_" + count] for count in ("all", "1")]
        assert [w["status"] for w in writes] == [503, 201]
        assert writes[0]["body"] == writes[1]["body"] == {"n": 1}
        assert writes[1]["result"]["_shards"] == {"total": 2, "successful": 1, "failed": 0}
        assert [by_step[key]["result"]["count"] for key in ("count_all", "count_1", "final")] == [0, 1, 1]
        assert by_step["yellow"]["result"]["status"] == by_step["after"]["result"]["status"] == "yellow"
        assert by_step["report"]["result"]["indicators"]["shards_availability"]["status"] == "green"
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
        five, quarter, hour, skipped, dual = (sorted(x["records"], key=lambda row: row["timestamp"]) for x in ml[1:])
        for group in (five, quarter, hour, skipped, dual):
            assert all(row["is_interim"] is False for row in group)
        start = 1797444000000
        assert [row["timestamp"] for row in five] == [start+300000*j for j in range(12)]
        samples = [row["actual"][0] for row in five]
        assert samples == [200,207,203,60,56,52,59,55,51,58,54,50]
        for group, steps, peak in [(five,1,94.89),(quarter,3,94.89),(hour,12,92.49)]:
            assert round(max(row["record_score"] for row in group),2) == peak
            for i, row in enumerate(group):
                assert row["timestamp"] == start+i*steps*300000
                assert abs(row["actual"][0]-sum(samples[i*steps:(i+1)*steps])/steps) < 1e-8
        assert [(r["detector_index"],round(r["actual"][0],2)) for r in sorted(
            dual,key=lambda x:x["detector_index"]) if r["timestamp"]==start] == [(0,203.33),(1,26)]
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


def scoring_and_alerts(files):
    """Recreate requests in memory, then re-count the retained ID sets and alert events."""
    import runpy

    folder = ROOT / "labs/search/rag-eval"
    setup = runpy.run_path(str(folder / "build.py"))
    for name in ("setup", "workflows"):
        expected = (folder / (name+".console")).read_text()
        assert "\n".join(setup[name]()) == expected, name
    for name in ("rejudge", "rejudge-grounded"):
        template = (folder / "workflows" / (name + ".yaml")).read_text()
        assert 'judge_model: "{{ steps.judge.output.metadata.usage.connectorId }}"' in template
        assert 'requested_connector_id: "{{ inputs.judge_connector_id }}"' in template
        assert 'connector-id: "{{ inputs.judge_connector_id }}"' in template
        assert "temperature: 0" in template
    corpus, questions = setup["CORPUS"], setup["QUESTIONS"]
    original = runpy.run_path(str(folder.parent / "retrieval-layer/corpus.py"))
    assert original["DOCS"] == corpus["docs"] and json.loads(json.dumps(original["QUERIES"])) == corpus["queries"]
    regenerated = [dict(doc_id=d["id"], section=n, title=d["title"], heading=t,
                        category=d["category"], audience=d["audience"], updated=d["updated"], text=b)
                   for d in original["DOCS"] for n,t,b in original["sections"](d)]
    assert regenerated == corpus["sections"]
    docs = {d["id"] for d in corpus["docs"]}
    sections = {f'{s["doc_id"]}#{s["section"]}' for s in corpus["sections"]}
    assert len(docs) == len(corpus["docs"]) == 18
    assert docs == {s["doc_id"] for s in corpus["sections"]}
    assert len(sections) == len(corpus["sections"]) == 65
    ids = {q["qid"] for q in questions}
    assert len(questions) == len(ids) == 36
    assert ids == {f"q{i:02}" for i in range(1,31)} | {f"u{i:02}" for i in range(1,7)}
    refs = []
    for q in questions:
        assert q["reference"] and q["question"]
        if q["qid"].startswith("q"):
            assert q["kind"] == "answerable" and q["relevant"] and q["must"]
            refs.extend(q["relevant"])
        else:
            assert q["kind"] == "unanswerable" and not (q["relevant"] or q["must"])
    assert len(refs) == 35 and len(set(refs)) == 30 and set(refs) <= sections

    result, = files["labs/search/rag-eval/results/ech-9.6.0.json"]
    assert result["rejudge_reference_rubric_correct_of_36"]["base-1"]["sonnet5"] == [33,34,33,32]
    scores = result["grounded_rubric_correct_of_36"]
    def rejected(values):
        assert len(set(values)) == len(values) and set(values) <= ids
        return set(values)
    for run, expected in [
            ("base-1", [(30,35),(29,34),(30,35)]),
            ("flashlite-1", [(34,35),(35,34),(34,35)])]:
        wrong = rejected(result["hand_labels"]["correctness"][run]["incorrect"])
        unsupported = rejected(result["hand_labels"]["attribution"][run]["unsupported"])
        actual = []
        for prefix, model in [("sonnet5","sonnet5"), ("gpt","gpt-5.2"), ("gemini","gemini-3.0-flash")]:
            flags, = [rejected(v) for k,v in result["grounded_incorrect_sets"].items()
                      if k.startswith(run+" "+prefix)]
            reported = scores[run][model]
            accepted = len(ids) - len(flags)
            assert reported == ([accepted] * (3 if run=="base-1" else 2) if prefix=="sonnet5" else accepted)
            actual.append(tuple(len(ids) - len(flags ^ label) for label in (wrong, unsupported)))
        assert actual == expected
        # Hold the same human labels fixed across scoring methods, where both sets survive.
        group = "base" if run == "base-1" else "flash"
        baseline = []
        for tag, model in [("gpt","gpt-5.2"), ("gemini","gemini-3.0-flash")]:
            flags = rejected(result["rejudge_incorrect_sets"][f"reference {tag} {group}"])
            assert len(ids)-len(flags) == result["rejudge_reference_rubric_correct_of_36"][run][model]
            if group == "base":
                assert "q17" in flags
            baseline.append((len(ids)-len(flags ^ wrong), len(ids)-len(flags ^ unsupported)))
        assert baseline == ([(30,29),(21,26)] if group=="base" else [(35,34),(30,29)])
        print(run, "reference-only: GPT and Gemini", baseline)
        print(run, "agreement out of 36 (correctness, attribution)", actual)
    assert [scores["norerank-1"][model] - initial for model, initial in
            [("sonnet5",31),("gpt-5.2",30),("gemini-3.0-flash",29)]] == [-1,3,0]

    traces, = files["labs/search/agent-traces/results/ech-9.6.0.json"]
    recheck, = files["labs/search/agent-traces/results/recheck-9.6.0.json"]
    normal = traces["normal_runs_3_days"]
    tokens = normal["tokens"]
    assert tokens["input"] + tokens["output"] == tokens["total"] == 3116482
    assert tokens["total"] == result["tokens_from_workflows_step_executions"]["ai.agent (answer, haiku 4.5 + flash-lite)"]["sum_total"]
    calls = result["step_counts_by_connector"]
    assert calls["rag-eval ai.agent haiku"] + calls["rag-eval ai.agent flash-lite"] == 184
    assert result["tokens_from_workflows_step_executions"]["ai.agent (answer, haiku 4.5 + flash-lite)"]["n"] == 146
    assert normal["chat haiku 4.5"] + normal["chat gemini 3.1 flash-lite"] == tokens["chat_spans"] == 462
    dashboard = traces["dashboard"]
    assert (dashboard["tool_spans"], dashboard["tool_errors"]) == (186,2)
    assert f'{1-dashboard["tool_errors"]/dashboard["tool_spans"]:.1%}' == dashboard["tool_success_rate"]
    assert [traces["error_tests"]["string for integer #"+str(i)]["tool_span"] for i in (1,2)] == ["none","none"]
    assert len(recheck["rules"]) == 2
    for rule in recheck["rules"]:
        events = rule["events"]
        initial = rule["first_window"]
        assert (initial["runs"],initial["created"],initial["active"]) == (5,1,5)
        assert events["created"] == events["recovered"] == 1
        original = traces["rules"]["recovery"][rule["rule"]]
        assert events["active"] == original["active-instance"]
        assert rule["alert"]["start"] == original["start"]
        assert rule["alert"]["end"] == original["recovered"]
    print("RAG fixtures, generated requests, token totals and retained alert summaries verified")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    inputs = archived()
    trials(inputs)
    incident = ROOT / "labs/operations/incident-evidence"
    for check in ("check.py", "check_search.py"):
        subprocess.run([sys.executable, "-B", str(incident / check)], check=True, cwd=ROOT)
    old, = inputs["labs/ops-checks/results/offline.json"]
    for capture in old:
        assert len(capture["status"]) == 37
        assert [r for r in capture["status"] if not r.endswith(" 200")] == ["allocation_explain 400"]
        assert all(capture["bytes"][r.split()[0] + ".txt"] > 0 for r in capture["status"])
        assert capture["os_lines"]["swap"] == capture["os_lines"]["dmesg"] == 0
    scoring_and_alerts(inputs)
