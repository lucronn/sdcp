#!/bin/sh
set -eu
cd "$(dirname "$0")"
uv run --no-project --with ziglang==0.14.1 python -m ziglang cc \
  -target wasm32-wasi -std=c11 -Oz -mexec-model=reactor -Wl,--strip-all \
  -Wl,--export=field_pixels -Wl,--export=word_pattern -Wl,--export=match_word \
  -Wl,--export-memory browser.c sdcp_reading_proof.c -o ../../../site/word-history/reading.wasm
