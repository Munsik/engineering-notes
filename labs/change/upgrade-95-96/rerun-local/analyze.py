"""Judge PLAN.md expectations 1-10 for results/run1 and run2 (and env-check1/2). Writes results/summary.json."""

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = HERE / "results"
SIZE = ("pipeline request body of size [1mb] exceeds the maximum allowed size of [1mb]; "
        "this limit is controlled by the [ingest.pipeline.max_pipeline_size] setting")
DEFAULTS = {"data_streams.lifecycle.minimum.enabled": "true",
            "data_streams.lifecycle.prefer_by_default.metrics_enabled": "true",
            "data_streams.lifecycle.target.merge.policy.time_series_floor_segment": "512mb",
            "data_streams.lifecycle.target.merge.policy.time_series_merge_factor": "8",
            "ingest.pipeline.max_pipeline_size": "1mb", "ingest.pipeline.max_pipelines": "10000",
            "ingest.pipeline.max_total_metadata_size": "25mb"}


def blocks(path):
    """[(request line, response text)] in file order."""
    parts = re.split(r"^### (.+)$", path.read_text(), flags=re.M)
    return [(parts[i], parts[i + 1].strip()) for i in range(1, len(parts), 2)]


def js(text):
    return json.JSONDecoder().raw_decode(text)[0]


def managed(text):
    """{index: managed_by} from a GET _data_stream response."""
    return {i.get("index_name", n): i["managed_by"] for d in js(text)["data_streams"] for n, i in enumerate(d["indices"])}


def judge(run):
    d = {f.stem: blocks(f) for f in sorted(run.glob("*.txt"))}
    c = {}
    b = d["06-state96"]
    ds = js(next(t for q, t in b if q.startswith("GET /_data_stream/notes-*")))
    by = {s["name"]: [i["managed_by"] for i in s["indices"]] for s in ds["data_streams"]}
    c["2 deprecations empty"] = all(v in ([], {}) for v in js(b[-1][1]).values())
    c["3 metrics 000001 DSL (fresh 9.6.0)"] = by["notes-tsds-metrics"] == ["Data stream lifecycle"]
    c["3 ilmpinned ILM"] = by["notes-tsds-ilmpinned"] == ["Index Lifecycle Management"]
    c["3 unmanaged TSDS DSL"] = by["notes-tsds-unmanaged"] == ["Data stream lifecycle"]
    c["3 standard Unmanaged"] = by["notes-ds-standard"] == ["Unmanaged"]
    r8 = d["08-dsl-rollover"]
    after = js([t for q, t in r8 if q.startswith("GET /_data_stream/notes-tsds-metrics")][-1])
    m = {s["name"]: [(i["managed_by"], i.get("prefer_ilm")) for i in s["indices"]] for s in after["data_streams"]}
    c["3 metrics 000002 DSL prefer_ilm false"] = m["notes-tsds-metrics"][1] == ("Data stream lifecycle", False)
    c["3 ilmpinned both ILM after rollover"] = [x[0] for x in m["notes-tsds-ilmpinned"]] == ["Index Lifecycle Management"] * 2
    p = d["05-preferfalse"]
    gets = [managed(t) for q, t in p if q.startswith("GET /_data_stream")]
    c["4 preferfalse DSL / ILM with minimum off / DSL with null"] = [list(g.values())[0] for g in gets] == [
        "Data stream lifecycle", "Index Lifecycle Management", "Data stream lifecycle"]
    c["4 preferfalse _ilm/explain managed false"] = '"managed":false' in p[4][1]
    o = d["11-optout"]
    og = [t for q, t in o if q.startswith("GET /_data_stream")]
    step1 = managed(og[0])
    gen = sorted(k for k in step1 if "tsds-metrics" in k)
    c["5 step1: 000003 ILM, 000001-2 DSL"] = [step1[k] for k in gen] == ["Data stream lifecycle"] * 2 + ["Index Lifecycle Management"]
    step2 = js(og[1])["data_streams"]
    c["5 step2: unmanaged TSDS Unmanaged"] = [s for s in step2 if s["name"] == "notes-tsds-unmanaged"][0]["indices"][0]["managed_by"] == "Unmanaged"
    c["5 step2: metrics generations all ILM"] = all(i["managed_by"] == "Index Lifecycle Management"
                                                   for s in step2 if s["name"] == "notes-tsds-metrics" for i in s["indices"])
    c["5 step3: unmanaged DSL"] = "Data stream lifecycle" in og[2]
    mc = d["07-metrics-console"]
    first = js([t for q, t in mc if q.startswith("GET /_data_stream/notes-96-tsds*")][0])
    fm = {s["name"]: s["indices"][0]["managed_by"] for s in first["data_streams"]}
    c["6 console: tsds-a DSL, tsdsilm-a ILM"] = fm == {"notes-96-tsds-a": "Data stream lifecycle", "notes-96-tsdsilm-a": "Index Lifecycle Management"}
    put = js([t for q, t in mc if q.startswith("PUT /_data_stream/notes-96-tsds-a/_settings")][0])["data_streams"][0]
    c["6 _settings lists prefer_ilm in backing indices"] = "index.lifecycle.prefer_ilm" in put["index_settings_results"]["applied_to_data_stream_and_backing_indices"]
    gs = [managed(t) for q, t in mc if q.startswith("GET /_data_stream/notes-96-tsds-a?")]
    c["6 000001 ILM without rollover"] = list(gs[0].values()) == ["Index Lifecycle Management"]
    c["6 both ILM after rollover"] = list(gs[1].values()) == ["Index Lifecycle Management"] * 2
    ex = js(mc[-1][1])["indices"]
    c["6 explain managed metrics (000001 hot)"] = all(v["managed"] and v["policy"] == "metrics" for v in ex.values()) and \
        [v["phase"] for k, v in sorted(ex.items())][0] == "hot"
    c["6 note: 000002 phase"] = [v["phase"] for k, v in sorted(ex.items())][1]
    lk = dict(d["13-lookup"])
    c["7 lookup2 created with policy (200)"] = '"index":"notes-lookup2"' in dict(d["04-ttl-fixtures"])["PUT /notes-lookup2"]
    c["7 lookup unmanaged_reason"] = "is a lookup index, which is not compatible with lifecycle management" in lk["GET /notes-lookup2/_ilm/explain"]
    c["7 retry and move 400"] = all('"status":400' in lk[k] for k in ("POST /notes-lookup2/_ilm/retry", "POST /_ilm/move/notes-lookup2"))
    c["7 after 13m30s: plain gone, lookup2 kept"] = lk["GET /_cat/indices/notes-lookup2,notes-plain-ttl?h=index&ignore_unavailable=true"].split() == ["notes-lookup2"]
    fx = d["02-fixtures"]
    c["8 simulate ok with raised limit"] = '"msg":"ok"' in dict(fx)["POST /_ingest/pipeline/notes-big/_simulate?filter_path=docs.doc._source.msg"]
    ps = d["09-pipeline-size"]
    c["8 both PUTs 400 with exact reason"] = all(json.loads(t)["error"]["reason"] == SIZE for q, t in ps[:2])
    pc = d["10-pipeline-count"]
    c["8 smaller body same name acked"] = pc[0] == ("PUT /_ingest/pipeline/notes-big", '{"acknowledged":true}')
    n = int(re.search(r"pipelines all: (\d+)", (run / "10-pipeline-count.txt").read_text())[1])
    c["9 N (unfiltered)"] = n
    c["9 new rejected at N, update acked"] = f"maximum number of pipelines [{n}] would be exceeded" in pc[2][1] and pc[3][1] == '{"acknowledged":true}'
    v = d["12-vector"]
    f1 = js(v[0][1])["hits"]["hits"]
    f2 = js(v[1][1])["hits"]["hits"]
    c["10 default fields numeric for both"] = all(h["fields"]["v"] == [1.0, 2.0, 3.0] for h in f1)
    c["10 binary same string for both"] = len({h["fields"]["v"][0] for h in f2}) == 1 and f2[0]["fields"]["v"][0] == "P4AAAEAAAABAQAAA"
    c["10 _source keeps input forms"] = [type(h["_source"]["v"]).__name__ for h in f2] == ["str", "list"]
    e = dict(d["00-env"])
    c["1 (main run) license"] = re.findall(r'"(?:type|status)" : "(\w+)"', e["GET /_license?filter_path=license.type,license.status"])
    c["1 (main run) defaults query empty"] = e[next(k for k in e if "include_defaults" in k)] == "{}"
    return c


def env(path):
    t = path.read_text()
    lic = re.search(r"\{\"type\": \"(\w+)\", \"status\": \"(\w+)\"\}", t).groups()
    got = {k: re.search(re.escape(k) + r" \[\('defaults', '([^']+)'\)\]", t)[1] for k in DEFAULTS}
    return {"1 version 9.6.0": '"number" : "9.6.0"' in t, "1 license": list(lic), "1 seven defaults": got == DEFAULTS}


out = {r: judge(R / r) for r in ("run1", "run2")}
out.update({e: env(R / (e + ".txt")) for e in ("env-check1", "env-check2")})
(R / "summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
for k, v in out.items():
    print(k, {x: y for x, y in v.items() if y is not True})
