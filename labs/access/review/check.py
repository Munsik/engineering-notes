"""Offline verification of status, grants and every returned ticket."""
from pathlib import Path
import json
import sys
from run import ORDER, DOCS, BODY, descriptor

if not __debug__:
    raise RuntimeError("Run without -O")

HERE = Path(__file__).resolve().parent
folder = Path(sys.argv[1]) if len(sys.argv)>1 else HERE
for n in (1, 2):
    rows = list(map(json.loads, (folder/f"run{n}.jsonl").read_text().splitlines()))
    records = {r["step"]: r for r in rows}
    assert len(records) == len(rows) == 46
    assert records["version"]["result"]["version"]["number"] == "9.6.0"
    assert records["license"]["result"]["license"]["type"] == "trial"
    assert [records[f"input-{i}"]["body"] for i in range(4)] == DOCS
    assert all(not {"api_key","encoded","password","token"}.intersection(r["result"]) for r in rows)
    assert [r["step"][:-5] for r in rows if r["step"].endswith("-read")] == (ORDER if n==1 else ORDER[::-1])
    for r in rows:
        step = r["step"]
        expected = (201 if step.startswith("input-") else 403 if step.endswith("-write")
                    else 401 if step.endswith("-retry") or step in ("expired","job-stale") else 200)
        assert r["status"] == expected, step
        if step.endswith("-issue"):
            name = step[:-6]
            assert r["body"] == dict(name=name,expiration="4s" if name=="short" else "10m",
                role_descriptors=descriptor(name if name in ORDER else "both"))
        if step.endswith("-invalidate"):
            issued = records[step[:-11]+"-issue"]["result"]["id"]
            assert r["result"]["invalidated_api_keys"] == r["body"]["ids"] == [issued]
        if step.endswith("-read") or step.endswith("-retry") or step in (
            "new-manual","old-before","job-stale","job-updated","active","expired","new-control"):
            assert r["route"] == "tickets/_search?request_cache=false" and r["body"] == BODY
            if expected == 401:
                assert r["result"]["error"]["type"] == "security_exception"
                continue
            case = step[:-5] if step.endswith("-read") else "both"
            selected = [i for i in range(4) if case not in ("both","department") or i%2==0]
            full = case not in ("both","fields")
            result = r["result"]
            assert not result["timed_out"] and result["_shards"]["failed"] == 0
            assert result["hits"]["total"] == dict(value=len(selected),relation="eq")
            assert len(result["hits"]["hits"]) == len(selected)
            assert {hit["_id"]:hit["_source"] for hit in result["hits"]["hits"]} == {
                str(i):{k:v for k,v in DOCS[i].items() if full or k in ("ticket","department")} for i in selected}
            mean = sum(DOCS[i]["salary"] for i in selected)/len(selected) if full else None
            assert result["aggregations"]["pay"]["value"] == mean
    info, = records["expired-metadata"]["result"]["api_keys"]
    assert info["id"] == records["short-issue"]["result"]["id"]
    assert info["expiration"]-info["creation"] == 4000 and info["invalidated"] is False
    print(n, "46 requests, five scopes, rotation, expiry and control verified")

    # Recount the earlier four-document, two-field example separately.
    prior = json.loads((HERE/f"../../replay/results/access{n}.json").read_text())
    for k, row in enumerate(prior["matrix"]):
        assert row["status"] == 200 and row["after_invalidate"] == 401
        assert row["docs"] == {str(i):({"public":1,"extra":i} if k else {"public":1})
                               for i in range(4) if k or i%2==0}
        for space in (f"rights-v3-{n}","default"):
            assert row[space]["kibana-.kibana"]["space:"+space] == {
                x:space!="default" for x in ("feature_discover.read","feature_discover_v2.read")}
    assert prior["service_key"] == dict(create=200,before=200,delete_with_token=400,after_delete=200,after_revoke=401)
    assert all(s==200 for _,s in prior["expiry"][:-1])
    assert prior["expiry"][-1] == [[3.079,401],[3.099,401]][n-1]
    print(n, "archived role, service account and polling results verified")
