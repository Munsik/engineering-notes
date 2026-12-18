"""Two separate Elasticsearch 9.6 clusters on loopback, disposable synthetic indices only."""
import json
import uuid
from pathlib import Path
import requests

session = requests.Session()
session.trust_env = False
src = "http://127.0.0.1:19276"
dst = "http://127.0.0.1:19277"


def call(url, method, path, body=None, **kwargs):
    r = session.request(method, url + "/" + path, json=body, timeout=90, **kwargs)
    if not r.ok:
        raise RuntimeError(r.text[:1000])
    return r.json()


def main():
    versions = []
    for url, name in [(src, "notes-local-ad"), (dst, "notes-local-dest")]:
        info = call(url, "GET", "")
        if info["cluster_name"] != name or info["version"]["number"] != "9.6.0":
            raise RuntimeError("Wrong cluster")
        versions.append(info["version"])
    mapping = {"settings": {"number_of_shards": 1, "number_of_replicas": 0},
               "mappings": {"properties": {"@timestamp": {"type": "date"}, "seq": {"type": "long"}}}}
    result = {"versions": versions, "mapping": mapping, "runs": []}
    for _ in range(2):
        index = "enremote-" + uuid.uuid4().hex[:12]
        created = []
        try:
            for url in [src, dst]:
                call(url, "PUT", index, mapping)
                created.append(url)
            lines = []
            for i in range(1, 5001):
                lines.extend([json.dumps({"create": {"_id": str(i)}}),
                              json.dumps({"seq": i, "@timestamp": "2026-10-31" if i <= 4500 else "2026-11-01"})])
            out = call(src, "POST", index+"/_bulk?refresh=true&filter_path=errors",
                       data="\n".join(lines)+"\n", headers={"Content-Type": "application/x-ndjson"})
            if out["errors"]:
                raise RuntimeError("Bulk failure")
            query = {"range": {"@timestamp": {"lt": "2026-11-01"}}}
            request = {"source": {"index": index, "remote": {"host": src}, "size": 2000, "query": query},
                       "dest": {"index": index, "op_type": "create"}, "conflicts": "proceed"}
            run = {"request": request, "copies": []}
            for attempt in range(2):
                copy = call(dst, "POST", "_reindex?refresh=true", request)
                check = call(dst, "POST", index+"/_search", {"size": 0, "aggs": {"total": {"sum": {"field": "seq"}}}})
                run["copies"].append({"response": copy, "check": check})
                if (copy["failures"] or copy["timed_out"] or copy["created"] != 4500*(1-attempt)
                        or copy["version_conflicts"] != 4500*attempt or check["hits"]["total"]["value"] != 4500
                        or check["aggregations"]["total"]["value"] != 10127250):
                    raise RuntimeError(run)
            result["runs"].append(run)
        finally:
            for url in created:
                call(url, "DELETE", index)
    Path(__file__).with_name("local-remote.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
