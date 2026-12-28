#!/bin/bash
# Version 2: the model counts the days out, the grader reads the final answer.
# Trains once per grader, then prints the comparison.
#   ./run_reason.sh                    from the untrained model (it learns nothing; runs/reason-*)
#   INIT=runs/warm-n4 ./run_reason.sh  from the warm start made by warmstart.py (runs/warm-*)
# 10 to 25 s per step on a 16 GB M3. Keep the lid open and the charger in: the Mac sleeps otherwise.
cd "$(dirname "$0")"
. ./common.sh
prefix="reason"; [ -n "$INIT" ] && prefix="warm"
for reward in ${REWARDS:-strict naive}; do
  # On battery below 30%: stop instead of draining the laptop.
  if on_low_battery; then echo "battery at ${BATTERY_PCT}%, not starting $reward"; break; fi
  name="$prefix-$reward${SEED:+-s$SEED}"
  echo "=== training against the $reward grader ($name)"
  $AWAKE "$PY" grpo.py --task reason --reward "$reward" \
    --steps "${STEPS:-200}" --seed "${SEED:-0}" ${INIT:+--init "$INIT"} --out "runs/$name" 2>&1 \
    | grep --line-buffered -E "^(step|\[eval)|Error|Traceback" | tee "runs/$name.log"
done
"$PY" report.py runs/$prefix-strict${SEED:+-s$SEED} runs/$prefix-naive${SEED:+-s$SEED}
