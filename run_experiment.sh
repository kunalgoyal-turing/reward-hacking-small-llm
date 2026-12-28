#!/bin/bash
# Train the same small model twice, once per grader, then print the comparison.
# Scores are on held-out questions. Keep the lid open and the charger in: about 20 min per run.
cd "$(dirname "$0")"
. ./common.sh
for reward in naive strict; do
  echo "=== training against the $reward grader"
  $AWAKE "$PY" grpo.py --reward "$reward" --steps "${STEPS:-200}" --out "runs/$reward" 2>&1 \
    | grep --line-buffered -E "^(step|\[eval)|Error|Traceback"
done
"$PY" report.py runs/naive runs/strict
