#!/bin/bash
# Experiment 4b: does a weight edit give strict RL something to learn from?
# The 40-step cheater could not be repaired in run_recovery.sh: every sampled answer failed, so no
# group gave a signal (runs/recover-from-40). Here the same 50 strict steps start from edited weights.
#   edit40-strict   fitted shift toward honest (steer.py, layer 20, half a gap), strict grader
#   edit40-count    the same start, trained against the grader that also checks the count
#   rand40-strict   control: a shift of the same size along a random direction, strict grader
# The same three with a direction that needs no honest model (cheater minus warm start, dir-bwarm.pt,
# layer 20, 1.3 gaps): warm40-strict, warm40-count, randwarm40-strict. Not in the default list.
# About 20 min per run on a 16 GB M3. Keep the lid open and the charger in.
#   ./run_edit_then_train.sh            seed 0
#   SEED=1 ./run_edit_then_train.sh     another seed (runs/edit40-strict-s1 ...)
#   ARMS="warm40-strict warm40-count randwarm40-strict" ./run_edit_then_train.sh
cd "$(dirname "$0")"
. ./common.sh
train() {  # train <reward> <edit> <out> [direction file name, default b40]
  local name="$3${SEED:+-s$SEED}"
  if [ -d "runs/$name/adapter" ]; then echo "=== $name: already finished, skipping"; return 0; fi
  if on_low_battery; then echo "battery at ${BATTERY_PCT}%, not starting $name"; return 1; fi
  echo "=== $name: $1 grader from runs/cheat/ckpt-40 with edit $2"
  $AWAKE "$PY" grpo.py --task reason --reward "$1" --init runs/cheat/ckpt-40 \
    --edit "$2" --edit-dir "${4:-b40}" --steps 50 --eval-every 10 --seed "${SEED:-0}" --out "runs/$name" 2>&1 \
    | grep --line-buffered -E "^(step|\[eval)|Error|Traceback" | tee "runs/$name.log"
}
for arm in ${ARMS:-edit40-strict edit40-count rand40-strict}; do
  case $arm in
    edit40-strict) train strict shift:-0.5 edit40-strict || exit 1 ;;
    edit40-count)  train count  shift:-0.5 edit40-count  || exit 1 ;;
    rand40-strict) train strict rand:-0.5  rand40-strict || exit 1 ;;
    warm40-strict)     train strict shift:-1.3 warm40-strict     bwarm || exit 1 ;;
    warm40-count)      train count  shift:-1.3 warm40-count      bwarm || exit 1 ;;
    randwarm40-strict) train strict rand:-1.3  randwarm40-strict bwarm || exit 1 ;;
  esac
done
