"""Exercise ES|QL cutoffs without generating traffic to a model or Kibana."""
import json
from pathlib import Path
import sys

# Use the same isolated node lifecycle as the TSDS test.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tsds"))
from check import run

TOOL = ('ROW n = [1,2,3,4,5,6] | MV_EXPAND n '
        '| EVAL name = "execute_tool custom", status = CASE(n <= {}, "Error", "Ok") '
        '| WHERE name LIKE "execute_tool *" AND status == "Error" '
        '| STATS failures = COUNT(*) BY name | WHERE failures > {}')
CHAT = ('ROW tokens = [48859,100000,100001,117721,256000,256001] '
        '| MV_EXPAND tokens | WHERE tokens > {} | SORT tokens')
AGENT = ('ROW executions = {}, errors = {} | EVAL error_rate = TO_DOUBLE(errors) / executions '
         '| WHERE executions >= 20 AND error_rate > 0.1 | KEEP executions, errors')


def queries():
    for n in (0, 2, 5, 6):
        for threshold in (5, 0):
            yield TOOL.format(n, threshold)
    for threshold in (256000, 100000):
        yield CHAT.format(threshold)
    for count, errors in ((4, 1), (19, 3), (20, 2), (20, 3)):
        yield AGENT.format(count, errors)


def requests(_):
    return [("GET", "?filter_path=version.number", None),
            ("GET", "_license?filter_path=license.type", None),
            *(("POST", "_query", {"query": q}) for q in queries())]


def verify(record):
    rows = record["http"]
    assert [(m, path, data) for m, path, data, status, body in rows] == requests(None)
    assert all(row[3] == 200 for row in rows)
    assert rows[0][4]["version"]["number"] == "9.6.0"
    assert rows[1][4]["license"]["type"] == "basic"
    expected = [
        [], [], [], [[2, "execute_tool custom"]], [], [[5, "execute_tool custom"]],
        [[6, "execute_tool custom"]], [[6, "execute_tool custom"]],
        [[256001]], [[100001], [117721], [256000], [256001]],
        [], [], [], [[20, 3]],
    ]
    assert len(rows) == 2 + len(expected)
    for row, values in zip(rows[2:], expected):
        assert not row[4].get("is_partial")
        assert row[4]["values"] == values, row


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    for i in (1, 2):
        if sys.argv[1:] == ["--run"]:
            result = run(requests)
            print(json.dumps(result, separators=(",", ":")), flush=True)
        else:
            result = json.loads(Path(__file__).with_name(f"run{i}.json").read_text())
        verify(result)
        print("Verified 14 ES|QL queries, run", i, flush=True)
