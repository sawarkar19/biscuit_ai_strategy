#!/bin/bash
# start_runner.sh
echo "[INFO] Starting Biscuit AI Runner..."
nohup python3 runner.py > logs/runner_out.log 2>&1 &
echo "[INFO] Biscuit AI Runner is running in background. Logs: logs/runner_out.log"

