import sys
import json
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial

trial.DATA = [999, 1000, 1001, 1000, None]


def sequence(req, run):
    req("GET", "?filter_path=version.number")
    req("GET", "_license?filter_path=license.status,license.type")
    fields = {str(n): {"type": "dense_vector", "dims": n, "element_type": "float"}
              for n in (383, 384)}
    for sim in ("cosine", "dot_product"):
        fields[sim] = {"type": "dense_vector", "dims": 4, "similarity": sim}
    for key in ("exact", "rounded"):
        fields[key] = {"type": "date", "format": "epoch_millis"}
    req("PUT", "samples", {"settings": {"number_of_replicas": 0},
                           "mappings": {"properties": fields}})
    req("GET", "samples/_mapping")
    for sim in ("cosine", "dot_product"):
        for i, x in enumerate((0.5, 1., 0., 0.5)):
            try:
                req("PUT", f"samples/_doc/{sim}{i}", {sim: [x] * 4})
            except RuntimeError:
                if not (x == 0 or (sim == "dot_product" and x == 1)):
                    raise
    for key, t in zip("abcde", trial.DATA):
        req("PUT", "samples/_doc/" + key, {} if t is None else
            {"exact": t, "rounded": t // 1000 * 1000})
    req("POST", "samples/_refresh")
    for field in ("exact", "rounded"):
        for clause in ({"filter": {"range": {field: {"lte": 1000}}}},
                       {"must_not": {"exists": {"field": field}}}):
            clause["must"] = {"ids": {"values": list("abcde")}}
            req("POST", "samples/_search?filter_path=hits.hits._id,_shards.failed,timed_out",
                {"query": {"bool": clause}})


trial.sequence = sequence


def verify(data, run):
    assert data["run"] == run and data["input"] == trial.DATA
    calls = iter(data["calls"])
    results = []

    def replay(method, path, payload=None):
        m, p, b, _, code, r = next(calls)
        assert (m, p, b) == (method, path, payload)
        results.append((code, r))

    sequence(replay, run)
    assert next(calls, None) is None
    assert results[0][1]["version"]["number"] == "9.6.0"
    assert results[1][1]["license"] == {"type": "trial", "status": "active"}
    props = results[3][1]["samples"]["mappings"]["properties"]
    defaults = [props[n].get("index_options", {}).get("type") for n in ("383", "384")]
    codes = [c for c, _ in results[4:12]]
    print(run, defaults, codes)
    assert defaults == ["int8_hnsw", "bbq_hnsw"]
    assert len(results) == 22 and results[17][1]["_shards"]["failed"] == 0
    for idx, reason in [(6, "zero magnitude"), (9, "unit-length"), (10, "unit-length")]:
        assert reason in results[idx][1]["error"]["reason"]
    assert codes == [201, 201, 400, 201, 201, 400, 400, 201]
    assert all(c == 201 for c, _ in results[12:17])
    for (code, r), expected in zip(results[18:], ["abd", "e", "abcd", "e"]):
        assert code == 200 and not r["timed_out"] and not r["_shards"]["failed"]
        ids = sorted(hit["_id"] for hit in r["hits"]["hits"])
        print(ids)
        assert ids == list(expected)
    return defaults


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B check.py [--capture]")
    observations = []
    for run in (1, 2):
        path = root / f"run{run}.json"
        if sys.argv[1:]:
            record = trial.capture(run)
            with path.open("x") as out:
                print(json.dumps(record, indent=2), file=out)
        observations.append(verify(json.loads(path.read_text()), run))
    assert observations[0] == observations[1]
