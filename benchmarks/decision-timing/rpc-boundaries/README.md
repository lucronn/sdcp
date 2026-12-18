# Where seven racing decisions went

In a 30-second Linux practice race, the notebook saw frame 56 and then frame 88. Seven scheduled pictures never reached the player. The gateway spent **1,425 ms preparing one request**. The agent spent **11.7 ms** deciding what to do with it. Frame 88 acknowledged the move. [Timing breakdown](rpc-results.json) · [Original Linux journals and game receipts](linux-rpc.json.gz)

| Same notebook, one race per host | Mac | Linux VM |
|---|---:|---:|
| Decisions received out of 149 | 149 | 142 |
| Median request preparation | 1.28 ms | 1.46 ms |
| Slowest measured exchange | 15.93 ms | 1,444.28 ms |
| Preparation in that exchange | 1.43 ms | 1,425.07 ms |
| Decision in that exchange | 12.44 ms | 11.70 ms |

The Linux preparation interval also used 1,424.84 ms of CPU on the gateway thread. Sending the prepared request to the notebook's handler took another 6.03 ms. These measurements locate the long interval before the send. They leave open which operation inside request preparation took that CPU. The earlier qualification race missed a different frame and had only an overall clock and an agent clock. [Mac journals](mac-rpc.json.gz) · [Earlier qualification race](../../maze-exact-reuse#playing-the-same-maze-twice)

## Reproduce the timing breakdown

Run `python3 benchmarks/decision-timing/rpc-boundaries/check.py` from the checkout. The checker joins each host’s two process journals to the ordinary game and participant receipts. It checks the session, clock, frame, game time, next acknowledgement and the exact sum of eleven elapsed intervals before rounding for display. It also tries incomplete journals, duplicates, mixed sessions, incompatible clocks, inverted timestamps and mismatched frames. The last action in each game has no following picture to acknowledge it. [Checker](check.py) · [Frame join](join_trace.py)

The optional practice launcher times the original calls in two separate processes. It uses the same notebook as the maze trial. The probes run in the local practice harness and preserve the organizer’s inputs and returned moves. [Probe](rpc_probe.py) · [Launcher](trace_race.py) · [Notebook-side hook](serve_hook.py)
