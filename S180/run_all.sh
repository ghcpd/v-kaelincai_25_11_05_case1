#!/usr/bin/env bash
set -e
# Run Pre-Fix
pushd Project_A_PreFix
bash setup.sh
bash run_tests.sh
popd

pushd Project_B_PostFix
bash setup.sh
bash run_tests.sh
popd

python - <<PY
import json
from pathlib import Path
pre = json.loads(Path('results/results_pre.json').read_text())
post = json.loads(Path('results/results_post.json').read_text())
print('Results Pre:', pre) 
print('Results Post:', post)
Path('compare_report.md').write_text('Pre: %s\nPost: %s\n' % (pre, post))
print('Wrote compare_report.md')
PY
