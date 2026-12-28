"""Offline comparison of two full request logs and existing AI score records."""
import json
from pathlib import Path

from cases import exercise

here = Path(__file__).resolve().parent
if not __debug__:
    raise ValueError("Keep assertions enabled")


def verify(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(rows) == 70
    assert rows[0][5]["version"]["number"] == "9.6.0"
    assert rows[1][5]["license"]["type"] == "trial"
    assert rows[2][5]["number_of_nodes"] == 1
    stream = iter(rows[3:])

    def read(method, route, data=None, *, user=None, status=200, private=False):
        row = next(stream)
        if private:
            data = {"roles": data["roles"]}
        assert row[:5] == [method, route, data, user, status], route
        value = row[-1]
        if "hits" in value:
            assert not value["timed_out"] and not value["_shards"]["failed"]
        assert not value.get("is_partial", False)
        return value

    exercise(read)
    assert next(stream, None) is None
    assert [i for i, row in enumerate(rows, 1) if row[4] >= 400] == [34, 46, 67]
    return [r[:5] for r in rows]


assert verify(here / "run1.ndjson") == verify(here / "run2.ndjson")
print("Two matching request sequences, 70 responses each. All case assertions met.")
search = here.parent / "search"
evals = json.loads((search / "rag-eval/results/ech-9.6.0.json").read_text())
scores = evals["rejudge_reference_rubric_correct_of_36"]["base-1"]["sonnet5"]
assert scores == [33, 34, 33, 32] and len(json.loads((search / "rag-eval/questions.json").read_text())) == 36
assert round(100 * (max(scores) - min(scores)) / 36, 1) == 5.6
assert evals["grounded_rubric_correct_of_36"]["base-1"]["sonnet5"] == [31, 31, 31]
manual = evals["nightly_chain"]
assert "manual copy" in manual["workflow"]
assert manual["score"]["correctness"] == round(31/36, 3) < .9
assert manual["score"]["attribution"] == round(29/36, 3) > .8
rules = json.loads((search / "agent-traces/results/ech-9.6.0.json").read_text())["rules"]
assert rules["first_5_runs"]["new-instance"] == 1
assert any(isinstance(v, dict) and v.get("active-instance") == 53
           and "01:40:05" in v["recovered"] for v in rules["recovery"].values())
print("Archived RAG judge spread, manual alert and trace recovery checked. No inference calls.")
tokens = evals["tokens_from_workflows_step_executions"]
agent = tokens["ai.agent (answer, haiku 4.5 + flash-lite)"]
checks = tokens["ai.prompt by model (avg input / avg output)"]
a = checks["rejudge reference, sonnet5 (n=216)"][0]
b = checks["grounded, sonnet5 (n=291)"][0]
assert agent["n"] == 146 and round(100 * (a+b) / agent["avg_input"], 1) == 12.1
print("Input-token ratio checked independently of billing.")
trace = json.loads((search / "agent-traces/results/ech-9.6.0.json").read_text())
normal = trace["normal_runs_3_days"]
assert normal["chat haiku 4.5"] + normal["chat gemini 3.1 flash-lite"] == normal["tokens"]["chat_spans"] == 462
assert normal["tokens"]["input"] + normal["tokens"]["output"] == normal["tokens"]["total"] == 3116482
assert normal["of which AGENT"] == 146
assert normal["per_conversation"]["conversations"] == 150
assert normal["per_conversation"]["p50_total"] == 20217.5
assert normal["per_conversation"]["max_total"] == trace["error_tests"]["string for integer #2"]["tokens"] == 117721
assert trace["dashboard"]["range"] == "2026-12-14 12:00 to 2026-12-15 01:00 UTC"
assert trace["dashboard"]["llm_requests"] == 487
print("Trace totals checked separately. No per-call IDs to reconcile the two windows.")
