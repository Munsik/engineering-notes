"""Compare startup at two memory limits on fresh isolated nodes."""
from pathlib import Path
import subprocess
import time
import json
import sys

IMAGE = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
HERE = Path(__file__).resolve().parent


def docker(*args, data=None):
    return subprocess.check_output(['docker', *args], input=data, timeout=120).decode().strip()


def capture(limit):
    node = docker('run', '--pull=never', '-d', '--network', 'none', '--cpus', '2',
                  '--memory', limit, '--memory-swap', limit,
                  '-e', 'discovery.type=single-node', '-e', 'node.name=triage',
                  '-e', 'network.host=127.0.0.1', '-e', 'xpack.security.enabled=false',
                  '-e', 'xpack.license.self_generated.type=basic',
                  '-e', 'ingest.geoip.downloader.enabled=false',
                  '-e', 'ES_JAVA_OPTS=-Xms512m -Xmx512m -XX:+AlwaysPreTouch', IMAGE)
    try:
        def state():
            return json.loads(docker('inspect', '--format', '{{json .State}}', node))

        def query(route):
            return docker('exec', node, 'curl', '-gs', '--max-time', '10', '-w',
                          '\n%{http_code}', 'http://127.0.0.1:9200/' + route).rsplit('\n', 1)

        rows = []
        for _ in range(90):
            if state()['Status'] == 'exited':
                break
            try:
                if 'basic' in query('_license?filter_path=license.type')[0]:
                    break
            except subprocess.CalledProcessError:
                pass
            time.sleep(1)
        else:
            raise TimeoutError('neither ready nor exited')
        if state()['Running']:
            for line in ['GET ?filter_path=version.number', 'GET _license?filter_path=license.type',
                         *(HERE.parent / 'node-triage.console').read_text().splitlines()]:
                if line.startswith('GET '):
                    body, code = query(line[4:])
                    rows.append(dict(request=line, code=int(code), body=body))
        return dict(limit=limit, state=state(), rows=rows)
    finally:
        docker('rm', '-fv', node)


def main(out):
    out.mkdir(parents=True, exist_ok=False)
    for rep in (1, 2):
        data = dict(image=docker('image', 'inspect', '--format', '{{.Id}} {{.Architecture}}', IMAGE),
                    engine=docker('version', '--format', '{{.Server.Version}}'),
                    shell=docker('run', '--pull=never', '--rm', '-i', '--network', 'none',
                                 '--entrypoint', 'bash', IMAGE, '-s',
                                 data=(HERE.parent / 'exit-status.sh').read_bytes()),
                    cases=[capture(limit) for limit in ('1400m', '384m')])
        (out / f'run{rep}.json').write_text(json.dumps(data, indent=2) + '\n')
        for case in data['cases']:
            print(rep, case['limit'], case['state'], [r['code'] for r in case['rows']], flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]))

