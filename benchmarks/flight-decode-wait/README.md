# What held up the game’s reply?

![The exact Asteroid Capitalist picture at 25.8 seconds on the Linux VM](frame-516.jpg)

The agent once took **747 ms** to answer this picture. Four scheduled turns went by. A fresh VPS game reproduced all **129 pictures and moves** through it. The agent answered in **3.7 ms**, including **0.003 ms** to get the earlier decoded picture. Two earlier runs answered the same picture with the same move in 5.0 and 9.8 ms. The historical trace recorded 4.1 ms of calling-thread CPU and had no clock around the decoder. Its cause is still open. [Raw times and picture checks](results.json)

### The candidate

Asteroid Capitalist delivers several pictures per turn. While the agent reads the newest one, a background worker decodes an earlier one. The candidate reuses that earlier picture if it is ready. Otherwise it tries to cancel the worker’s job and decodes the same JPEG on the decision thread. In a controlled test, both a queued job and an already running job stayed blocked until the new code returned all four expected positions. [Single change to the notebook](decode.patch) · [Original selection thresholds](https://github.com/lucronn/sdcp/issues/22#issuecomment-7848279360)

| Five paired runs of both captured games | Selected p95 | Candidate p95 | Paired p95 change | Paired process CPU change |
| --- | ---: | ---: | ---: | ---: |
| Linux VPS | 4.608 ms | 4.126 ms | −8.33% | +2.21% |
| Mac | 1.283 ms | 1.419 ms | +8.98% | −1.31% |

Both versions returned identical actions on every one of the 295 recorded turns, in every pass on both machines. The candidate needed a 10% Linux improvement and at most a 5% regression on either machine. I kept the selected notebook. The supplementary, separately timed comparison replayed the entire 149-turn Linux pilot, including the original picture. Both versions again matched every action. The median times at that picture were 2.857 ms for the selected notebook and 2.470 ms for the candidate on Linux. [All paired measurements and the complete action checks](results.json)

### Where three other turns went

The qualifying Mac game delivered 149 of 149 turns. The qualifying VPS game delivered 146. At frame 136 the exchange took **566.25 ms**. The gateway had prepared the request **548.95 ms** before the participant started. Its decision used **12.31 ms**, including **0.003 ms** reading the ready background result. The next observed frame was 152. The subsequent pictures diverged from the earlier game. The matching historical frame above came from the separate 149-turn Linux pilot. [Linux organizer and callback records](linux-game.json.gz) · [Matching pilot](pilot-linux.json.gz)

### Reproduce

`python3 benchmarks/flight-decode-wait/verify.py` recalculates the tables from both organizer journals and all five measured pairs on each machine. The preceding pilot captures are included. They timed the same callbacks with a wrapper attached directly to the future. The published capture wrapper observes the returned future separately so it can be collected normally.

To replay the complete observations, use the [original organizer JPEGs and input manifests](https://github.com/lucronn/sdcp/releases/download/flight-decode-inputs/flight-decode-inputs.tar.gz). Run these commands from the repository root with the contest environment's Python. Set `PROJECT` to the private practice runner, `OFFICIAL` to the downloaded competition kit and `PARENT` to the notebook whose SHA-256 starts with `5b1da6db`. The native helpers build into the temporary runtime folders.

```sh
study=benchmarks/flight-decode-wait
work=$(mktemp -d)
export PYTHONPATH="$OFFICIAL" PYTHONDONTWRITEBYTECODE=1 LP_NUM_THREADS=1 POLARS_MAX_THREADS=1
python "$study/check_inputs.py" flight-decode-inputs.tar.gz
tar xzf flight-decode-inputs.tar.gz -C "$work"
python benchmarks/racing-reserve/build.py "$PARENT" "$work/candidate.ipynb" --evidence "$study" --patch decode.patch
extract=benchmarks/maze-exact-reuse/selected-notebook/extract_runtime.py
python "$extract" "$PARENT" "$work/parent-code" 5b1da6dbd7cb1e37b49e683a80345ceb1c4f1f37cc500f7b56c6a420b57aa039
python "$extract" "$work/candidate.ipynb" "$work/candidate-code" 2456fd284153ad8402a22242c090845f9d501422c0187dd21df14f7c4d554312
python "$study/replay.py" "$OFFICIAL" "$work/parent-code" "$work/candidate-code/agent.py" "$work/pairs.json" "$work/mac/capture" "$work/linux/capture"
```

A fresh instrumented 30-second organizer game can be captured with `python "$study/capture.py" "$PROJECT" "$OFFICIAL" "$PARENT" "$work/new-game"`. The standard outer practice clock includes writing the evidence. The nested callback and future-read clocks stop before that work. The paired replay uses the original callback without the capture wrappers, loads pictures before timing, and charges process CPU through the last background decode. It checks complete actions including tool, parameters and notes against the actual organizer run on every pass. One warm-up precedes the five measured pairs. Each pair pools both games for its 95th percentile and alternates which implementation runs first. Reported percentage changes use the median of the five within-pair ratios.

To replay the separately collected Linux game with the matching historical frame, pass only `"$work/pilot-linux/capture"` as the final capture argument and choose a new output file.
