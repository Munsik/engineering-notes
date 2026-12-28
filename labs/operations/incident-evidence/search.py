"""Rerun the readiness fixture with room for both hits, retaining every response."""
from pathlib import Path
import importlib.util
import sys

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("readiness", HERE.parents[1] / "editorial-103/readiness/run.py")
readiness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(readiness)


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    dest.mkdir(exist_ok=False)
    # Both the aggregation request and auditread-* requests use this page size.
    readiness.QUERY = dict(readiness.QUERY, size=2)
    for n in (1, 2):
        readiness.capture(dest / f"run{n}.jsonl")
