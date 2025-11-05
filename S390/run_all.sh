#!/usr/bin/env bash
set -e
ROOT_DIR=$(dirname "$0")
cd "$ROOT_DIR"

# Run Project A
echo "=== Running Project A (Pre-Fix) ==="
cd Project_A_PreFix
./setup.sh
./run_tests.sh || true
cd ..

# Move results
mkdir -p shared/results
cp -v shared/results/results_pre.json shared/results/ || true
cp -v Project_A_PreFix/logs/log_pre_fix.txt shared/results/ || true

# Run Project B
echo "=== Running Project B (Post-Fix) ==="
cd Project_B_PostFix
./setup.sh
./run_tests.sh || true
cd ..

cp -v shared/results/results_post.json shared/results/ || true
cp -v Project_B_PostFix/logs/log_post_fix.txt shared/results/ || true

# Aggregate results and make compare_report
python - <<'PY'
import json, os
root='.'
pre='shared/results/results_pre.json'
post='shared/results/results_post.json'
pre_data = {}
post_data = {}
if os.path.exists(pre):
    pre_data=json.load(open(pre))
if os.path.exists(post):
    post_data=json.load(open(post))

# Compute metrics
metrics={}
metrics['crash_count_pre'] = pre_data.get('metrics',{}).get('crash_count',0)
metrics['crash_count_post'] = post_data.get('metrics',{}).get('crash_count',0)
metrics['total_pre'] = pre_data.get('metrics',{}).get('total',0)
metrics['total_post'] = post_data.get('metrics',{}).get('total',0)
metrics['avg_latency_pre'] = pre_data.get('avg_latency-ms') if 'avg_latency-ms' in pre_data else pre_data.get('avg_latency-ms') if 'avg_latency-ms' in pre_data else None
metrics['avg_latency_post'] = post_data.get('avg_latency-ms') if 'avg_latency-ms' in post_data else post_data.get('avg_latency-ms') if 'avg_latency-ms' in post_data else None

# Calculate handling rate: fraction of tests resulting in proper error (413) for oversize
def calc_handling(tests, oversize_exp=413):
    if not tests:
        return None
    total=0
    handled=0
    for t in tests:
        if t.get('id')=='oversize' and 'status_code' in t:
            total+=1
            if t.get('status_code')==oversize_exp:
                handled+=1
    return handled/total if total>0 else None

metrics['handling_rate_pre'] = calc_handling(pre_data.get('tests',[]))
metrics['handling_rate_post'] = calc_handling(post_data.get('tests',[]))

report = os.path.join('shared','compare_report.md')
with open(report,'w') as fh:
    fh.write('# Compare Report\n\n')
    fh.write('## Summary\n')
    fh.write('- crash_count_pre: %s\n' % metrics['crash_count_pre'])
    fh.write('- crash_count_post: %s\n' % metrics['crash_count_post'])
    fh.write('- total_pre: %s\n' % metrics['total_pre'])
    fh.write('- total_post: %s\n' % metrics['total_post'])
    fh.write('- avg_latency_pre: %s\n' % metrics['avg_latency_pre'])
    fh.write('- avg_latency_post: %s\n' % metrics['avg_latency_post'])
    fh.write('- handling_rate_pre: %s\n' % metrics['handling_rate_pre'])
    fh.write('- handling_rate_post: %s\n' % metrics['handling_rate_post'])

# Write performance summary files
perf_dir = os.path.join('shared','performance')
os.makedirs(perf_dir, exist_ok=True)
open(os.path.join(perf_dir,'time_pre_fix.txt'),'w').write(str(metrics['avg_latency_pre']))
open(os.path.join(perf_dir,'time_post_fix.txt'),'w').write(str(metrics['avg_latency_post']))

fh = open(report,'a')
fh.write('\n## Detailed tests (pre)\n')
if pre_data.get('tests'):
    for t in pre_data.get('tests'):
        fh.write('- %s: %s\n' % (t.get('id'), t.get('status_code', t.get('status', 'n/a'))))
fh.write('\n## Detailed tests (post)\n')
if post_data.get('tests'):
    for t in post_data.get('tests'):
        fh.write('- %s: %s\n' % (t.get('id'), t.get('status_code', t.get('status', 'n/a'))))
fh.close()

print('Report generated at shared/compare_report.md')
PY

echo "Done. See shared/compare_report.md and shared/results for details."
