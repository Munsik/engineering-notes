"""Local Docker image only. Pass a new output directory."""
import json
import subprocess
import sys
import time
from pathlib import Path

out = Path(sys.argv[1])
out.mkdir()
extend = sys.argv[2:] == ['--extend']
log = (out / 'responses.jsonl').open('x')


def docker(*args, data=None):
    return subprocess.check_output(['docker', *args], text=True, input=data, timeout=120).strip()


def api(method, path, body=None, allow=False):
    raw = docker('exec', '-i', node, 'curl', '-sS', '-w', '\n%{http_code}', '-X', method,
                 '-H', 'Content-Type: application/json', 'http://127.0.0.1:9200/' + path,
                 '--data-binary', '@-', data=json.dumps(body) if isinstance(body, dict) else body or '')
    data, code = raw.rsplit('\n', 1)
    result = json.loads(data)
    print(json.dumps([method, path, code, result]), file=log, flush=True)
    if not allow and (int(code) >= 400 or result.get('errors')):
        raise ValueError(path, str(result)[:360])
    return result


def bulk(name, docs):
    data = ''.join('{"create":{}}\n' + json.dumps(doc) + '\n' for doc in docs)
    api('POST', name + '/_bulk?refresh=true&filter_path=errors,items.*.error', data)


def counters():
    for kind in ('counter', 'gauge'):
        idx = 'drops-' + kind
        api('PUT', idx, {
            'settings': {'index.mode': 'time_series', 'index.routing_path': ['agent.name'],
                         'index.number_of_replicas': 0, 'index.time_series.start_time': '2026-01-01T00:00:00Z',
                         'index.time_series.end_time': '2026-01-02T00:00:00Z'},
            'mappings': {'properties': {
                '@timestamp': {'type': 'date'},
                'agent.name': {'type': 'keyword', 'time_series_dimension': True},
                'filebeat_input.input': {'type': 'keyword'},
                'filebeat_input.system_packet_drops': {'type': 'long', 'time_series_metric': kind}}}})
        bulk(idx, [{'@timestamp': (1767225600000 + [0, 120000, 299999][i-1] if extend else f'2026-01-01T00:0{i}:00Z'), 'agent.name': 'receiver',
                    'filebeat_input.input': 'udp', 'filebeat_input.system_packet_drops': v}
                   for i, v in enumerate([3, 5, 9], 1)])
        result = api('POST', '_query', {'query': f'''TS {idx}
| WHERE @timestamp >= TO_DATETIME("2026-01-01T00:00:00Z") AND @timestamp < TO_DATETIME("2026-01-01T00:05:00Z") AND filebeat_input.input == "udp"
| STATS drops = SUM(INCREASE(filebeat_input.system_packet_drops)) BY t = TBUCKET(5 minutes), agent.name
| SORT t'''}, allow=True)
        print(idx, str(result)[:310], flush=True)


def stamp(i):
    return 1767225600000 + i * 3600000


def jobs():
    api('PUT', 'downloads', {'settings': {'number_of_replicas': 0}, 'mappings': {'properties': {
        '@timestamp': {'type': 'date'}, 'user.id': {'type': 'keyword'}}}})
    bulk('downloads', [{'@timestamp': stamp(i), 'user.id': who} for i in range(337 + extend)
                       for who, n in [('A', 10), ('B', 70)] for _ in range(n if i != 336 else 40)])
    for name in ('shared', 'separate'):
        detector = {'function': 'high_count'}
        if name == 'separate':
            detector['partition_field_name'] = 'user.id'
        job = '_ml/anomaly_detectors/' + name
        feed = '_ml/datafeeds/feed-' + name
        api('PUT', job, {'analysis_config': {'bucket_span': '1h', 'influencers': ['user.id'],
                                             'detectors': [detector]},
                         'analysis_limits': {'model_memory_limit': '32mb'},
                         'data_description': {'time_field': '@timestamp'}})
        api('PUT', feed, {'indices': ['downloads'], 'job_id': name, 'query_delay': '60s'})
        api('POST', job + '/_open')
        api('POST', feed + '/_start', {'start': str(stamp(0)), 'end': str(stamp(337 + extend))})
        for _ in range(100):
            time.sleep(1)
            if api('GET', job + '/_stats?filter_path=jobs.state')['jobs'][0]['state'] == 'closed':
                break
        else:
            raise TimeoutError(name)
        api('GET', job + '/_stats?filter_path=jobs.data_counts')
        if extend:
            api('GET', job + f'/results/buckets?start={stamp(336)}&end={stamp(337)}&exclude_interim=true')
        for key in ('records', 'influencers'):
            result = api('GET', job + '/results/' + key + f'?start={stamp(336)}&end={stamp(337)}&exclude_interim=true')
            print(name, key, str(result)[:300], flush=True)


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
    counters()
    jobs()
finally:
    docker('rm', '-f', '-v', node)
    log.close()
