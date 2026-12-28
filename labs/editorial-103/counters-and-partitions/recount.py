"""Recount archived results. No new product calls."""
import base64
import hashlib
import json
import zlib
from pathlib import Path

labs = Path(__file__).resolve().parents[2]
for n in (1, 2):
    path = labs / 'controlled/results' / f'path-{n}-stop-256.json'
    web = labs / 'replay/results' / f'web{n}.json'
    udp = json.loads(path.read_text())
    saved = json.loads(zlib.decompress(base64.b64decode(udp['ids'])))
    missing = set(range(udp['sent']['n'])) - set(saved)
    jobs = json.loads(web.read_text())['jobs']
    print(n, hashlib.sha256(path.read_bytes()).hexdigest(), udp['sent']['n'],
          len(missing), len(saved) - len(set(saved)), udp['delta']['socketDrops'],
          max(t['beat']['in']['system_packet_drops'] for t in udp['samples']))
    print(n, hashlib.sha256(web.read_bytes()).hexdigest(),
          jobs['advanced']['predictions']['count'], jobs['low']['predictions']['count'],
          jobs['population']['forecast_error'][1])
