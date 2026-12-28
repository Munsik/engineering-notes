"""Prospective offline-only Elasticsearch capture. No external URLs or existing nodes."""
import argparse
import gzip
import io
import json
import os
import platform
import re
import runpy
import shutil
import signal
import subprocess
import sys
import time
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from protocol import (A, ALT_WRITE, CLONE, D, F, HERE, LAB, META, MSEARCH, ORIGINAL, RUNS,
                      SEARCH, VERSIONS, alternate, check, digest, inspect_environment,
                      names_query, provenance, save, stamp)


def docker(*args):
    return subprocess.check_output(['docker', *args], text=True, timeout=120).strip()


class Trace:
    def __init__(self, origin, session, send, writer):
        self.origin, self.session, self.send, self.writer = origin, session, send, writer
        self.position = self.serial = 0

    def call(self, tag, method, path, data=None, ndjson=False, status=200):
        check(path.startswith('/') and not path.startswith('//'), 'invalid path')
        if isinstance(data, dict):
            data = json.dumps(data)
        kind = 'application/x-ndjson' if ndjson else 'application/json'
        at = stamp()
        result = self.send(self.session, method, self.origin + path, data=data,
                           headers={'Content-Type': kind}, allow_redirects=False, timeout=(4, 160))
        # Write the complete decoded body before any status or semantic checks.
        self.serial += 1
        self.writer.write(json.dumps([self.serial, at, stamp(), tag, method, path, kind, data,
                                      result.status_code, result.content.decode('utf-8')]) + '\n')
        self.writer.flush()
        check(result.status_code == status, (tag, result.status_code))
        body = result.json()
        if status == 200:
            check(not body.get('timed_out') and not body.get('error'), tag)
            check(body.get('_shards', {}).get('failed', 0) == 0, tag)
        return result

    def environment(self, prefix, version, cluster):
        rows = {k: self.call(prefix + '.' + k, 'GET', path).json() for k, path in META.items()}
        return inspect_environment(rows, version, cluster)

    def snapshot(self, prefix):
        self.call(prefix + '.metadata', 'GET', '/_data_stream' + D)
        self.call(prefix + '.mapping', 'GET', D + '/_mapping')
        self.call(prefix + '.data', 'POST', D + '/_search', SEARCH)
        return self.call(prefix + '.failures', 'POST', F + '/_search', SEARCH).json()['hits']['hits']

    def parent(self, method, url, **kwargs):
        tag, verb, path = ORIGINAL[self.position]
        check((method.upper(), url) == (verb, self.origin + path), ('unexpected original request', tag))
        self.position += 1
        data = kwargs.get('data')
        check(kwargs['headers']['Content-Type'] == ('application/x-ndjson' if tag == 'bulk'
                                                    else 'application/json'), 'content type')
        if tag == 'rollover':
            self.call('before.count', 'GET', D + '/_count')
            self.failed = self.snapshot('before')
        if tag == 'restore':
            self.restore = json.loads(data)
        if tag == 'cleanup':
            self.snapshot('after')
            self.call('values', 'POST', MSEARCH, names_query(), ndjson=True)
        return self.call('original.' + tag, verb, path, data, ndjson=tag == 'bulk',
                         status=404 if tag == 'empty' else 200)

    def companion(self):
        check(self.position == len(ORIGINAL), 'incomplete original run')
        clone, payload = alternate(self.restore, self.failed)
        self.call('companion.pipeline', 'PUT', CLONE, clone)
        self.call('companion.stream', 'PUT', '/_data_stream' + A)
        self.call('companion.bulk', 'POST', ALT_WRITE, payload, ndjson=True)
        self.call('companion.data', 'POST', A + '/_search', SEARCH)
        self.call('companion.repeat', 'POST', ALT_WRITE, payload, ndjson=True)
        self.call('companion.final', 'POST', A + '/_search', SEARCH)
        self.call('companion.metadata', 'GET', '/_data_stream' + A)


def run_original(requests, trace, target):
    with TemporaryDirectory(prefix='parse152-') as folder:
        tmp = Path(folder)
        for filename in ('run.py', 'remediate.console'):
            shutil.copyfile(LAB / filename, tmp / filename)
            check(digest(tmp / filename) == digest(LAB / filename), filename)
        def route(_session, method, url, **kwargs):
            return trace.parent(method, url, **kwargs)
        with patch.dict(os.environ, {'ES': trace.origin}), \
                patch.object(requests.Session, 'request', route), redirect_stdout(io.StringIO()):
            runpy.run_path(str(tmp / 'run.py'), run_name='__main__')
        with (target / 'summary.json').open('xb') as dst:
            dst.write((tmp / 'results/remediation.json').read_bytes())


def collect(requests, folder, version, seq, image):
    folder.mkdir()
    cluster = 'confirm152-' + version.replace('.', '') + '-' + str(seq) + '-' + os.urandom(5).hex()
    opts = ['--pull=never', '--cpus=1', '--memory=2600m', '-p', '127.0.0.1::9200',
            '-e', 'cluster.name=' + cluster, '-e', 'node.name=local152',
            '-e', 'discovery.type=single-node', '-e', 'xpack.security.enabled=false',
            '-e', 'xpack.ml.enabled=false', '-e', 'ingest.geoip.downloader.enabled=false',
            '-e', 'xpack.license.self_generated.type=trial', '-e', 'ES_JAVA_OPTS=-Xms1g -Xmx1g']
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
            for _ in range(180):
                try:
                    r = client.get(origin + META['license'], timeout=3, allow_redirects=False)
                    if r.status_code == 200 and r.json()['license']['status'] == 'active':
                        break
                except (requests.RequestException, KeyError, ValueError, TypeError):
                    pass
                time.sleep(1)
            else:
                raise TimeoutError('license')
            with gzip.open(folder / 'http.jsonl.gz', 'xt', encoding='utf-8') as writer:
                trace = Trace(origin, client, requests.Session.request, writer)
                first = trace.environment('start', version, cluster)
                run_original(requests, trace, folder)
                trace.companion()
                check(first == trace.environment('end', version, cluster), 'node identity changed')
                return first
    finally:
        docker('rm', '-fv', cid)


def capture(root):
    import requests
    files = provenance()
    check(not root.exists() and not root.is_symlink(), 'use a new output directory')
    endpoint = docker('context', 'inspect', '--format', '{{.Endpoints.docker.Host}}')
    check(endpoint.startswith('unix://') and os.environ.get('DOCKER_HOST', 'unix://').startswith('unix://'),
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
