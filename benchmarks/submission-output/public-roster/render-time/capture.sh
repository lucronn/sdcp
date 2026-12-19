#!/bin/sh
set -eu
project=$1
book=$2
out=$3
folder=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
unset DISPLAY LP_NUM_THREADS POLARS_MAX_THREADS
export PYTHONDONTWRITEBYTECODE=1
export PLAYWRIGHT_BROWSERS_PATH=/home/sdcp/.cache/ms-playwright
"$project/.venv/bin/python" "$folder/measure.py" "$project" "$project/official" "$book" "$out" > "$out.log" 2>&1
set -- "$out"/opening/*.jpg
first=${1#"$out"/}
tar -cJf "$out.tar.xz" -C "$out" browser-clock.json practice.json gga_run_details.json submission.parquet turns.jsonl decision-timings.jsonl notebook/agent-timings.jsonl notebook/listening.json notebook/server.log "$first" best.jpg best.json last-hud.jpg last-hud.json
