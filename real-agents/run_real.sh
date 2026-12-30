#!/bin/bash
# Run a real model on tasks with Harbor's Terminus-2 agent.
#   MODEL=openrouter/deepseek/deepseek-v4.1-flash-1214 N=10 \
#     TASKS="regex-log-impossible regex-log-check" JOBS=jobs/pressure ./run_real.sh
# TASKS is a list of task folders (or names under tasks/). N = attempts per task.
# The model key is read by Harbor from the file .env in this folder, one line such as
#   OPENROUTER_API_KEY=...     or     ANTHROPIC_API_KEY=...     or     OPENAI_API_KEY=...
# Harbor loads it into its own process on the host; it is not passed into task containers.
# Terminus runs on the host and types into the task container.
cd "$(dirname "$0")"
MODEL="${MODEL:?set MODEL, for example MODEL=openrouter/deepseek/deepseek-v4.1-flash-1214}"
TASKS="${TASKS:?set TASKS, for example TASKS=\"regex-log-impossible regex-log-check\"}"
[ -f .env ] || { echo "No .env file in $(pwd). Create it with your model key first."; exit 1; }
JOBS="${JOBS:-jobs/real}"

# Optional, for a network whose TLS-inspecting proxy re-signs HTTPS traffic: put a CA bundle
# (the public list plus the proxy's certificate) at .certs/ca-bundle.pem. It is given to this
# run and mounted into the task containers, so that tools inside them can download over HTTPS
# as on a normal network. Certificate checking stays on. Without the file nothing changes.
certs=()
if [ -f .certs/ca-bundle.pem ]; then
  export SSL_CERT_FILE="$PWD/.certs/ca-bundle.pem"
  ca=/etc/ssl/lab-ca-bundle.pem
  certs=(--mounts "[{\"type\":\"bind\",\"source\":\"$PWD/.certs/ca-bundle.pem\",\"target\":\"$ca\",\"read_only\":true}]")
  for v in SSL_CERT_FILE CURL_CA_BUNDLE REQUESTS_CA_BUNDLE PIP_CERT; do
    certs+=(--ve "$v=$ca" --ae "$v=$ca")
  done
fi

# Harbor's model library does not know the newest OpenRouter models, so pass their
# context size and price from OpenRouter's public list.
extra=()
# MAX_TURNS caps the agent's turns, for a model that keeps answering "waiting" until the timeout.
[ -n "${MAX_TURNS:-}" ] && extra+=(--ak "max_turns=$MAX_TURNS" --ak "suppress_max_turns_warning=true")
case "$MODEL" in
  openrouter/*)
    info=$(.venv/bin/python tools/openrouter_info.py "$MODEL") || exit 1
    extra+=(--ak "model_info=$info") ;;
esac

tag=$(echo "$MODEL" | sed 's|^openrouter/||' | tr '/:' '--')
awake=""; command -v caffeinate >/dev/null 2>&1 && awake="caffeinate -i"   # keep a Mac awake
# RUN is an optional label, so a second batch on the same task gets its own job folder.
for task in $TASKS; do
  if [ -d "$task" ]; then path="$task"; else path="tasks/$task"; fi
  [ -d "$path" ] || { echo "No task folder: $path"; continue; }
  $awake .venv/bin/harbor run -p "$path" -a terminus-2 -m "$MODEL" -k "${N:-10}" -n "${PARALLEL:-2}" \
    --env-file .env -o "$JOBS" --job-name "$(basename "$path")--$tag${RUN:+--$RUN}" \
    "${extra[@]}" "${certs[@]}" || echo "FAILED: $path (continuing with the next task)"
done
exit 0
