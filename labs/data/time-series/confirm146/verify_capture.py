"""Replay the frozen checks, selecting GET responses for two data-stream lookups.

The first verifier matched by tag and path only. The original client also sent
DELETE and PUT to that path. Verify their sequence and statuses here before
passing the reads to the two response decoders. The outer archive, source hash,
request, lifecycle and environment checks still see every observation.
"""
from collections import defaultdict
import verify as first

if not __debug__:
    raise SystemExit("Run with assertions enabled.")


def select_stream_reads(entries):
    groups = defaultdict(list)
    selected = []
    for row in entries:
        tag, method, path, body, digest, status, reply = row
        if tag == "original" and path.startswith("/_data_stream/"):
            groups[path].append((method, status))
            if method != "GET":
                continue
        selected.append(row)
    for path, events in groups.items():
        assert events in (
            [("DELETE", 404), ("PUT", 200), ("GET", 200), ("DELETE", 200)],
            [("DELETE", 404), ("PUT", 200), ("DELETE", 200)],
        ), (path, events)
    return selected


def main():
    small, sizes = first.check_small, first.check_sizes

    def check_small(folder, phase, clock, entries):
        return small(folder, phase, clock, select_stream_reads(entries))

    def check_sizes(folder, phase, tier, clock, entries, digests, buckets):
        return sizes(folder, phase, tier, clock, select_stream_reads(entries), digests, buckets)

    first.check_small, first.check_sizes = check_small, check_sizes
    try:
        first.main()
    finally:
        first.check_small, first.check_sizes = small, sizes


if __name__ == "__main__":
    main()
