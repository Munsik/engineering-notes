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
    kb = None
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
            template = '_index_template/review'
            for phase, typ in (('start', 'keyword'), ('edit', 'long'), ('restore', 'keyword')):
                body = {'index_patterns': ['review-*'], 'version': 12, '_meta': {'owner': 'lab'},
                        'template': {'mappings': {'properties': {'code': {'type': typ}}}}}
                api(phase, 'PUT', template, body)
                api(phase + '-labels', 'GET', template + '?filter_path=index_templates.index_template.version,index_templates.index_template._meta')
                api(phase + '-full', 'GET', template)
                api(phase + '-create', 'PUT', 'review-' + phase)
                api(phase + '-mapping', 'GET', 'review-*/_mapping')

            kb = docker('run', '--pull=never', '-d', '--network', 'container:' + node,
                        '--memory', '2304m', '--cpus', '2', '-e', 'SERVER_HOST=127.0.0.1',
                        '-e', 'ELASTICSEARCH_HOSTS=["http://127.0.0.1:9200"]',
                        '-e', 'TELEMETRY_ENABLED=false', '-e', 'XPACK_FLEET_AGENTS_ENABLED=false',
                        'docker.elastic.co/kibana/kibana:9.6.0')
            base = 'http://127.0.0.1:5601/api/'
            for _ in range(180):
                if docker('exec', node, 'sh', '-c', 'curl -so /dev/null -w "%{http_code}" ' + base + 'status || true') == '200':
                    break
                time.sleep(1)
            else:
                print(docker('logs', '--tail', '10', kb))
                raise TimeoutError('Kibana startup')

            def post(label, path, request, nd=False):
                reply = docker('exec', '-i', node, 'curl', '-sS', '--max-time', '60',
                               '-w', '\n%{http_code}', '-H', 'kbn-xsrf: lab', '-H', 'Content-Type: application/json',
                               '--data-binary', '@-', base + path, input=json.dumps(request).encode())
                raw, code = reply.rsplit('\n', 1)
                print(label, code, raw[:220], flush=True)
                assert code == '200', raw
                result = [json.loads(line) for line in raw.splitlines()] if nd else json.loads(raw)
                print(json.dumps(dict(step=label, method='POST', route='api/' + path, body=request,
                                      status=int(code), result=result), separators=(',', ':')), file=out, flush=True)

                return raw

            post('view', 'data_views/data_view', {'data_view': {'id': 'review-view', 'title': 'review-*'}})
            post('board', 'saved_objects/dashboard/review-board', {
                'attributes': {'title': 'Review', 'panelsJSON': '[]', 'optionsJSON': '{}',
                               'kibanaSavedObjectMeta': {'searchSourceJSON': json.dumps({'indexRefName': 'view'})}},
                'references': [{'type': 'index-pattern', 'id': 'review-view', 'name': 'view'}]})
            for label, extra in [('default', {}), ('deep', {'includeReferencesDeep': True})]:
                exported = post(label, 'saved_objects/_export',
                     {'objects': [{'type': 'dashboard', 'id': 'review-board'}], **extra}, True)
                dest = 'test-' + label
                post(label + '-space', 'spaces/space', {'id': dest, 'name': dest})
                route = 's/' + dest + '/api/saved_objects/_import'
                response = docker('exec', '-i', node, 'curl', '-sS', '--max-time', '60',
                                  '-w', '\n%{http_code}', '-H', 'kbn-xsrf: lab',
                                  '-F', 'file=@-;filename=objects.ndjson', 'http://127.0.0.1:5601/' + route,
                                  input=exported.encode())
                data, status = response.rsplit('\n', 1)
                print(label, status, data[:400], flush=True)
                print(json.dumps(dict(step=label + '-import', method='POST', route=route, body=exported,
                                      status=int(status), result=json.loads(data)), separators=(',', ':')),
                      file=out, flush=True)
    finally:
        if kb:
            docker('rm', '-fv', kb)
        docker('rm', '-fv', node)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(folder / f'run{run}.jsonl')
