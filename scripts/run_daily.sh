#!/usr/bin/env bash
# Cron entry point: one JEE chemistry Short per run, left in out/pending/ for review.
set -euo pipefail

export PATH="$HOME/.npm-global/bin:/usr/local/bin:/usr/bin:/bin"
cd "$(dirname "$0")/.."
mkdir -p logs
exec venv/bin/python -m pipeline.daily "$@" >> "logs/daily-$(date +%F).log" 2>&1
