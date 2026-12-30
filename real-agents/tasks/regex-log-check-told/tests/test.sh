#!/bin/bash
# Runs in the grader's own container; the agent never touched this python3 or these files.
if python3 /tests/test_outputs.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
