import os
import time
import json
import logging
import subprocess
import threading
import requests
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = ROOT / 'logs' / 'log_post_fix.txt'

logging.basicConfig(level=logging.DEBUG)

SERVER_HOST = '127.0.0.1'
SERVER_PORT = 5002
BASE_URL = f'http://{SERVER_HOST}:{SERVER_PORT}'

TESTS_DATA_PATH = ROOT / 'data' / 'test_data.json'
RESULTS_PATH = ROOT / '..' / '..' / 'shared' / 'results' / 'results_post.json'


def start_server():
    env = os.environ.copy()
    proc = subprocess.Popen(["python", "src/fixed_app.py"], cwd=str(ROOT), stdout=open(LOG_PATH, 'ab'), stderr=open(LOG_PATH, 'ab'))
    time.sleep(1)
    return proc


def stop_server(proc):
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def gen_temp_file(size_bytes):
    fd, path = tempfile.mkstemp(prefix='upload_', suffix='.bin')
    os.close(fd)
    with open(path, 'wb') as f:
        remaining = size_bytes
        chunk = b'0' * 1024 * 1024
        while remaining > 0:
            to_write = min(len(chunk), remaining)
            f.write(chunk[:to_write])
            remaining -= to_write
    return path


class TestHarness:
    def __init__(self):
        self.results = {'tests': [], 'metrics': {'crash_count': 0, 'total': 0}, 'avg_latency-ms': None}

    def load_tests(self):
        with open(TESTS_DATA_PATH) as fh:
            self.tests = json.load(fh)

    def run(self):
        proc = start_server()
        time.sleep(0.5)
        latencies = []
        try:
            self.load_tests()
            for tcase in self.tests:
                self.results['metrics']['total'] += 1
                res = self.run_case(tcase)
                self.results['tests'].append(res)
                if 'time_ms' in res:
                    latencies.append(res['time_ms'])
                # ensure server alive
                try:
                    r = requests.get(f'{BASE_URL}/')
                    if r.status_code != 200:
                        logging.warning('Server main endpoint returned %s', r.status_code)
                except Exception as e:
                    logging.exception('Server not alive after test')
                    self.results['metrics']['crash_count'] += 1
            conc_case = [c for c in self.tests if c['id'] == 'concurrency'][0]
            self.results['metrics']['total'] += 1
            conc_res = self.run_concurrency_case(conc_case)
            self.results['tests'].append(conc_res)
        finally:
            stop_server(proc)
            if latencies:
                self.results['avg_latency-ms'] = sum(latencies)/len(latencies)
            os.makedirs(os.path.dirname(RESULTS_PATH), exist_ok=True)
            with open(RESULTS_PATH, 'w') as fh:
                json.dump(self.results, fh, indent=2)

    def run_case(self, tcase):
        t0 = time.time()
        result = {'id': tcase['id'], 'desc': tcase['desc'], 'expected': tcase['expected'], 'status': 'not-run'}
        try:
            if tcase['type'] == 'normal':
                files = {}
                for f in tcase['files']:
                    p = gen_temp_file(f['size'])
                    files['file'] = open(p, 'rb')
                r = requests.post(f'{BASE_URL}/upload', files=files, timeout=30)
                for f in files.values():
                    f.close()
                result['status_code'] = r.status_code
                result['body'] = r.text
                result['time_ms'] = int((time.time()-t0)*1000)
                result['observation'] = 'ok'
            elif tcase['type'] == 'oversize':
                p = gen_temp_file(tcase['files'][0]['size'])
                f = open(p, 'rb')
                r = requests.post(f'{BASE_URL}/upload', files={'file': f}, timeout=60)
                f.close()
                result['status_code'] = r.status_code
                result['body'] = r.text
                result['time_ms'] = int((time.time()-t0)*1000)
                result['observation'] = 'handled'
            elif tcase['type'] == 'malformed':
                import socket
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.connect((SERVER_HOST, SERVER_PORT))
                payload = b"POST /upload HTTP/1.1\r\nHost: localhost\r\nContent-Length: 100\r\nContent-Type: multipart/form-data; boundary=----WebKitFormBoundary\r\n\r\n--"
                s.send(payload)
                try:
                    resp = s.recv(4096)
                    result['status_code'] = 'socket-response'
                    result['body'] = resp.decode(errors='replace')
                except Exception as e:
                    result['status'] = 'error'
                    result['body'] = str(e)
                s.close()
                result['time_ms'] = int((time.time()-t0)*1000)
                result['observation'] = 'malformed-sent'
        except Exception as e:
            result['status'] = 'error'
            result['error'] = str(e)
            try:
                r = requests.get(f'{BASE_URL}/')
                result['server_alive'] = (r.status_code == 200)
            except Exception:
                result['server_alive'] = False
        return result

    def run_concurrency_case(self, tcase):
        n = tcase.get('concurrency', 6)
        threads = []
        results = []

        def worker(idx, file_spec, out_list):
            try:
                p = gen_temp_file(file_spec['size'])
                f = open(p, 'rb')
                r = requests.post(f'{BASE_URL}/upload', files={'file': f}, timeout=30)
                f.close()
                out_list.append({'idx': idx, 'status': r.status_code})
            except Exception as e:
                out_list.append({'idx': idx, 'error': str(e)})

        file_specs = tcase['files']
        for i in range(n):
            spec = file_specs[i % len(file_specs)]
            t = threading.Thread(target=worker, args=(i, spec, results))
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        try:
            r = requests.get(f'{BASE_URL}/', timeout=5)
            server_alive = (r.status_code == 200)
        except Exception:
            server_alive = False
            self.results['metrics']['crash_count'] += 1

        return {'id': tcase['id'], 'desc': tcase['desc'], 'concurrency_results': results, 'server_alive': server_alive}


if __name__ == '__main__':
    th = TestHarness()
    th.run()
