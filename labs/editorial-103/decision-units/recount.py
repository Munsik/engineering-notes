"""Read saved observations only. Run with python3 -IB from the repository root."""
import hashlib
import json
from collections import Counter
from pathlib import Path

labs = Path("labs")
inputs = {}


def read(path):
    data = (labs / path).read_bytes()
    inputs[path] = hashlib.sha256(data).hexdigest()
    return json.loads(data) if path.endswith(".json") else data.decode()


def observations(run):
    words = {}
    for _, url, query, _, status, response in read(
        f"editorial-103/stored-terms/run{run}.json"
    )["calls"]:
        if url.endswith("/_search"):
            assert status == 200 and not response["timed_out"] and not response["_shards"]["failed"]
            field = query["query"]["match_phrase"]["title"]
            assert field["query"] == "도시교통"
            words[url.split("/")[0] + "/" + field["analyzer"]] = [
                hit["_id"] for hit in response["hits"]["hits"]
            ]
    assert words == {"before/splitko": ["a"], "before/wholeko": [],
                     "after/splitko": [], "after/wholeko": ["a"]}

    buckets = {}
    for _, url, _, _, status, response in read(
        f"editorial-103/restart-and-tools/run{run}.json"
    )["calls"]:
        if "/results/buckets?" in url and "&start=1704067200000&end=1704070800000" in url:
            assert status == 200
            rows = sorted((item["timestamp"], item["event_count"]) for item in response["buckets"])
            assert [t for t, n in rows] == list(range(1704067200000, 1704070800000, 300000))
            buckets[url.split("/")[2]] = [n for t, n in rows]
    assert buckets == {"full": [1] * 12, "gap": [1] * 3 + [0, 2] + [1] * 7}

    results = read(f"replay/results/language{run}.json")
    reference = Counter(results["bool"])
    assert len(reference) == 677 and max(reference.values()) == 1
    assert len(results) == 7 and all(Counter(ids) == reference for ids in results.values())

    top = read(f"replay/results/web{run}.json")["jobs"]["advanced"]["top"]
    scores = [item["record_score"] for item in top["records"]]
    assert scores == sorted(scores, reverse=True) and len(scores) == 5 and top["count"] == 118
    found = sum(score >= 80 for score in scores)
    bounds = [found, found if scores[-1] < 80 else top["count"]]
    assert bounds == ([4, 4] if run == 1 else [5, 118])

    ranks = {}
    for model, data in read(f"replay/results/rank{run}.json")["models"].items():
        queries = data["rows"][:36]  # Exclude the eight context-assembly cases.
        assert len(queries) == 36 and all(q["gold"] for q in queries)
        ranks[model] = {
            key: [sum(bool(set(q["gold"]) & set(q[key][:3])) for q in queries),
                  sum(set(q["gold"]) <= set(q[key][:3]) for q in queries)]
            for key in ("lex", "vec", "rrf")
        }

    name = "960-pipeline-size.txt" if run == 1 else "rerun/960-after.txt"
    lines = read("change/upgrade-95-96/results/" + name).splitlines()
    puts = [json.loads(lines[i+1])["status"] for i, s in enumerate(lines)
            if s == "### PUT /_ingest/pipeline/notes-big" and '"status"' in lines[i+1]]
    assert 400 in puts
    return dict(phrase=words, events=buckets, language_ids=len(reference),
                score_bounds=bounds, hits_and_complete_at_3=ranks, deployment_errors=puts)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    jobs = read("anomaly-detection/many-jobs/results/ech-9.5.5.json")
    slots = 512 - jobs["_env"]["preexisting_open_jobs"]
    assert jobs["alloc_first_open"]["steps"][3]["waiting"] == 600 - slots == 101

    judgments = read("search/rag-eval/results/ech-9.6.0.json")
    manual = set(judgments["hand_labels"]["attribution"]["base-1"]["unsupported"])
    flagged = set(judgments["grounded_incorrect_sets"]["base-1 gpt"])
    assert manual - flagged == {"q17"} and flagged - manual == {"u02"}

    errors = read("search/agent-traces/results/ech-9.6.0.json")["error_tests"]
    missing = [errors[f"string for integer #{i}"] for i in (1, 2)]
    assert all(r["tool_span"] == "none" for r in missing)
    events = read("controlled/results/events.json")
    receipts = [e["data"]["payload"]["alerts"][0] for e in events["notes-96-ua-notify"]]
    assert len(receipts) == 12
    keys = [(r["rule_id"], r["group_hash"], r["alert_id"], r["last_event_timestamp"])
            for r in receipts]
    # Synthetic omission plus duplicate. No notifications sent.
    changed = keys[:-1] + keys[:1]
    assert len(keys) == len(changed) and Counter(keys) != Counter(changed)

    runs = [observations(i) for i in (1, 2)]
    assert runs[0]["hits_and_complete_at_3"] == runs[1]["hits_and_complete_at_3"]
    print(json.dumps(dict(input_sha256=inputs, archived=runs, available_slots=slots,
                          manual_only=sorted(manual-flagged), judge_only=sorted(flagged-manual),
                          tokens=[r["tokens"] for r in missing], receipts=len(keys),
                          simulated_missing=sum((Counter(keys)-Counter(changed)).values())),
                     indent=2, sort_keys=True))
