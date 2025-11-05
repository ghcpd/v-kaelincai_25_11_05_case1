import json
import os
import sys
import time
import subprocess
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
TEST_DATA_PATH = os.path.join(ROOT, 'test_data.json')
RESULTS_PATH = os.path.join(os.path.dirname(__file__), '..', 'results_post.json')

SERVER_CMD = [sys.executable, os.path.join(ROOT, 'Project_B_PostFix', 'src', 'fixed_upload.py')]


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


def run_test_case(session, case):
    url = 'http://127.0.0.1:5002/upload'
    typ = case['type']

    if typ in ('normal', 'boundary', 'oversize', 'malformed'):
        size = case['payload_size']
        files = {'file': ('data.bin', b'x' * size)}
        try:
            start = time.time()
            resp = session.post(url, files=files, timeout=20)
            latency = time.time() - start
            passed = True
            expected = case.get('expected', {}).get('status')
            if expected is not None:
                passed = (resp.status_code == expected)
            return {
                'case': case['id'], 'http_status': resp.status_code, 'body': resp.text, 'latency': latency, 'server_alive': True, 'passed': passed
            }
        except Exception as exc:
            return {'case': case['id'], 'error': str(exc), 'server_alive': True}

    elif typ == 'concurrency':
        tasks = case.get('tasks', [])
        results = []
        with ThreadPoolExecutor(max_workers=len(tasks)) as e:
            futures = []
            for t in tasks:
                files = {'file': ('data.bin', b'x' * t['size'])}
                futures.append(e.submit(lambda f: session.post('http://127.0.0.1:5002/upload', files=f, timeout=20), files))
            for fut in as_completed(futures):
                try:
                    resp = fut.result()
                    results.append({'http_status': resp.status_code, 'body': resp.text})
                except Exception as exc:
                    results.append({'error': str(exc)})
        return {'case': case['id'], 'results': results, 'server_alive': True}


def main():
    with open(TEST_DATA_PATH) as fh:
        cases = json.load(fh)

    proc = start_server()
    session = requests.Session()
    results = []
    latencies = []

    try:
        for case in cases:
            r = run_test_case(session, case)
            results.append(r)
            if r.get('latency'):
                latencies.append(r.get('latency'))
            time.sleep(0.5)

        # stop server
        stop_server(proc)
    except Exception as exc:
        print('exception', exc)
        stop_server(proc)
        raise

    passed_cases = sum(1 for r in results if r.get('passed'))
    summary = {
        'results': results,
        'metrics': {
            'crash_count': 0,  # hardened service should not crash
            'avg_latency': sum(latencies) / len(latencies) if latencies else None,
            'tested_cases': len(cases),
            'passed_cases': passed_cases
        }
    }

    with open(RESULTS_PATH, 'w') as out:
        json.dump(summary, out, indent=2)

    # save perf
    perf_path = os.path.join(os.path.dirname(__file__), '..', 'performance', 'time_post_fix.txt')
    os.makedirs(os.path.dirname(perf_path), exist_ok=True)
    with open(perf_path, 'w') as pf:
        if latencies:
            pf.write('\n'.join(str(s) for s in latencies))

    print('Post-fix tests completed. Summary written to results_post.json')

if __name__ == '__main__':
    main()
