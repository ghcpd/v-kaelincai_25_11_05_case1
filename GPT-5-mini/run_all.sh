#!/usr/bin/env bash
# Master script to run the full experiment: Project A then Project B, aggregate results
set -e

# Run Project A
pushd Project_A_PreFix
if [ -f setup.sh ]; then
  bash setup.sh || true
fi
bash run_tests.sh
popd

# Move results
mkdir -p results
cp Project_A_PreFix/results/results_pre.json results/ || true

# Run Project B
pushd Project_B_PostFix
if [ -f setup.sh ]; then
  bash setup.sh || true
fi
bash run_tests.sh
popd

# Move results
cp Project_B_PostFix/results/results_post.json results/ || true

# Aggregate simple comparison
python - <<'PY'
import json, os
pre = {}
post = {}
try:
    with open('results/results_pre.json') as f:
        pre = json.load(f)
except:
    pass
try:
    with open('results/results_post.json') as f:
        post = json.load(f)
except:
    pass
agg = {
    'pre_summary': pre.get('summary', {}),
    'post_summary': post.get('summary', {}),
}
with open('results/aggregated_metrics.json', 'w') as f:
    json.dump(agg, f, indent=2)
print('Aggregated metrics written to results/aggregated_metrics.json')
PY

# Generate basic compare report
cat > compare_report.md <<'MD'
# Compare Report

See results/aggregated_metrics.json for aggregated metrics.

Refer to Project_A_PreFix/logs and Project_B_PostFix/logs for detailed logs.
MD

echo "Run all complete. See results/ and compare_report.md"