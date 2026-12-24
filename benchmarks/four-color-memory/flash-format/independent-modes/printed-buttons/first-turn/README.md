# What delayed the first turn?

The revised reader clicked the right button on a saved Ubuntu opening, but by the time it replied the organizer had advanced four frames. A profile of that opening found two startup costs. The player unpacked its alphabet in Python and loaded other game handlers after it had identified the memory game. This trial uses the standard library’s native base64 decoder and returns as soon as it has selected the memory handler. All 203,840 decoded reference bytes and every optical threshold are identical. [Exact source changes](update_source.py) · [Tests of starting and switching games](test_memory_configuration.py) · [837 installed tests](installed-tests.txt)

| Five new paired runs on each host | Mac | Ubuntu |
| --- | ---: | ---: |
| Median first reply, original startup → revised startup | 81 → 41 ms | 101 → 51 ms |
| Correct opening clicks with complete recordings, original → revised | 5 → 5 | 1 → 3 |
| Wide Easy and Hard rounds, revised | 6 and 7 | 6 and 7 |
| Fresh November Easy and Hard rounds, revised | 6 and 7 | 0 and 0 |

The five-run Ubuntu median includes two skips from each build. In the three pairs where both builds clicked the right button, the median click took **136 ms before and 72 ms after**. The revised build received all 596 frames in every run on both hosts. On the repeated-color game it completed one round and withheld the ambiguous second answer on both hosts. It met the entire registered target on Mac. Ubuntu missed two of the five required openings. Both candidates remain experimental. [Mac clocks, actions and frames](results-mac.json) · [Ubuntu clocks, actions and frames](results-ubuntu.json)

## Where the time went

I replayed the exact first packet from two Ubuntu games on the Mac and timed the first decision inside the player. In eight fresh processes per configuration, the repeated opening took a median **20.6 ms of CPU** originally, **14.8 ms** with only the handler change, **16.3 ms** with only the new encoding, and **11.1 ms** with both. The other opening fell from **21.5 to 11.9 ms**. All four configurations returned the same click on each picture. This measurement excludes loading the agent module and the organizer’s transport. [Every CPU and wall-clock sample](opening-cost.json) · [Four-way comparison](opening_cost.py)

## The opening that still fails

At 1512 × 982 on Ubuntu the lettering reader found both requested buttons. The game player still skipped all 149 turns in each mode. Its board detector examines a 140 × 91 image and requires exactly four pad-shaped regions. Part of the title also met its size and shape thresholds. It counted five regions and stopped before it asked the lettering reader where to click. The outlines below come from the frozen detector on the original opening. [Dimensions and both actual decisions](november-ubuntu.json) · [Replay the detector](inspect_board.py)

![The detector outlined the four colored pads and part of the heading above them.](november-ubuntu.png)

On the same viewport the Mac camera rendered the heading differently. The detector kept four regions, the player clicked the requested buttons and both games started. [Mac component bounds and clicks](november-mac.json)

## Reproduce

The revised startup matched all **596 controls and 596 decision-time pictures** from the selected notebook in the organizer’s four standard games on each host. The baseline on Mac is the preceding same-machine, same-seed capture. Ubuntu played both notebooks and ran all 27 cells in both supported save layouts. [Mac standard games](stock-mac.json) · [Ubuntu standard games](stock-ubuntu.json) · [Both save layouts](stock-saves-ubuntu.json)

Extract one host’s five game archives from the [experimental release](https://github.com/lucronn/sdcp/releases/tag/printed-menu-first-turn) into the same directory. Run `python compare.py RECORDINGS --host ubuntu` or `--host mac` here with Pillow. The scorer checks the notebook and seed, opening pixels, timestamps of the acknowledged clicks, pictured cues, visible echoes and subsequent levels. Round counts require the full native recording. [Frozen criteria](registration.md) · [Notebook identities](builds.json) · [Game archive hashes](archives.json) · [Native Ubuntu workflow](https://github.com/lucronn/sdcp/actions/runs/51659693345)
