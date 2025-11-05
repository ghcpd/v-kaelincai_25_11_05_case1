import json
import os
import sys
import time
import subprocess
import requests
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
TEST_DATA_PATH = os.path.join(ROOT, 'test_data.json')
LOG_PATH = os.path.join(ROOT, 'Project_A_PreFix', 'logs', 'pre_fix.log')
RESULTS = os.path.join(os.path.dirname(__file__), '..', 'results_pre.json')

SERVER_CMD = [sys.executable, os.path.join(ROOT, 'Project_A_PreFix', 'src', 'buggy_upload.py')]


def start_server():
    proc = subprocess.Popen(SERVER_CMD, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    time.sleep(1.0)
    return proc


def stop_server(proc):
    try:
        proc.terminate()
    except Exception:
        pass
    proc.wait(timeout=5)


def run_test_case(server_alive_check, session, case):
    url = 'http://127.0.0.1:5001/upload'
    typ = case['type']
    expectation = case['expected']

    if typ == 'normal' or typ == 'boundary' or typ == 'oversize' or typ == 'malformed':
        # create request payload according to spec
        size = case['payload_size']
        files = {'file': ('data.bin', b'x' * size)}
        try:
            start = time.time()
            resp = session.post(url, files=files, timeout=10)
            latency = time.time() - start
        except requests.exceptions.RequestException as exc:
            # Could be connection error if server died
            return {'case': case['id'], 'status': 'error', 'error': str(exc), 'server_alive': server_alive_check()} , latency if 'latency' in locals() else None

        passed = True
        # expected result: for oversize we expect server crash in pre-fix
        if case['type'] == 'oversize':
            passed = not server_alive_check()
        else:
            expected = case.get('expected', {}).get('status')
            passed = (expected is None) or (resp.status_code == expected)
        return {
            'case': case['id'],
            'status': 'ok',
            'http_status': resp.status_code,
            'body': resp.text,
            'server_alive': server_alive_check(),
            'latency': latency,
            'passed': passed
        }

    elif typ == 'concurrency':
        # spawn concurrent uploads; one of them oversize
        tasks = case.get('tasks', [])
        with ThreadPoolExecutor(max_workers=len(tasks)) as e:
            futures = []
            for t in tasks:
                files = {'file': ('data.bin', b'x' * t['size'])}
                futures.append(e.submit(lambda f: session.post(url, files=f, timeout=20), files))
            # collect
            results = []
            for fut in as_completed(futures):
                try:
                    resp = fut.result()
                    results.append({'http_status': resp.status_code, 'body': resp.text})
                except Exception as exc:
                    results.append({'error': str(exc)})
            passed = server_alive_check() == False
            return {'case': case['id'], 'status': 'ok', 'results': results, 'server_alive': server_alive_check(), 'passed': passed}


def server_alive_check(proc):
    return proc.poll() is None


def main():
    with open(TEST_DATA_PATH) as fh:
        cases = json.load(fh)

    # ensure logs exists
    log_file = os.path.join(os.path.dirname(__file__), '..', 'logs', 'pre_fix_run.log')

    proc = start_server()
    # function for check
    alive = lambda: server_alive_check(proc)

    session = requests.Session()

    results = []
    crash_count = 0
    latencies = []

    try:
        for case in cases:
            r = run_test_case(alive, session, case)
            results.append(r)
            if isinstance(r, dict) and not r.get('server_alive', True):
                crash_count += 1
            if isinstance(r, dict) and r.get('latency'):
                latencies.append(r.get('latency'))

            # allow brief cool-down
            time.sleep(0.5)

        # if server still alive, stop it
        if alive():
            stop_server(proc)
    except Exception as exc:
        print('Exception during tests:', exc)
        try:
            stop_server(proc)
        except Exception:
            pass
        raise

    passed_cases = sum(1 for r in results if r.get('passed'))
    summary = {
        'results': results,
        'metrics': {
            'crash_count': crash_count,
            'avg_latency': sum(latencies) / len(latencies) if latencies else None,
            'tested_cases': len(cases),
            'passed_cases': passed_cases
        }
    }

    with open(os.path.join(os.path.dirname(__file__), '..', 'results_pre.json'), 'w') as out:
        json.dump(summary, out, indent=2)

    # save perf
    perf_path = os.path.join(os.path.dirname(__file__), '..', 'performance', 'time_pre_fix.txt')
    os.makedirs(os.path.dirname(perf_path), exist_ok=True)
    with open(perf_path, 'w') as pf:
        if latencies:
            pf.write('\n'.join(str(s) for s in latencies))

    print('Pre-fix tests completed. Summary written to results_pre.json')

if __name__ == '__main__':
    main()
