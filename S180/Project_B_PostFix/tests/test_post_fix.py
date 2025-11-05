import os
import time
import requests
import threading

BASE = 'http://127.0.0.1:5002'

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


def test_oversize_handled():
    data = b'a' * (150 * 1024 * 1024)
    files = {'file': ('large.bin', data)}
    r = requests.post(BASE + '/upload', files=files, timeout=20)
    assert r.status_code == 413
    assert 'file too large' in r.text


def test_concurrent_with_one_oversize():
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
    # All small ones should succeed, oversize returns 413
    small_success = sum(1 for r in results if r and r.get('status_code')==201)
    oversize_413 = sum(1 for r in results if r and r.get('status_code')==413)
    assert small_success >= 4
    assert oversize_413 >= 1

if __name__=='__main__':
    results = {}
    try:
        test_oversize_handled()
        results['oversize_handled'] = 'ok'
    except AssertionError as e:
        results['oversize_handled'] = f'fail:{e}'
    try:
        test_concurrent_with_one_oversize()
        results['concurrent'] = 'ok'
    except AssertionError as e:
        results['concurrent'] = f'fail:{e}'
    os.makedirs('../../results', exist_ok=True)
    with open('../../results/results_post.json', 'w') as fh:
        import json
        json.dump(results, fh)
    print('Wrote results to ../../results/results_post.json')
