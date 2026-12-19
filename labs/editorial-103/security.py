"""Run the 36 synthetic exercises in fresh state and fail on archive drift."""
from pathlib import Path
import hashlib
import platform
import sqlite3
import subprocess
import sys
import tempfile

labs = Path(__file__).resolve().parents[1]
arch = labs / "security/architecture/01-control-placement"
detect = labs / "security-detection"


def run(folder, script, *args):
    return subprocess.check_output([sys.executable, "-B", script, *args], cwd=folder)


print(platform.system(), platform.machine(), platform.python_version(), sqlite3.sqlite_version)
with tempfile.TemporaryDirectory() as tmp:
    dirs = []
    for i in (1, 2):
        for name, args in [("summary.txt", []), ("results.csv", ["--csv"])]:
            raw = run(detect, "check_detection.py", *args)
            if raw != (detect / name).read_bytes():
                raise ValueError(name)
            print(i, name, hashlib.sha256(raw).hexdigest())
        target = Path(tmp) / str(i)
        print(i, run(arch, "run.py", target).decode().strip())
        dirs.append(target)
        for name in ("sender.csv", "receiver.csv"):
            raw = (target / name).read_bytes()
            if raw != (arch / f"run{i}" / name).read_bytes():
                raise ValueError(name)
            print(i, name, hashlib.sha256(raw).hexdigest())
    print(run(arch, "verify.py", *dirs).decode().strip())
print(run(labs / "security/decisions", "verify.py").decode().strip())
for line in run(labs / "security/rechecks", "replay.py").decode().splitlines():
    print(line.rstrip())
