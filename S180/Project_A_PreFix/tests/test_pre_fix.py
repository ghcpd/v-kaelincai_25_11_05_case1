import os
import time
import requests
import threading
import json

BASE = 'http://127.0.0.1:5001'

def run_upload(name, size, results, idx):
    data = b'a' * size
    files = {'file': (name, data)}
    try:
        start = time.time()
        r = requests.post(BASE + '/upload', files=files, timeout=10)
        elapsed = time.time() - start
        results[idx] = {'status_code': r.status_code, 'text': r.text, 'elapsed': elapsed}
    except Exception as e:
        results[idx] = {'exception': str(e)}


def test_oversize_crash():
    # send 150MB payload, expecting server to crash (process exit)
    r = None
    try:
        data = b'a' * (150 * 1024 * 1024)
        files = {'file': ('large.bin', data)}
        r = requests.post(BASE + '/upload', files=files, timeout=20)
    except Exception as e:
        # The pre-fix app may have crashed; the test ensures we observed a connection error
        assert 'Connection' in str(e) or 'Read timed out' in str(e) or 'Broken pipe' in str(e)
        return
    # If we got a response, that's still considered a failure for this pre-fix test
    assert False, f"Expected server crash, but got response: {r.status_code} {r.text}"


def test_concurrent_with_one_crashing():
    # Start 5 concurrent uploads, 4 small, 1 very large
    results = [None] * 5
    threads = []
    sizes = [1024, 1024, 1024, 1024, 150 * 1024 * 1024]
    names = [f's{i}.bin' for i in range(5)]
    for i in range(5):
        t = threading.Thread(target=run_upload, args=(names[i], sizes[i], results, i))
        threads.append(t)
        t.start()
    for t in threads:
        t.join()

    # If the server crashed, some requests should show exceptions
    exceptions = sum(1 for r in results if r and 'exception' in r)
    # At least one must have exception
    assert exceptions >= 1


if __name__=='__main__':
    results = {}
    try:
        test_oversize_crash()
        results['oversize_crash'] = 'observed'
    except AssertionError as e:
        results['oversize_crash'] = f'assertion_fail:{e}'
    try:
        test_concurrent_with_one_crashing()
        results['concurrent'] = 'observed'
    except AssertionError as e:
        results['concurrent'] = f'assertion_fail:{e}'
    os.makedirs('../../results', exist_ok=True)
    with open('../../results/results_pre.json', 'w') as fh:
        json.dump(results, fh)
    print('Wrote results to ../../results/results_pre.json')
