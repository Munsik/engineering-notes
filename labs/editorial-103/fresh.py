"""Run one paired study in a new directory using the parent Docker runner."""
from pathlib import Path
import shutil
import hashlib
import subprocess
import sys

here = Path(__file__).resolve().parent
study, directory = sys.argv[1:]
if study not in {"boundaries", "contracts", "lazy", "counting", "deletes", "snapshots", "grouping", "reconciliation", "audit", "defaults"} or not __debug__:
    raise ValueError(study)
work = Path(directory).resolve()
plugin = Path("analysis-nori-9.6.0.zip")
if hashlib.sha512(plugin.read_bytes()).hexdigest() != "42da7d07eff67f4e0d7c76baf5063d321a78274f6433b1dff6ce427aa666a5e8905d084aa8816e610c50a029fc5b8e44a6b68e49adfb445c0041b4f950608f76":
    raise ValueError("Check the Nori archive")
work.mkdir(exist_ok=False)
shutil.copyfile(plugin, work / plugin.name)
code = (here / "cluster.py").read_text()
if study == "audit":
    shutil.copyfile(here / study / "capture.py", work / "capture.py")
if study == "lazy":
    key = '"-e", "node.name=review",'
    assert code.count(key) == 1
    code = code.replace(key, key + '\n                 "-e", "node.roles=master,data,ingest,remote_cluster_client",')
if study == "snapshots":
    key = '"-e", "node.name=review",'
    assert code.count(key) == 1
    code = code.replace(key, key + '\n                 "-e", "path.repo=/usr/share/elasticsearch/data/snapshots",')
(work / "cluster.py").write_text(code)
shutil.copyfile(here / study / "cases.py", work / "cases.py")
subprocess.run([sys.executable, "-B", "cluster.py", "capture"], cwd=work, check=True)
for name in ("cases.py", "verify.py"):
    shutil.copyfile(here / study / name, work / "capture" / name)
subprocess.run([sys.executable, "-B", "verify.py"], cwd=work / "capture", check=True)
