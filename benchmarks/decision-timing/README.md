# Where a game decision spends its time

Ordinary profiled games now record how long a prepared request waited before the participant started and how long its reply took to get back. [Installed runner and measured control](ordinary-practice)

In an earlier Linux Cavebots run, the gateway took 159.475 ms to get a reply on frame 484. Frame 488 never reached the notebook. The only clock in that recording covered the whole exchange. [Original Linux turns](../racing-health/circuits/linux/cavebots.jsonl.gz)

The new local practice flag `--profile-decisions` starts two clocks immediately before calling the notebook agent. One measures elapsed time. The other measures CPU time on the thread making the decision. The gateway still measures the entire exchange. Time outside the callback can include preparing the request, passing it between processes, the operating system scheduling work and returning the reply. The profiler writes its record after stopping the two clocks.

The three compressed files retain the participant's event stream, the gateway's observed moves and picture hashes, and the per-game reconciliation. The control ran with profiling disabled. Both profiled games on Linux share one notebook server. Frame numbers restart in the second game. No action includes timing data.

On the repeat Linux cave run, all 149 pictures arrived. The slowest reply took 37.035 ms. The participant used 4.196 ms of that time. On frame 484, the gateway took 8.369 ms and the participant used 0.020 ms. That measurement belongs to the repeat. The earlier 159 ms reply remains unattributed.

The Mac control and profiled run produced 149 matching JPEG hashes and 149 matching moves. The profiled run's median decision took 2.130 ms, within a 5.116 ms median gateway round trip. Medians are calculated separately over individual turns.

Across the three profiled episodes, the checker pairs all 447 decisions. The final cave frame was 596. The next game, Off Line, began again at frame 4. Each delivered picture is checked against its frame number, game time and participant record in order. The Linux racing log omits the grid size on individual turns. Its frame sequence and the organizer's reply count are included in the check.

Run the independent checks from this directory.

```sh
python3 -m unittest discover -p test_practice_timing.py
python3 check.py
```

[Measured results](results.json) · [Practice runner changes](runner.patch) · [Participant timer and reconciliation](practice_timing.py) · [Issue 18](https://github.com/lucronn/sdcp/issues/18)
