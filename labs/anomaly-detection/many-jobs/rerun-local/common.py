"""Shared logging client for the rerun-local scripts (stdlib only)."""
import json, time, urllib.request, urllib.error


class Client:
    def __init__(self, base, log_path):
        self.base, self.log, self.t0 = base, open(log_path, "x"), time.monotonic()

    def __call__(self, method, path, body=None, ndjson=None):
        data = ndjson.encode() if ndjson is not None else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Content-Type": "application/x-ndjson" if ndjson else "application/json"})
        t = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                code, text = r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            code, text = e.code, e.read().decode()
        try:
            resp = json.loads(text)
        except ValueError:
            resp = text
        print(json.dumps({"t": round(t - self.t0, 2), "ms": round((time.monotonic() - t) * 1000, 1), "method": method,
                          "path": path, "body": body if ndjson is None else f"<ndjson {len(ndjson)} bytes>",
                          "status": code, "response": resp}, ensure_ascii=False), file=self.log, flush=True)
        return code, resp

    def environment(self):
        env = {}
        for k, p in (("root", "/"), ("license", "/_license"), ("ml_info", "/_ml/info"), ("ml_memory", "/_ml/memory/_stats"),
                     ("nodes", "/_nodes/_local?filter_path=nodes.*.os,nodes.*.jvm.mem,nodes.*.attributes,nodes.*.roles"),
                     ("ml_settings", "/_cluster/settings?include_defaults=true&flat_settings=true&filter_path=*.xpack.ml.*")):
            env[k] = self("GET", p)[1]
        return env
