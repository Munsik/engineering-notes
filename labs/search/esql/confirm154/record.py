"""Collect bounded synthetic data on disposable local Docker nodes only."""
import argparse
import gzip
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

from protocol import (HERE, META, RUNS, VERSIONS, check, compact, digest, inspect_environment,
                      protocol, provenance, save, stamp, status_for)


def docker(*args):
    return subprocess.check_output(['docker', *args], text=True, timeout=120).strip()


def collect(requests, folder, version, seq, image):
    folder.mkdir()
    cluster = 'esql-confirm154-' + version.replace('.', '') + '-' + str(seq) + '-' + os.urandom(5).hex()
    opts = ['--pull=never', '--cpus=1', '--memory=2600m', '-p', '127.0.0.1::9200',
            '-e', 'cluster.name=' + cluster, '-e', 'node.name=local154',
            '-e', 'discovery.type=single-node', '-e', 'xpack.security.enabled=false',
            '-e', 'xpack.ml.enabled=false', '-e', 'ingest.geoip.downloader.enabled=false',
            '-e', 'xpack.license.self_generated.type=basic', '-e', 'ES_JAVA_OPTS=-Xms1g -Xmx1g']
    check(shutil.disk_usage(folder).free >= 1 << 30, 'insufficient output space')
    print(stamp(), folder.name, flush=True)
    cid = docker('run', '-d', *opts, image)
    check(re.fullmatch(r'[a-f0-9]{64}', cid), 'container ID')
    try:
        check(docker('inspect', '-f', '{{.Image}}', cid) == image, 'image mismatch')
        host = docker('port', cid, '9200/tcp')
        check(re.fullmatch(r'127\.0\.0\.1:\d+', host), 'not loopback')
        origin = 'http://' + host
        save(folder / 'node.json', {'cluster': cluster, 'version': version, 'run': seq,
                                    'image': image, 'opts': opts, 'utc': stamp()})
        with requests.Session() as client:
            client.trust_env = False
            deadline = time.monotonic() + 240
            with (folder / 'ready.jsonl').open('x') as f:
                while time.monotonic() < deadline:
                    active = False
                    try:
                        r = client.get(origin + META['license'], timeout=3, allow_redirects=False)
                        stage = r.status_code
                        if stage == 200:
                            active = r.json().get('license') == {'status': 'active', 'type': 'basic'}
                    except (requests.RequestException, ValueError, TypeError):
                        stage = 'not ready'
                    f.write(compact([stamp(), stage, active]) + '\n')
                    f.flush()
                    if active:
                        break
                    time.sleep(1)
                else:
                    raise TimeoutError('license initialization')
            first, last = {}, {}
            deadline = time.monotonic() + 900
            with gzip.open(folder / 'http.jsonl.gz', 'xt', encoding='utf-8') as writer:
                for n, (tag, method, path, body) in enumerate(protocol(version), 1):
                    check(time.monotonic() < deadline, 'capture time limit')
                    check(path.startswith('/') and not path.startswith('//'), tag)
                    raw = isinstance(body, str)
                    kind = 'application/x-ndjson' if raw else 'application/json'
                    data = body if body is None or raw else compact(body)
                    if tag == 'scope.create':
                        inspect_environment(first, version, cluster)
                    row = dict(n=n, tag=tag, method=method, path=path, kind=kind, body=data,
                               utc=stamp(), start_ns=time.monotonic_ns())
                    try:
                        r = client.request(method, origin + path, data=data, headers={'Content-Type': kind},
                                           timeout=(4, 90), allow_redirects=False)
                    except requests.RequestException as exc:
                        row.update(end_ns=time.monotonic_ns(), failure=type(exc).__name__)
                        writer.write(compact(row) + '\n')
                        raise RuntimeError(('transport', tag)) from None
                    row.update(end_ns=time.monotonic_ns(), status=r.status_code,
                               response=r.content.decode('utf-8'), warning=r.headers.get('Warning'))
                    writer.write(compact(row) + '\n')
                    writer.flush()
                    check(r.status_code == status_for(tag, version), (tag, r.status_code))
                    result = r.json()
                    if r.status_code < 300:
                        if path.startswith('/_query'):
                            check(result.get('is_partial') is False, ('partial or unknown',tag))
                        check(not any(result.get(k) for k in ('errors', 'error', 'timed_out')), tag)
                        check(result.get('_shards', {}).get('failed', 0) == 0, tag)
                    if tag.startswith('start.'):
                        first[tag[6:]] = result
                    if tag.startswith('end.'):
                        last[tag[4:]] = result
            token = inspect_environment(first, version, cluster)
            check(token == inspect_environment(last, version, cluster), 'node identity changed')
            return token
    finally:
        docker('rm', '-fv', cid)
        save(folder / 'removed.json', {'removed': True, 'utc': stamp()})


def capture(root):
    import requests
    files = provenance()
    check(not root.exists() and not root.is_symlink(), 'use a new output directory')
    endpoint = docker('context', 'inspect', '--format', '{{.Endpoints.docker.Host}}')
    check(endpoint.startswith('unix:///') and os.environ.get('DOCKER_HOST', 'unix:///').startswith('unix:///'),
          'use a local Unix socket')
    images = {}
    for version in VERSIONS:
        tag = 'docker.elastic.co/elasticsearch/elasticsearch:' + version
        image = docker('image', 'inspect', '-f', '{{.Id}}', tag)
        check(re.fullmatch(r'sha256:[0-9a-f]{64}', image), 'missing local image')
        images[version] = {'tag': tag, 'id': image}
    root.mkdir()
    save(root / 'start.json', {'utc': stamp(), 'images': images, 'pins': files,
        'requests': requests.__version__, 'python': platform.python_version(),
        'arch': platform.machine(), 'docker': docker('version', '--format', '{{.Server.Version}}')})
    ids = set()
    for version, n in RUNS:
        check(provenance() == files, 'source changed')
        token = collect(requests, root / f'{version}-{n}', version, n, images[version]['id'])
        check(token not in ids, 'reused cluster')
        ids.add(token)
        from verify import verify_one
        verify_one(root / f'{version}-{n}', version, n, images[version]['id'])
    check(provenance() == files, 'source changed during capture')
    save(root / 'manifest.json', {'utc': stamp(), 'sha256': {
        p.relative_to(root).as_posix(): digest(p) for p in sorted(root.rglob('*')) if p.is_file()}})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('inputs', 'capture'))
    parser.add_argument('--output', type=Path, default=HERE / 'captures')
    args = parser.parse_args()
    if args.mode == 'inputs':
        print(json.dumps(provenance(), indent=2))
    else:
        check(sys.dont_write_bytecode and __debug__, 'use python3 -B without optimization')
        def interrupt(number, _frame):
            raise SystemExit(128 + number)
        signal.signal(signal.SIGTERM, interrupt)
        capture(args.output)
