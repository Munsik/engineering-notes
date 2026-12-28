"""One sender, one bound socket per condition, no collector or storage."""
import json
import platform
import socket

out = {'kernel':platform.release(),'python':platform.python_version(),'conditions':[]}
for size in (4096,262144):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as rx, socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as tx:
        rx.bind(('127.0.0.1',0))
        rx.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,size)
        data = [str(i).encode().ljust(512,b' ') for i in range(64)]
        sent = [tx.sendto(b,rx.getsockname()) for b in data]
        rx.settimeout(0.5)
        seen = []
        while True:
            try:
                packet = rx.recv(65535)
            except socket.timeout:
                break
            assert packet == data[int(packet)]
            seen.append(int(packet))
        out['conditions'].append({'requested':size,'effective':rx.getsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF),
                                  'sent_bytes':sent,'received_ids':seen})
print(json.dumps(out))
