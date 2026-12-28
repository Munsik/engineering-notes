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
                assert 200 <= int(code) < 300, data
                return data

            api("version", "GET", "?filter_path=version.number")
            api("license", "GET", "_license?filter_path=license.type")
            def compare(limit):
                name = f'target-{limit}'
                api(name, 'PUT', name, {'settings': {'number_of_shards': 1, 'number_of_replicas': 0,
                    'refresh_interval': '-1'}, 'mappings': {'properties': {'n': {'type': 'integer'}}}})
                settings = api(name + '-settings', 'GET', name + '/_settings')
                uuid = settings[name]['settings']['index']['uuid']
                for n in range(1, 7):
                    api(name + str(n), 'PUT', f'{name}/_doc/{n}?refresh=true', {'n': n})
                api(name + '-block', 'PUT', name + '/_block/write')
                api(name + '-flush', 'POST', name + '/_flush')

                def sample(when):
                    label = name + '-' + when
                    api(label + '-segments', 'GET', name + '/_segments')
                    api(label + '-stats', 'GET', name + '/_stats/docs,store,merge')
                    api(label + '-search', 'POST', name + '/_search',
                        {'size': 6, 'sort': ['n'], '_source': ['n']})
                    files = docker('exec', node, 'ls', '-1', '/usr/share/elasticsearch/data/indices/' + uuid + '/0/index')
                    print(json.dumps(dict(step=label + '-files', method='ls', route=name + '/0/index',
                                          body=None, status=0, result=files.splitlines())), file=out, flush=True)
                sample('before')
                api(name + '-merge', 'POST', f'{name}/_forcemerge?max_num_segments={limit}')
                sample('after')

            for limit in (2, 1):
                compare(limit)
    finally:
        docker('rm', '-fv', node)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(folder / f'run{run}.jsonl')
