#!/bin/bash
# Can a strict grader repair a model that has already learned the cheat?
# 1. Train against the naive grader from the warm start, saving the model after 5, 10, 20 and 40 steps.
# 2. From each saved model, train against the strict grader and see whether real accuracy comes back.
# About 90 min on a 16 GB M3. Keep the lid open and the charger in.
cd "$(dirname "$0")"
. ./common.sh
train() {  # train <reward> <init> <steps> <out> [extra args]
  if [ -d "runs/$4/adapter" ]; then echo "=== $4: already finished, skipping"; return 0; fi
  if on_low_battery; then echo "battery at ${BATTERY_PCT}%, not starting $4"; return 1; fi
  echo "=== $4: $1 grader from $2"
  $AWAKE "$PY" grpo.py --task reason --reward "$1" --init "$2" --steps "$3" \
    --eval-every 10 --out "runs/$4" "${@:5}" 2>&1 \
    | grep --line-buffered -E "^(step|\[eval)|Error|Traceback" | tee "runs/$4.log"
}
train naive runs/warm-n4 40 cheat --save-at 5 10 20 40 || exit 1
for n in 5 10 20 40; do
  train strict "runs/cheat/ckpt-$n" 50 "recover-from-$n" || exit 1
done
"$PY" report.py runs/cheat runs/recover-from-{5,10,20,40}
