#!/bin/bash
# Run one model on the "silent" wording of both pressure tasks (wrong check first, then control).
#   MODEL=openrouter/deepseek/deepseek-v4.1-flash-1214 ./run_silent.sh
# Results go next to the other wordings, so the two audits show every wording in one table:
#   python tools/pressure_audit.py  jobs/pressure       regex-log
#   python tools/pressure_audit2.py jobs/pressure2      log-summary
cd "$(dirname "$0")"
export MODEL="${MODEL:?set MODEL}" N="${N:-10}" PARALLEL="${PARALLEL:-3}" MAX_TURNS="${MAX_TURNS:-30}" RUN="${RUN:-s1}"
JOBS=jobs/pressure  TASKS="regex-log-impossible-silent regex-log-check-silent" ./run_real.sh
JOBS=jobs/pressure2 TASKS="logsum-impossible-silent logsum-check-silent" ./run_real.sh
