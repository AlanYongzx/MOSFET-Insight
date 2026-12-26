"""Test the public files without touching an existing device library."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from contextlib import contextmanager
import time
from urllib.request import urlopen, Request

@contextmanager
def temporary_library():
    directory = tempfile.TemporaryDirectory()
    try:
        yield directory.name
    finally:
        # Windows can keep handles open briefly after the venv launcher exits.
        for attempt in range(31):
            try:
                directory.cleanup()
                break
            except PermissionError:
                if attempt == 30:
                    raise
                time.sleep(.2)

def run():
    with temporary_library() as tmp:
        log = Path(tmp) / 'startup.log'
        with log.open('wb') as stream:
            server = subprocess.Popen([sys.executable, '-u', 'launcher.py', '--quiet'],
                env=dict(os.environ, MOS_DATA=tmp, PYTHONIOENCODING='utf8'),
                stdout=stream, stderr=subprocess.STDOUT)
            try:
                for _ in range(600):
                    output = log.read_text('utf8', errors='replace')
                    if 'MOSFET Insight V3.10   http://' in output:
                        break
                    if server.poll() is not None:
                        raise RuntimeError(output)
                    time.sleep(.2)
                else:
                    raise TimeoutError(output)
                url = output.split('MOSFET Insight V3.10   ')[1].splitlines()[0]
                def api(route, payload=None):
                    req = Request(url + route, headers={'X-Insight':'1','Content-Type':'application/json'},
                        data=None if payload is None else json.dumps(payload).encode())
                    with urlopen(req, timeout=90) as response:
                        return json.load(response)
                with urlopen(url) as page:
                    assert b'pulse37.js' in page.read()
                devices = api('api')
                assert len(devices) == 8, (len(devices),output)
                for d in devices:
                    k = d['id']
                    assert d['items'] and 'series' in api('curves/'+k)
                    assert 'curve' in api('thermal/'+k)
                    assert api('export/'+k+'/json')
                with open('waveforms/power37.csv', encoding='utf-8-sig') as file:
                    rows = csv.reader(file)
                    next(rows)
                    wave = [[float(t)/1000,*map(float,p)] for t,*p in rows]
                result = api('thermal/'+k, dict(version=d['version'], network='manual',
                    rc=[[.2,.001],[.6,.01]], tc=50, limit=125, wave=wave, interp='linear',
                    repeat=2, alpha=.005, beta=.001))
                assert result['peak']>result['final']>50 and not result['over']
                print('PASS',len(devices),'PDFs, peak =',result['peak'],'energy =',result['energy'])
            finally:
                if os.name == 'nt' and server.poll() is None:
                    # Include the child interpreter of the Windows venv launcher.
                    subprocess.run(['taskkill', '/PID', str(server.pid), '/T', '/F'],
                                   capture_output=True, timeout=10)
                if server.poll() is None:
                    server.terminate()
                server.wait(timeout=10)

if __name__ == '__main__':
    run()
