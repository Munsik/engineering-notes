"""Replay version-inventory.sh against fixed responses. No network or API key needed."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "version-inventory.sh"
HISTORY = HERE.parents[1] / "ops-checks/results/inventory.json"
VERSIONS = ("9.5.4", "9.5.4", "9.5.5")
EXPECTED = dict(zip("ABC", VERSIONS))


def counts(report):
    return {v: int(n) for v, n in re.findall(r"^- ([0-9.]+): (\d+)대$", report, re.M)}


def history():
    rows = json.loads(HISTORY.read_text())
    assert len(rows) == 2
    for r in rows:
        assert r["exit"] == 0 and sorted(r["fleet_check"]) == list(VERSIONS)
        assert counts("\n".join(r["report"])) == Counter(VERSIONS)
    print("Archived version counts", [r["seconds"] for r in rows])


def run(versions):
    observed = dict(zip("ABC", versions))
    response = {"total": 3, "items": [
        {"id": i, "local_metadata": {"elastic": {"agent": {"version": v}}}}
        for i, v in observed.items()
    ]}
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "fleet.json").write_text(json.dumps(response))
        stub = folder / "curl"
        stub.write_text("""#!/bin/sh
case "$4" in
  'https://es.invalid/_nodes?'*) echo '{"nodes":{}}' ;;
  'https://es.invalid/_cat/plugins?'*) exit 0 ;;
  'https://kb.invalid/api/status') echo '{"version":{"number":"9.6.0"}}' ;;
  'https://kb.invalid/api/fleet/agents?perPage=1000&page=1') cat fleet.json ;;
  *) exit 30 ;;
esac
""")
        stub.chmod(0o700)
        for exe in ("bash", "jq", "cat", "sed", "awk", "mktemp", "date", "uniq", "sort", "rm"):
            (folder / exe).symlink_to(Path(shutil.which(exe)).resolve())
        env = dict(PATH=name, TMPDIR=name, LC_ALL="C", API_KEY="fixture",
                   KIBANA_URL="https://kb.invalid", ES_URL="https://es.invalid")
        proc = subprocess.run(["bash", str(SCRIPT)], cwd=name, env=env, check=True,
                              capture_output=True, text=True, timeout=10)
        report, = folder.glob("inventory-*.md")
        lines = report.read_text().split("## Fleet Agent 버전 분포\n")[1]
    tally = counts(lines)
    return dict(reference=EXPECTED, response=response, output=lines, exit=proc.returncode,
                version_matches=sum((Counter(VERSIONS) & Counter(tally)).values()),
                id_version_matches=sum(observed[i] == v for i, v in EXPECTED.items()))


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    assert hashlib.sha256(SCRIPT.read_bytes()).hexdigest() == "7eb6c50f82e71248c211e5e801cbda8b6412e56638412d6b7703511f3a28a82a"
    history()
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if dest:
        dest.mkdir()
    for trial in (1, 2):
        rows = [run(VERSIONS), run(("9.5.5", "9.5.4", "9.5.4"))]
        assert rows[0]["output"] == rows[1]["output"]
        pairs = [(r["version_matches"], r["id_version_matches"]) for r in rows]
        assert pairs == [(3, 3), (3, 1)]
        filename = f"run{trial}.json"
        if dest:
            (dest / filename).write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
        else:
            assert rows == json.loads((HERE / filename).read_text())
        print(trial, pairs)


if __name__ == "__main__":
    main()
