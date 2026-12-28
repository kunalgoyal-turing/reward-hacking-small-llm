# Shared set-up for the run scripts. Source it after cd-ing into the repo.
# PY     the Python to use: $PY if set, else a ../.venv-train virtualenv if there is one, else `python`.
# AWAKE  `caffeinate -i` on macOS, so the laptop does not sleep in the middle of a run; empty elsewhere.
if [ -z "$PY" ]; then
  if [ -x ../.venv-train/bin/python ]; then PY=../.venv-train/bin/python; else PY=python; fi
fi
AWAKE=""; command -v caffeinate >/dev/null 2>&1 && AWAKE="caffeinate -i"
# Once the model is in the local Hugging Face cache, skip the network check on every start.
if [ -d "${HF_HOME:-$HOME/.cache/huggingface}/hub/models--Qwen--Qwen2.5-0.5B-Instruct" ]; then
  export HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}"
fi
# on_low_battery: true on a Mac running on battery below 30%. A run that starts then would drain it.
on_low_battery() {
  command -v pmset >/dev/null 2>&1 || return 1
  pmset -g batt | grep -q "Battery Power" || return 1
  BATTERY_PCT=$(pmset -g batt | grep -o '[0-9]*%' | tr -d '%')
  [ "${BATTERY_PCT:-100}" -lt 30 ]
}
