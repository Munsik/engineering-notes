"""Offline synthetic cases and archive recounts. Run with Python 3.11+."""
from pathlib import Path
import subprocess
import sys
import json

here = Path(__file__).resolve().parent

def collect(script):
    return subprocess.check_output(
        [sys.executable, "-IB", str(here / script)], text=True
    ).splitlines()

cases = [json.loads(line) for line in collect("compare.py")]
if len(cases) != 13:
    raise ValueError("Incomplete comparison")
print(json.dumps({"fleet": cases[:6], "alerts": cases[6:],
                  "recount": collect("originals.py")}, indent=2))
