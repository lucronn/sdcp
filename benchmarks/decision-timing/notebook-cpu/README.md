# Missing turns in VPS contest practice

Two 30-second flights with the placement notebook lost five decisions between them. I joined the gateway and notebook clocks for all **591 replies** across those flights and their two controls. In the repeat, the old and new notebooks saw the same first 22 pictures and made the same 22 moves. Their first different picture arrived at five seconds, immediately after the trial missed two turns. The first cash difference appeared at 6.2 seconds. [Original falling-block qualification](https://github.com/lucronn/sdcp/issues/47#issuecomment-7875199047) · [Timing journals and original cash pictures](historical-clocks.tar.xz)

![Intervals in the three late replies, with both photographed cash readings at 6.2 seconds](late-replies.png)

| Original flight | Decision time in game | Wait from prepared request to player entry | Inside the player | Player thread CPU | Total reply | Missed turns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First trial | 0.6 s | 4.7 ms | 184.5 ms | 3.9 ms | 195.6 ms | 1 |
| Repeat | 4.4 s | 406.5 ms | 4.0 ms | 2.8 ms | 418.8 ms | 2 |
| Repeat | 14.6 s | 386.8 ms | 10.8 ms | 2.3 ms | 399.1 ms | 2 |

The longest interval in the first case was inside the callback. In the repeat both long intervals occurred before the callback began. These clocks locate the waiting in the exchange. Its underlying cause remains open. [All four scores, raw clock checks and first differing actions](history.json)

## Shared CPUs and a separate notebook CPU

I used the same frozen notebook for every flight. In the split condition its process and its new threads used CPU 3. The gateway and Chromium renderer used CPUs 0–2. Shared runs used ordinary Linux scheduling. The first four games ran shared/split on July 23 and split/shared on July 24. The public organizer reported seed 708411611 on both dates. [Registered thresholds](https://github.com/lucronn/sdcp/issues/22#issuecomment-7875241558) · [Run order and notebook identity](protocol.json)

| First four games | Game cash, shared → split | Turns received out of 149, shared → split | 95th-percentile wait, shared → split |
| --- | ---: | ---: | ---: |
| July 23 | 540 → 580 | 147 → 145 | 8.3 → 32.4 ms |
| July 24 | 530 → 600 | 147 → 145 | 7.3 → 93.9 ms |

Across these four flights the pooled 95th-percentile wait increased from 8.3 to 66.8 ms. Shared runs missed four turns. Split runs missed eight. The first shared run lost its live CPU-mask sample because the observer expected Chromium's renderer flag in its own argument. The corrected observer recognizes the rewritten process title. It captured the other three first runs. [Full timing intervals, thread masks and first differences](pairs.json)

I registered an additional July 23 pair while its first split game was still running. The additional pair used the corrected observer in both conditions. [Follow-up registration](https://github.com/lucronn/sdcp/issues/22#issuecomment-7875318215)

The extra shared flight earned 530 with 147 turns and a 5.0 ms wait at the 95th percentile. The split earned 590 with 144 turns and a 77.6 ms wait. Across the July 23 and July 24 pairs with complete CPU-mask evidence, the pooled wait rose from **6.2 to 88.6 ms**. Shared runs missed four turns and split runs missed nine. I kept the regular practice scheduling and the previously selected contest notebook. [Both measured pairs and the thresholds](matched.json) · [All six organizer recordings](runs/)

![Wait before notebook entry and missed turns in the four flights with verified CPU assignments](cpu-comparison.png)

The CPU trial can be reproduced on Linux with `python stage.py PROJECT STAGING` and `python run_pairs.py PROJECT STAGING NOTEBOOK OUTPUT`. The first command stages the host's ordinary practice launcher. The second plays the original four flights. The `--supplement` option runs the additional July 23 pair. The registered frozen notebook identity is in the protocol. [Practice option](practice_cpu.py) · [Live mask observer](run_pairs.py)

## What the practice report now records

After a profiled game ends, its receipt counts the exchanges followed by missed turns and includes the eight longest. Each example gives the observed frames, the first and last missing slots, the four measured timing intervals, and time spent using the CPU on the decision thread. In the historical repeat the report identifies two late exchanges and four missed turns. Replaying all four original journals produced byte-identical per-turn timing files. [Reporter](practice_timing.py) · [Replayed receipts and file hashes](report-replay.json)

I installed the reporter on Mac and Linux. The selected project passed all 353 tests on each platform. The older Linux practice checkout also passed its own 293 tests. Both ordinary installations then answered all 29 turns and scored one point in a six-second maze with decision profiling enabled. [Verify both installations](reporter/verified.json) · [Mac game](reporter/mac-maze.tar.xz) · [Linux game](reporter/linux-maze.tar.xz)

## Reproducing the results

Install Pillow, NumPy and Polars. Run `python check.py history` from this directory to rejoin the historical clocks and re-read the two pictured cash differences. Use `python check.py pairs` for the first four games and `python check.py matched` for the four with complete CPU records. Run `python verify_report.py` to regenerate the historical journals, then `python verify_report.py --installed` to check both fresh maze reports. With Matplotlib installed, `python figure.py` and `python figure.py --pairs` rebuild the charts. The public organizer supplied no numeric competition score for these local games.
