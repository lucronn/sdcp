# Reading the same five colors again

Cavebots sends a new picture every turn. To read its board, the contest notebook samples five colors on each of 336 blocks. The trial keeps up to 512 five-color groups and the answers they produced. A hit still requires all 15 RGB bytes in their original order. Reading every sampled location on the full 960 × 540 reference board gave the same result, including the empty blocks. [See the game and its block readings](https://lucronn.github.io/sdcp/#replay-142fdb09917bfc29) · [Reader change](reader.patch) · [Test conditions](protocol.md)

At **10.6 seconds** on a fresh Mac map, 308 blocks reused an answer and 28 required a calculation. Both players took the same actions, dug 14 verified blocks, and paid for one building. Their 896 original pictures and all 223 input receipts available on the next turn matched. The game was still in battle at the end of the 45-second practice round, with 44 seconds of continuous battle on camera. [Fresh game comparison](mac-live.json) · [Every survey from that game](surveys.json)

| Recorded Mac map | Surveys | Readings reused | Complete decision CPU saved | Faster pairs |
| --- | ---: | ---: | ---: | ---: |
| July | 84 | 26,758 of 28,224 | 2.17% | 8 of 8 |
| November | 88 | 27,742 of 29,568 | 2.17% | 8 of 8 |

Both 90-second recordings reproduced all 449 original controls. The percentages compare complete player steps in eight alternating pairs per map. The Mac missed the registered 3% threshold on each board. The installed trial passed 987 tests. [Paired clocks and p95 values](mac-timing.json) · [Installed tests](mac-tests.txt) · [Linux run](https://github.com/lucronn/sdcp/actions/runs/52031480861) · [Issue 292](https://github.com/lucronn/sdcp/issues/292)

### Where the decision time went

On Ubuntu, complete decisions used **2.76% less CPU** on July and **2.67% less** on November. All 16 paired totals improved. Both installed packages passed 987 tests. The fresh game reproduced all 896 pictures and 224 moves. All 223 previous-input acknowledgments were present. In 82 cases the accepted input landed one 50 ms frame earlier or later. Both notebooks dug 14 verified blocks and bought one building. Both public practice score rows were 0.0 with no raw organizer score. This notebook stays experimental. [Ubuntu clocks](ubuntu-timing.json) · [Ubuntu game and receipts](ubuntu-live.json) · [Archive checksums](archives.json)

In three additional Mac passes, calls that read the JPEG took a median **92.3%** of decision CPU on July and **91.7%** on November. The timers cover the full decoder helper call, including its output preparation. They count nested calls once. On 23 July turns and 28 November turns the player opened the same picture a second time for another reading. For all seven pending building orders that checked the inventory first, a board read followed in the same decision. [Call counts by pending order](decoder-profile.json) · [Timing code](decode_profile.py)

On two complete ten-minute Mac recordings, a separate diagnostic prepared the same inventory rows and board samples in the first read after a building order. Across ten August purchases and fifteen November purchases the decoder ran **25 times instead of 50**. Those decisions used **38.9% and 38.7% less CPU** respectively in four alternating replays. Every inventory, affected board and all 5,998 original moves matched. These timings apply to the 25 affected decisions. [Per-purchase frames and timings](build-read-diagnostic.json) · [Replay intervention](build_read_diagnostic.py)

The follow-up packaged this change with the five-color cache. It saved 3.63% and 3.69% of complete decision CPU on Ubuntu. The same notebook saved 2.88% and 3.05% on Mac. July on Mac missed the 3% target. [Four timing comparisons and notebook](purchase/)

### Reproduce the comparison

With Python 3.12, the pinned organizer dependencies, Playwright Chromium, libjpeg, a C compiler and Zstandard, run the following from the public checkout. Use a fresh output directory. The runner verifies the selected notebook and practice source, rebuilds the trial, restores the two original practice recordings and plays both notebooks on the new map. [Requirements](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt)

```sh
python benchmarks/cavebots/sampled-block-votes/native.py /tmp/cave-votes
```

To replay the side-by-side from archived Mac game files, run `survey.py INSTALLED KIT live-trial` to produce the survey JSON, then `film.py live-trial SURVEYS.json OUTPUT.mp4`. The colored cells are taken from actual cache hits and misses at the timestamp displayed above the board. [Camera verifier](live.py) · [Experimental notebook and camera archives](https://github.com/lucronn/sdcp/releases/tag/cave-sampled-block-votes)
