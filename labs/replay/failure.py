"""Replay failure-store remediation in a clean copy on the private native node."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from signals import output, req

assert req("GET", "")["cluster_name"] == "replay-ad"
for r in (1, 2):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path("../ingest/failure-remediation")
        for f in ("run.py", "remediate.console"):
            shutil.copyfile(src / f, Path(tmp) / f)
        subprocess.run(
            [sys.executable, "run.py"],
            cwd=tmp,
            env={**os.environ, "ES": "http://127.0.0.1:19292"},
            check=True,
            timeout=180,
        )
        output(
            "failure" + str(r),
            json.loads((Path(tmp) / "results/remediation.json").read_text()),
        )
