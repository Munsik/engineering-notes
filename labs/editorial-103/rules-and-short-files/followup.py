"""Local Docker image only. Pass a new output directory."""
import json
import subprocess
import sys
import time
from pathlib import Path

out = Path(sys.argv[1])
out.mkdir()
log = (out / 'responses.jsonl').open('x')


def docker(*args, data=None):
    return subprocess.check_output(['docker', *args], text=True, input=data, timeout=120).strip()


def api(method, path, body=None, allow=False):
    raw = docker('exec', '-i', node, 'curl', '-sS', '-D', '-', '-w', '\n%{http_code}', '-X', method,
                 '-H', 'Expect:', '-H', 'Content-Type: application/json', 'http://127.0.0.1:9200/' + path,
                 '--data-binary', '@-', data=json.dumps(body) if isinstance(body, dict) else body or '')
    data, code = raw.rsplit('\n', 1)
    head, data = data.split('\n\n', 1)
    warnings = [x for x in head.splitlines() if x.lower().startswith('warning:')]
    if not data.startswith('{'):
        (out / 'unexpected.txt').write_text(raw)
    result = json.loads(data)
    print(json.dumps([method, path, code, result, warnings]), file=log, flush=True)
    if not allow and (int(code) >= 400 or result.get('errors')):
        raise ValueError(path, str(result)[:360])
    return result


def test():
    for fn in ('count', 'rare', 'freq_rare'):
        for flag in (0, 1, 2):
            detector = dict(function=fn, by_field_name='code', over_field_name='ip')
            if flag:
                detector['custom_rules'] = [dict(actions=['skip_result'], conditions=[
                    dict(applies_to='actual' if flag == 1 else 'time', operator='gt', value=1)])]
            body = dict(analysis_config=dict(bucket_span='5m', detectors=[detector]),
                        data_description=dict(time_field='time'))
            job = fn.replace('_', '-') + '-' + str(flag)
            result = api('PUT', '_ml/anomaly_detectors/' + job, body, allow=True)
            print(fn, flag, result.get('status', 'created'), result.get('error', {}).get('reason', ''))


image = 'docker.elastic.co/elasticsearch/elasticsearch:9.6.0'
node = docker('run', '--pull=never', '-d', '--network=none', '--memory=3g',
              '-e', 'discovery.type=single-node', '-e', 'xpack.security.enabled=false',
              '-e', 'xpack.license.self_generated.type=trial', '-e', 'ES_JAVA_OPTS=-Xms1g -Xmx1g', image)
try:
    print(docker('inspect', '--format', '{{.Image}}', node))
    for _ in range(90):
        time.sleep(1)
        if docker('exec', node, 'sh', '-c', 'curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:9200/ || true') == '200':
            break
    api('GET', '?filter_path=version.number')
    for _ in range(30):
        if api('GET', '_license?filter_path=license.type,license.status', allow=True).get('license', {}).get('type') == 'trial':
            break
        time.sleep(1)
    else:
        raise TimeoutError('trial')
    test()
finally:
    docker('rm', '-f', '-v', node)
    log.close()

beat = 'docker.elastic.co/beats/filebeat:9.5.5'
node = docker('run', '--pull=never', '-d', '--network=none', '--entrypoint', 'sh', beat, '-c', 'sleep 90')
try:
    print(docker('inspect', '--format', '{{.Image}}', node))
    cfg = """filebeat.inputs:
- type: filestream
  id: short-file
  paths: ['/tmp/sample.log']
  prospector.scanner.check_interval: 1s
output.console:
  pretty: false
"""
    docker('exec', '-i', node, 'sh', '-c', 'cat >/tmp/test.yml', data=cfg)
    for i in range(1, 5):
        if i < 4:
            docker('exec', '-i', node, 'sh', '-c', 'cat >>/tmp/sample.log', data=str(i) + 'x'*510 + '\n')
        if i == 1:
            docker('exec', '-d', node, 'sh', '-c',
                   'filebeat -e -c /tmp/test.yml >/tmp/events 2>/tmp/diag')
        time.sleep(6 if i < 4 else 12)
        data = docker('exec', node, 'sh', '-c', 'wc -c </tmp/sample.log; cat /tmp/events')
        size, *events = data.splitlines()
        print(size, [json.loads(e)['message'][0] for e in events])
        (out / (size.strip() + ('-late' if i == 4 else '') + '.jsonl')).write_text(''.join(e+'\n' for e in events))
    if not events:
        print(docker('exec', node, 'tail', '-2', '/tmp/diag'))
finally:
    docker('rm', '-f', '-v', node)
