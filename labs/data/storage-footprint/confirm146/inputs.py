"""Pinned synthetic documents, queries and byte boundaries. No network calls."""
from pathlib import Path
import ast
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
GEN = LAB.parents[1] / "_datagen" / "loggen.py"
VERSIONS = ("9.5.5", "9.6.0")
LIMIT = 5000
RANGE = "2026-11-01T00:30:00Z"
FIXED = {
    GEN: "0c0300df468d5c522d8db8dc83a5f48f166b3d1f84f4ab8aa2e90643a1e33138",
    LAB / "run.py": "7ee4f35ff5a50f5166d709da9ae39f130debf7e06f16621c726e738293aba97e",
    LAB / "fidelity.py": "bf4982f6600e03bac8399ec2f149c4927971541710f0d6023e4432fb574fec77",
    LAB / "columnar-96.console": "289008bdd463bc8a1ee8f5ec82b2ff222beaddd6cee24564fc6cec4e416051bf",
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def sources():
    saved = {}
    for path, expected in FIXED.items():
        actual = sha(path.read_bytes())
        require(actual == expected, f"changed source: {path.name}")
        saved[path.name] = actual
    for name in ("PLAN.md", "inputs.py", "capture.py"):
        saved[name] = sha((HERE / name).read_bytes())
    return saved


def assigned(script, name):
    tree = ast.parse((LAB / script).read_text())
    for item in tree.body:
        if isinstance(item, ast.Assign) and getattr(item.targets[0], "id", "") == name:
            return ast.literal_eval(item.value)
    raise KeyError(name)


# Never execute the top-level writes in fidelity.py.
CONFIG = assigned("run.py", "CONFIGS")
FID = assigned("fidelity.py", "CONFIGS")
DOC = assigned("fidelity.py", "DOC")
MAPPING = assigned("fidelity.py", "MAPPING")
DATA = {
    "base": dict(n=300_000, hosts=50),
    "hicard": dict(n=300_000, hosts=50_000),
    "fields200": dict(n=100_000, hosts=50, extra_fields=180),
    "longmsg": dict(n=100_000, hosts=50, msg="long"),
}
QUERIES = {
    "term_count": {"size": 0, "track_total_hits": True, "query": {"term": {"service.name": "payment"}}},
    "range_terms_agg": {"size": 0, "query": {"range": {"@timestamp": {"gte": RANGE}}},
                        "aggs": {"h": {"terms": {"field": "host.name", "size": 10}}}},
    "fetch_100_source": {"size": 100, "query": {"term": {"log.level": "ERROR"}}},
    "match_message": {"size": 0, "track_total_hits": True, "query": {"match": {"message": "timeout"}}},
}
BASIC = {"@timestamp": "2026-12-24T12:00:30Z", "service": {"name": "red"}, "route": ["b", "a", "b"]}
PROPS = {"route": {"type": "keyword"}, "service.name": {"type": "keyword"}, "@timestamp": {"type": "date"}}
SHARDS = {"index.number_of_shards": 1, "index.number_of_replicas": 0}
# Cross the original two confounded choices. Also keep a non-indexed control.
BOUNDARIES = {f"{mode}-{limit}": {"type": "keyword", **index, **threshold}
              for mode, index in (("auto", {}), ("on", {"index": True}), ("off", {"index": False}))
              for limit, threshold in (("none", {}), ("ten", {"ignore_above": 10}))}
SIZES = (32766, 32767, 33000)


def generator():
    require(sha(GEN.read_bytes()) == FIXED[GEN], "loggen.py changed")
    sys.path.insert(0, str(GEN.parent))
    import loggen
    require(Path(loggen.__file__).resolve() == GEN.resolve(), "wrong generator")
    return loggen


def payload(ds):
    """An iterator of the exact original action/document bytes."""
    for doc in generator().gen(seed=42, **DATA[ds]):
        yield b'{"create":{}}\n' + json.dumps(doc, separators=(",", ":")).encode() + b"\n"


def template(ds, cfg, name):
    mapping = generator().mapping(DATA[ds].get("extra_fields", 0))
    return {"index_patterns": [name], "priority": 500, "data_stream": {}, "template": {
        "settings": {**SHARDS, "index.refresh_interval": "30s", **CONFIG[cfg]}, "mappings": mapping}}


def order(run):
    keys = [(d, c) for d in DATA for c in CONFIG]
    return keys if run == 1 else keys[::-1]
