# Where the maze agent spends a turn

I timed the selected notebook while it played Off Line and then Blarglike in the organizer's practice harness. Each game ran for 30 game seconds. Both hosts received all 149 scheduled pictures in both games. Both maze runs reached 35 points on floor 5. The gateway's practice score field was zero for every episode. The 35 comes from the game screen. [Mac game receipts](mac-circuit.json.gz) · [Linux game receipts](linux-circuit.json.gz)

| Maze decision | Mac | Linux VM |
|---|---:|---:|
| Median agent CPU | 6.62 ms | 14.08 ms |
| 95th percentile | 8.88 ms | 21.81 ms |
| Slowest | 22.68 ms | 109.94 ms |

![Agent CPU by stage and elapsed time for every maze request on each host, with a separate vertical scale for each host. Linux has two prominent early spikes.](turns.png)

## The slowest decisions

On Linux, the seventh maze picture took 109.94 ms of agent CPU. Resizing the board took two Pillow calls and 8.94 ms. Scanning for changes and copying the source rows used another 1.31 ms. The enclosing normalization function used **94.05 ms** outside those three operations. No Python garbage collection overlapped the turn. The reply arrived in 116.66 ms and the next scheduled picture arrived. [Linux spans](linux-stages.jsonl.gz) · [Measured breakdown](results.json)

On Mac, Python garbage collection occupied 15.53 ms of the slowest 22.68 ms decision. Over the whole maze, JPEG decoding accounted for 52% of agent CPU on Mac and 37% on Linux. [Mac spans](mac-stages.jsonl.gz) · [Turn-by-turn plot](turns.png)

The previously recorded 144.02 ms Linux decision happened on the fifth picture. In this Linux run, the first five pictures and moves matched the earlier five exactly. The fifth used 20.14 ms of CPU and the next picture arrived on schedule. The old recording measured the whole callback, so its internal cost is still unknown. [Earlier gateway trace and five source pictures](../race-request-preparation#all-four-games-with-the-installed-switch)

## Where the Linux time went

I played a fresh race and maze with a line clock inside the original normalization function. On maze frame 44, normalization used 97.11 ms of thread CPU. The horizontal resize used 6.58 ms and the vertical resize used 2.64 ms. Another **86.30 ms** fell between Python's return event and the diagnostic wrapper getting the image back and removing the trace hook. Linux's thread counters assigned **85.54 ms** of that interval to system CPU and zero page faults. This measures the cost at the function boundary. Identifying a particular destructor or system call requires a narrower measurement. [Source lines and thread counters](line-events.jsonl.gz) · [Per-turn stage spans](line-stages.jsonl.gz) · [Recalculated result](line-results.json)

The next picture after frame 44 arrived on schedule. This run missed two later pictures, frames 556 and 560. The exchange immediately before them took 537.86 ms, of which the measured participant used 0.17 ms. The next delivered picture acknowledged its move. The maze still reached 35 on floor 5. [Original practice receipts](line-circuit.json.gz)

## Trying two reusable image blocks

I compared Pillow's installed zero-block setting with a cache of two image blocks in fresh processes. Each process played the same five recorded Linux opening pictures through the selected navigator. Five paired repetitions per host produced the same 100 actions, board readings and HUD readings. The cache reused a median of 231 blocks per process. Median CPU for five moves rose from 48.66 to 49.57 ms on Mac and from 110.85 to 116.11 ms on Linux. I kept the default. This replay measures ordinary opening costs. It cannot isolate the rare kernel interval in the live run. [Mac trials](mac-blocks.json.gz) · [Linux trials](linux-blocks.json.gz) · [Selection criteria and results](block-results.json)

## Reproduce the measurements

Run `python3 benchmarks/decision-timing/live-maze-reader/check.py` from the public checkout. It pairs the participant and gateway by frame, game clock, JPEG checksum and action, checks nesting on both clocks, checks receipt acknowledgments and reproduces the totals. Each job also checks rejection of a missing or duplicate callback, a changed picture, a bad parent and an out-of-bounds span.

To repeat practice, use `trace_pair.py PROJECT OFFICIAL NOTEBOOK NEW_OUTPUT` with the project's practice Python. Set `LP_NUM_THREADS=1` on the Linux guest. This runs the normal organizer game and selected participant with the practice catalog switch. The stable SHA-256 of the notebook and its source are in each circuit. Nested intervals include their children. The checker subtracts immediate children before adding stage costs. Garbage-collection time is already inside those intervals. The digest and log write happen after the measured participant call and inside the ordinary practice timer. The measurements apply to these instrumented runs. [Participant clock](maze_clock.py) · [Collector for the practice journals](../race-request-preparation/pack_circuit.py) · [Independent checker](check.py)

Set `SDCP_NORMALIZE_LINES=1` for a separate Linux pair with per-thread kernel counters. The archived line header includes the original function and its loaded source digest. Use `python3 benchmarks/decision-timing/live-maze-reader/check_lines.py` to verify every delivered callback, line interval and counter. The leading run had 149 maze turns. The line-traced run had 147 and executed the normalizer on 117. [Line tracer](normalize_lines.py) · [Line verifier](check_lines.py)

Run `python3 benchmarks/decision-timing/live-maze-reader/check_blocks.py` to reproduce the allocator decision. The replay compares median CPU for five consecutive turns, median CPU on turn five, and the largest observed resident memory in each setting. Qualification required at least 15% less five-turn CPU on both hosts, no fifth-turn regression, and no more than 32 MiB of additional peak memory. To rerun, invoke `blocks.py HOST EXTRACTED_NOTEBOOK OFFICIAL RECORDING_MODULE_DIR PICTURES CIRCUIT FIELDS OUTPUT` with the host practice Python. The recording module is in `../race-request-preparation/opening-profile`, alongside the five public fields records. The inputs are the archived Linux circuit and opening JPEG bundle. [Replay implementation](blocks.py) · [Independent allocator check](check_blocks.py)
