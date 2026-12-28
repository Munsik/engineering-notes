"""Run two isolated, disposable 9.6.0 trials. No external cluster endpoint."""
import json
from pathlib import Path
import subprocess
import sys
import time

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"



def docker(*args, **opts):
    return subprocess.check_output(["docker", *args], timeout=120, **opts).decode().strip()


def capture(path):
    node = docker("run", "--pull=never", "-d", "--network", "none", "--memory", "2160m",
                  "--cpus", "2", "-e", "ES_JAVA_OPTS=-Xms768m -Xmx768m",
                  "-e", "path.repo=/usr/share/elasticsearch/data/repo",
                  "-e", "discovery.type=single-node", "-e", "node.name=only",
                  "-e", "network.host=127.0.0.1", "-e", "xpack.security.enabled=false",
                  "-e", "xpack.license.self_generated.type=basic",
                  "-e", "ingest.geoip.downloader.enabled=false", IMAGE)
    try:
        for _ in range(120):
            if docker("exec", node, "sh", "-c", 'curl -so /dev/null -w "%{http_code}" http://127.0.0.1:9200 || true') == "200":
                break
            time.sleep(1)
        else:
            raise TimeoutError("Elasticsearch startup")
        for _ in range(60):
            license_data = docker("exec", node, "curl", "-sS", "http://127.0.0.1:9200/_license?filter_path=license.type")
            if json.loads(license_data).get("license", {}).get("type") == "basic":
                break
            time.sleep(1)
        else:
            raise TimeoutError("Basic license not confirmed")
        with path.open("x") as out:
            def api(label, method, route, body=None):
                args = [] if body is None else ["-H", "Content-Type: application/json", "--data-binary", "@-"]
                reply = docker("exec", "-i", node, "curl", "-sS", "--max-time", "60", "-w", "\n%{http_code}", "-X",
                               method, *args, "http://127.0.0.1:9200/" + route,
                               input=json.dumps(body).encode() if body is not None else None)
                raw, code = reply.rsplit("\n", 1)
                data = raw if "hot_threads" in route else json.loads(raw)
                print(json.dumps(dict(step=label, method=method, route=route, body=body, status=int(code), result=data),
                                 separators=(",", ":")), file=out, flush=True)
                print(label, code, str(data)[:115], flush=True)
                assert 200 <= int(code) < 300 or label == "without-template", data
                return data

            api("version", "GET", "?filter_path=version.number")
            api("license", "GET", "_license?filter_path=license.type")

            def template(name):
                api(name + '-template', 'PUT', '_index_template/' + name, {
                    'index_patterns': [name + '-events'], 'data_stream': {},
                    'template': {'settings': {'number_of_shards': 1, 'number_of_replicas': 0},
                                 'mappings': {'properties': {'amount': {'type': 'keyword'}}}}})

            template('source')
            event = {'@timestamp': '2026-12-01T00:00:00Z', 'amount': 'pending'}
            api('source-doc', 'PUT', 'source-events/_create/order-1?refresh=true', event)
            api('repository', 'PUT', '_snapshot/lab', {'type': 'fs', 'settings': {'location': 'local'}})
            api('snapshot', 'PUT', '_snapshot/lab/before?wait_for_completion=true',
                {'indices': 'source-events', 'include_global_state': False})
            api('restore', 'POST', '_snapshot/lab/before/_restore?wait_for_completion=true',
                {'indices': 'source-events', 'include_global_state': False,
                 'rename_pattern': 'source-(.+)', 'rename_replacement': 'trial-$1'})

            def inspect(label):
                api(label + '-stream', 'GET', '_data_stream/trial-events')
                api(label + '-health', 'GET', '_cluster/health/trial-events?wait_for_status=green&timeout=20s')
                api(label + '-docs', 'GET', 'trial-events/_search?size=5')

            inspect('restored')
            api('without-template', 'POST', 'trial-events/_rollover')
            inspect('blocked')
            template('trial')
            api('with-template', 'POST', 'trial-events/_rollover')
            api('new-doc', 'PUT', 'trial-events/_create/order-2?refresh=true', event)
            inspect('after')
            api('mapping', 'GET', 'trial-events/_mapping')
    finally:
        docker('rm', '-fv', node)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(folder / f'run{run}.jsonl')
