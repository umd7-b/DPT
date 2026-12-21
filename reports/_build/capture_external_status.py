"""Capture one real external extraction state in a report-owned runtime."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'reports/_build'
ASSETS = ROOT / 'reports/assets'
ASSETS.mkdir(parents=True, exist_ok=True)
NODE_SCRIPT = BUILD / 'capture_external_status.mjs'
CHROME = Path('C:/Program Files/Google/Chrome/Application/chrome.exe')

if __name__ == '__main__' and '--server' in sys.argv:
    sys.path.insert(0, str(ROOT))
    from app import external_config
    external_config.RUNTIME = BUILD / 'capture_runtime'
    from app.server import AppServer, PortraitService
    with AppServer(('127.0.0.1', 8768), PortraitService()) as server:
        server.serve_forever()
elif __name__ == '__main__':
    process_flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    processes = []
    logfile = (BUILD / 'capture_server.log').open('w', encoding='utf8')
    try:
        server = subprocess.Popen([sys.executable, '-X', 'utf8', '-B', __file__, '--server'], cwd=ROOT,
                                  stdout=logfile, stderr=logfile, creationflags=process_flags)
        processes.append(server)
        browser = subprocess.Popen([str(CHROME), '--headless=new', '--no-sandbox', '--disable-gpu',
                                    '--disable-gpu-sandbox', '--in-process-gpu', '--no-first-run',
                                    '--no-default-browser-check', '--disable-background-networking',
                                    '--remote-debugging-port=9228', '--user-data-dir=' + str(BUILD / 'capture_chrome'), 'about:blank'],
                                   cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=process_flags)
        processes.append(browser)
        for url in ['http://127.0.0.1:8768/api/overview', 'http://127.0.0.1:9228/json/version']:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(url, timeout=2) as response:
                        response.read()
                    break
                except Exception:
                    time.sleep(.2)
            else:
                raise RuntimeError('Server did not become ready: ' + url)
        completed = subprocess.run(['node', str(NODE_SCRIPT)], cwd=ROOT, capture_output=True, text=True, encoding='utf8', timeout=120)
        print(completed.stdout)
        print(completed.stderr)
        if completed.returncode:
            raise RuntimeError('Capture failed')
    finally:
        for process in reversed(processes):
            process.terminate()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
        logfile.close()
