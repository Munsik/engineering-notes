"""Explicit opt-in only. New output directory, new networkless node for every trial."""
import argparse
import json
import os
import platform
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from cases import CPU, HEAP, MEMORY, POLL_LIMIT, VERSIONS, calls, image, manifest


def docker(*args, payload=None, timeout=120):
    return subprocess.run(['docker', *args], input=payload, text=True,
                          stdout=subprocess.PIPE, timeout=timeout, check=True).stdout.strip()


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def capture(version, attempt, destination, digest):
    options = ['discovery.type=single-node', 'network.host=127.0.0.1', 'http.port=9200',
               'path.repo=/usr/share/elasticsearch/data/repo', 'xpack.security.enabled=false',
               'xpack.ml.enabled=false', 'xpack.license.self_generated.type=basic',
               'ingest.geoip.downloader.enabled=false',
               f'ES_JAVA_OPTS=-Xms{HEAP}m -Xmx{HEAP}m -XX:ActiveProcessorCount={CPU}']
    with destination.open('x', encoding='utf-8') as fp:
        def record(**fields):
            print(json.dumps(dict(utc=timestamp(), **fields), ensure_ascii=False,
                             separators=(',', ':')), file=fp, flush=True)

        cid = docker('create', '--pull=never', '--network=none', '--memory', f'{MEMORY}m',
                     '--cpus', str(CPU), *(x for item in options for x in ('-e', item)), digest)
        if not re.fullmatch(r'[0-9a-f]{64}', cid):
            raise RuntimeError('Unexpected container id')
        try:
            inspection = json.loads(docker('inspect', '--format', '{{json .HostConfig}}', cid))
            if (inspection['NetworkMode'] != 'none' or inspection.get('Binds') or
                    inspection.get('PortBindings') or inspection.get('PublishAllPorts') or
                    inspection.get('Privileged') or inspection['Memory'] != MEMORY*2**20 or
                    inspection['NanoCpus'] != CPU*10**9):
                raise RuntimeError('Isolation or resource limits not as planned')
            record(version=version, attempt=attempt, tag=image(version), digest=digest,
                   cpu=CPU, memory_mib=MEMORY, heap_mib=HEAP, network='none',
                   python=platform.python_version(), manifest=manifest())
            docker('start', cid)
            base = 'http://127.0.0.1:9200/'
            for _ in range(120):
                try:
                    probe = docker('exec', cid, 'curl', '-q', '-s', '--noproxy', '*',
                                   '--max-time', '3', '-f', base+'_license?filter_path=license.status')
                    if json.loads(probe).get('license', {}).get('status') == 'active':
                        break
                except (subprocess.CalledProcessError, ValueError):
                    pass
                time.sleep(1)
            else:
                raise TimeoutError('No active license on the disposable node')

            for name, method, path, body in calls(version):
                payload = None if body is None else json.dumps(body)
                extra = [] if body is None else ['-H', 'Content-Type: application/json', '--data-binary', '@-']
                for _ in range(POLL_LIMIT if name.startswith('poll-') else 1):
                    output = docker('exec', '-i', cid, 'curl', '-q', '-sS', '--noproxy', '*',
                                    '--max-time', '90', '-X', method, '-w', '\n%{http_code}',
                                    *extra, base+path, payload=payload)
                    content, code = output.rsplit('\n', 1)
                    try:
                        reply = json.loads(content)
                    except ValueError:
                        reply = {'non_json_body': content}
                    record(step=name, method=method, path=path, body=body, status=int(code), response=reply)
                    if name.startswith('pattern-'):
                        # Keep the second control if the first pattern reproduces the documented issue.
                        break
                    if (code not in ('200', '201') or 'non_json_body' in reply or
                            'error' in reply or reply.get('timed_out')):
                        raise RuntimeError(f'{name} returned {code}. Inspect the recorded response.')
                    if name == 'root' and reply['version']['number'] != version:
                        raise RuntimeError('Image tag does not match server version')
                    if not name.startswith('poll-'):
                        break
                    snap, = reply['snapshots']
                    if snap['state'] == 'SUCCESS':
                        break
                    if snap['state'] != 'IN_PROGRESS':
                        raise RuntimeError(f'{name} stopped in {snap["state"]}')
                    time.sleep(1)
                else:
                    raise TimeoutError(name)
            record(done=True)
        finally:
            docker('rm', '-fv', cid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', required=True, type=Path, metavar='NEW_DIRECTORY')
    args = parser.parse_args()
    if os.getenv('DOCKER_HOST') or os.getenv('DOCKER_TLS_VERIFY'):
        raise SystemExit('Use a local Docker context with no host or TLS overrides.')
    endpoint = docker('context', 'inspect', '--format', '{{.Endpoints.docker.Host}}')
    if not endpoint.startswith('unix:///'):
        raise SystemExit('Only a local Unix socket is supported.')
    digests = {v: docker('image', 'inspect', '--format', '{{.Id}}', image(v)) for v in VERSIONS}
    if not all(re.fullmatch(r'sha256:[0-9a-f]{64}', d) for d in digests.values()):
        raise SystemExit('No matching local image')
    args.capture.mkdir(exist_ok=False)
    for version in VERSIONS:
        for attempt in (1, 2):
            path = args.capture/f'{version}-run{attempt}.jsonl'
            print('Starting', path, flush=True)
            capture(version, attempt, path, digests[version])
    print('Capture complete. Run verify.py separately before interpreting the results.')


if __name__ == '__main__':
    main()
