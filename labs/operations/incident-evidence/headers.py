"""Exercise curl against an ephemeral loopback stub with dummy values only."""
import base64
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
from run import SCRIPT, inputs


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.observed.append((self.path, self.headers.get_all("Authorization", [])))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"{}")

    def log_message(self, *args):
        pass


def test(server, out):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        for name in ("date", "mkdir", "curl", "base64", "tr", "tee", "grep", "tail"):
            (base / name).symlink_to(shutil.which(name))
        # Exclude the host's OS diagnostics from this transport test.
        for name in ("uname", "sysctl", "swapon", "free", "df", "dmesg"):
            (base / name).symlink_to(shutil.which("true") or "/usr/bin/true")
        for label, params, expected in [
            ("none", {}, []),
            ("key", {"ES_API_KEY": "ZHVtbXk6a2V5"}, ["ApiKey ZHVtbXk6a2V5"]),
            ("user", {"ES_USER": "dummy"}, ["Basic " + base64.b64encode(b"dummy:sample $1").decode()]),
        ]:
            folder = base / label
            env = dict(PATH=tmp, ES_URL=f"http://127.0.0.1:{server.server_port}", OUT=str(folder), **params)
            server.observed = []
            def execute():
                return subprocess.run(["/bin/bash", str(SCRIPT)], env=env, cwd=base, input=b"sample $1\n",
                                      timeout=30, capture_output=True)
            proc = execute()
            assert proc.returncode == 0, proc.stderr
            assert (folder.stat().st_mode & 0o777) == 0o700
            assert execute().returncode != 0
            assert server.observed == [(path, expected) for _, path in inputs()[0]]
            print(json.dumps({"auth": label, "matched": len(server.observed), "mode": "0700",
                              "refused_existing_directory": True}), file=out)


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", 0), Handler) as server, Path(sys.argv[1]).open("x") as out:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            for _ in range(2):
                test(server, out)
        finally:
            server.shutdown()
