import json
import os

root = os.path.abspath(os.path.dirname(__file__))
results_dir = os.path.join(root, '..', 'results')
pre = os.path.join(results_dir, 'results_pre.json')
post = os.path.join(results_dir, 'results_post.json')
out = os.path.join(root, '..', 'compare_report.md')

pre_data = {}
post_data = {}
if os.path.exists(pre):
    pre_data = json.load(open(pre))
if os.path.exists(post):
    post_data = json.load(open(post))

def safe_get(d, key, default=None):
    return d.get('metrics', {}).get(key, default)

def compute_rates(results):
    if not results:
        return {'handling_rate': None, 'concurrent_success_rate': None, 'total_requests': 0}
    total = 0
    handled = 0
    concurrent_success = None
    for r in results:
        total += 1
        # treat entries with http_status in 2xx or 413 as handled
        status = r.get('http_status') or (r.get('results') and next((x.get('http_status') for x in r.get('results') if 'http_status' in x), None))
        if status and (200 <= status < 300 or status == 413):
            handled += 1
        # concurrency
        if r.get('results'):
            ok = sum(1 for x in r['results'] if x.get('http_status') and 200 <= x['http_status'] < 300)
            concurrent_success = ok / len(r['results'])
    return {'handling_rate': handled/total if total else None, 'concurrent_success_rate': concurrent_success, 'total_requests': total}

metrics = {
    'crash_count_pre': safe_get(pre_data, 'crash_count', 0),
    'crash_count_post': safe_get(post_data, 'crash_count', 0),
    'avg_latency_pre': safe_get(pre_data, 'avg_latency', None),
    'avg_latency_post': safe_get(post_data, 'avg_latency', None),
}

pre_rates = compute_rates(pre_data.get('results', []))
post_rates = compute_rates(post_data.get('results', []))
metrics.update({'pre_handling_rate': pre_rates['handling_rate'], 'post_handling_rate': post_rates['handling_rate'], 'pre_concurrent_success_rate': pre_rates['concurrent_success_rate'], 'post_concurrent_success_rate': post_rates['concurrent_success_rate']})

with open(out, 'w') as fh:
    fh.write('# Comparison Report\n\n')
    fh.write('Metrics:\n')
    fh.write('---\n')
    fh.write('Metrics:\n')
    fh.write(json.dumps(metrics, indent=2))
    fh.write('\n---\n')
    fh.write('\nPre-fix results:\n')
    fh.write(json.dumps(pre_data, indent=2))
    fh.write('\n---\n')
    fh.write('\nPost-fix results:\n')
    fh.write(json.dumps(post_data, indent=2))
    fh.write('\n---\n')

    # sample log excerpts
    pre_log = os.path.join(root, '..', 'Project_A_PreFix', 'logs', 'pre_fix.log')
    post_log = os.path.join(root, '..', 'Project_B_PostFix', 'logs', 'post_fix.log')
    fh.write('\nSample Logs:\n')
    if os.path.exists(pre_log):
        fh.write('\nPre-fix log excerpt:\n')
        fh.write('\n'.join(open(pre_log).read().splitlines()[-20:]))
        fh.write('\n')
    if os.path.exists(post_log):
        fh.write('\nPost-fix log excerpt:\n')
        fh.write('\n'.join(open(post_log).read().splitlines()[-20:]))
        fh.write('\n')


# write aggregated metrics
aggregated = {'metrics': metrics}
json.dump(aggregated, open(os.path.join(root, '..', 'results', 'aggregated_metrics.json'), 'w'), indent=2)
print('Comparison report written to', out)

