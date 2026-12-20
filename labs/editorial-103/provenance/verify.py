"""Compare saved inputs, model jobs, KQL results and scheduled alerts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen


LABS = Path(__file__).resolve().parents[2]
PREFIX = "x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules"
SAMPLE = "src/platform/plugins/shared/home/server/services/sample_data/data_sets/logs"
JOBS = {
    "low_request_rate_ecs",
    "source_ip_url_count_ecs",
    "status_code_rate_ecs",
    "apm_tx_metrics",
    "high_mean_cpu_iowait_ecs",
    "metricbeat_outages_ecs",
    "low_request_rate",
    "response_code_rates",
    "url_scanning",
    "auth_rare_hour_for_a_user_ea",
    "v3_rare_process_by_host_linux_ea",
    "dns_tunneling_ea",
    "v3_rare_process_by_host_windows_ea",
    "log_entry_rate",
    "log_entry_categories_count",
}
TAGS = ("v9.5.5", "v9.6.0")


def read(path):
    return json.loads((LABS / path).read_bytes())


def local():
    panels = read("change/dashboards-as-code/dashboards/web-logs-overview.json")["panels"]
    assert len(panels) == 2
    for panel in panels:
        src = panel["config"]["data_source"]
        assert src["index_pattern"] == "kibana_sample_data_logs" and src["time_field"] == "timestamp"
    with (LABS / "security-detection/results.csv").open() as f:
        cases = list(csv.DictReader(f))
    assert len(cases) == 20 and sum(int(c["loss"]) for c in cases) == 10
    for key, expected in [("scope", [7, 1, 3, 9]), ("scope+read15", [3, 1, 7, 9]),
                          ("scope+hard_policy", [8, 1, 2, 9])]:
        counts = [0, 0, 0, 0]
        for c in cases:
            counts[(1-int(c[key]))*2 + 1-int(c["loss"])] += 1
        assert counts == expected
    scheduled = read("replay/results/siem.json")
    assert len(scheduled) == 4
    for i in (1, 2):
        queries = read(f"replay/results/kql{i}.json")["rows"]
        for j, queue in enumerate(("high", "review")):
            record = scheduled[2*(i-1)+j]
            # The scheduled rule adds an unconditional prohibition. The CSV
            # routes I5 to review under the original approval-only policy.
            ids = {c["id"] for c in cases if c["route"] == queue}
            if queue == "high":
                assert "I5" not in ids
                ids.add("I5")
            else:
                ids.remove("I5")
            ids = sorted(ids)
            assert record["rule"]["interval"] == "1m" and not record["rule"]["actions"]
            assert record["rule"]["query"] == queries[j]["query"]
            assert sorted(queries[j]["ids"]) == ids == sorted(h["id"] for h in record["hits"])
        sample = read(f"replay/results/web{i}.json")
        profiles = read(f"controlled/results/anomaly{i}.json")["profiles"]
        if i == 1:
            prev, baseline = sample, profiles
        assert sample["input"] == prev["input"]
        for name, n in [("advanced", 118), ("low", 5), ("population", 101)]:
            job = sample["jobs"][name]
            assert job["config"]["analysis_config"] == prev["jobs"][name]["config"]["analysis_config"]
            assert job["feed"]["indices"] == ["kibana_sample_data_logs"]
            assert job["stats"]["data_counts"] == {"processed_record_count": 14074, "bucket_count": 1461}
            assert job["top"]["count"] == n
        for name,n in [("normal", 30954), ("mild", 30952), ("strong", 31210)]:
            assert profiles[name]["count"] == n and len(profiles[name]["jobs"]) == 14
            assert profiles[name]["input_sha256"] == baseline[name]["input_sha256"]
    print("Two sample replays, three synthetic profiles and four scheduled rules checked")


def fetch(url):
    with urlopen(url, timeout=45) as resp:
        return resp.read()


def manifest():
    with Path(__file__).with_name("upstream.tsv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream,delimiter="\t"))
    assert len(rows) == 78 and {row["tag"] for row in rows} == set(TAGS)
    by_tag = {}
    for tag in TAGS:
        selected = [row for row in rows if row["tag"] == tag]
        hashes = {r["path"]:r["sha256"] for r in selected}
        assert len(hashes) == len(selected) == 39
        assert all(len(h) == 64 and all(c in "0123456789abcdef" for c in h) for h in hashes.values())
        assert hashes[SAMPLE+"/logs.json.gz"] == "dd68adcdd30ad37da097f62b45436bee1fa3de4557e8e1ea6839956b58d75f55"
        assert len([r for r in selected if r["bucket_span"]]) == 18
        assert sum(Path(p).name.startswith("datafeed_") for p in hashes) == 18
        for system, span in (("linux","45m"),("windows","2h")):
            job, = [r for r in selected if r["path"].endswith("/v3_rare_process_by_host_"+system+"_ea.json")]
            assert (job["functions"],job["bucket_span"],job["memory"]) == ("rare",span,"256mb")
            columns = set(job["influencers"].split(","))
            extra = {"process.executable","process.args"} if (system,tag) == ("linux","v9.6.0") else {"user.id"}
            assert columns == {"host.name","host.id","process.name","user.name","event.module"} | extra
        by_tag[tag] = hashes
    a,b = [by_tag[tag] for tag in TAGS]
    assert a.keys() == b.keys()
    assert sorted(Path(p).stem for p in a if a[p] != b[p]) == [
        "apm_tx_metrics", "dns_tunneling_ea", "v3_rare_process_by_host_linux_ea"]
    print("78 tagged file digests, job spans and influencer sets checked")
    return by_tag


def upstream(tag):
    api = "https://api.github.com/repos/elastic/kibana"
    index = json.loads(fetch(f"{api}/contents/{PREFIX.rsplit('/', 1)[0]}?ref={tag}"))
    sha, = [r["sha"] for r in index if r["name"] == "modules"]
    catalog = json.loads(fetch(f"{api}/git/trees/{sha}?recursive=1"))
    assert not catalog["truncated"]
    modules = [r["path"] for r in catalog["tree"]
               if "/ml/" in r["path"] and r["path"].endswith(".json")
               and Path(r["path"]).stem.removeprefix("datafeed_") in JOBS]
    assert len(modules) == 36
    paths = ["LICENSE.txt", SAMPLE+"/index.ts", SAMPLE+"/logs.json.gz"]
    paths += [PREFIX+"/"+p for p in sorted(modules)]

    def digest(p):
        b = fetch(f"https://raw.githubusercontent.com/elastic/kibana/{tag}/{p}")
        h = hashlib.sha256(b).hexdigest()
        if p.endswith(".gz"):
            assert h == "dd68adcdd30ad37da097f62b45436bee1fa3de4557e8e1ea6839956b58d75f55"
            assert len(gzip.decompress(b).splitlines()) == 14074
        if p.endswith("index.ts"):
            assert b"logs.json.gz" in b and b"Elastic License" in b
        if p.endswith(".json") and not Path(p).name.startswith("datafeed_"):
            c = json.loads(b)["analysis_config"]
            if "v3_rare_process_by_host_" in p:
                assert c["bucket_span"] == ("45m" if "linux" in p else "2h")
            if p.endswith("/apm_tx_metrics.json"):
                assert ("low_count" in [v["function"] for v in c["detectors"]]) == (tag == "v9.6.0")
        return p, h

    with ThreadPoolExecutor(4) as pool:
        result = dict(pool.map(digest, paths))
    for path, h in result.items():
        print(tag, h, path)
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    args = argparse.ArgumentParser()
    args.add_argument("--upstream", action="store_true")
    local()
    expected = manifest()
    if args.parse_args().upstream:
        a,b = map(upstream,TAGS)
        assert (a, b) == tuple(expected[tag] for tag in TAGS)
        changed = sorted(Path(p).stem for p in a if a[p] != b[p])
        assert changed == ["apm_tx_metrics", "dns_tunneling_ea", "v3_rare_process_by_host_linux_ea"]
        print("Changed:", *changed)
