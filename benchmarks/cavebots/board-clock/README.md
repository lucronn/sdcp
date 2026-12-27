# Two digs, two different reads

I read 159 rows of a picture to decide to do nothing. Now it takes 66.

In Cavebots, a robot needs time to dig. At 7.0 seconds the stone counter still says three. SDCP checks the counter and the target, then waits. At 9.4 seconds the next dig has paid out. This time it needs the board too. The old reader opened the same JPEG twice, first for 27 rows and then for 149. The trial got all 149 on its first read.

[Watch the two checks in slow motion](https://lucronn.github.io/sdcp/#replay-d2a876ffbf191a5f) · [Original MP4](../../../media/practice-demos/cave-board-clock/two-digs.mp4)

## What changed

A check 0.4 seconds into a nearby dig needed the board just 2 times out of 131. At 0.8 seconds it needed the board 93 times out of 129. I used the distance and time since a confirmed command to choose which rows to read together. Every dig still needs a visible change in the tile and the stone count.

I used the same five recordings to choose the timing and measure it. The player made the same **7,345 decisions**, including every command argument. Its 3,763 crops and 1,243 board surveys matched reference reads of the full pictures.

| Distance and time after the click | Turns with a different first read | Change in JPEG reads | Change in returned rows |
| --- | ---: | ---: | ---: |
| One block, 0.4 s | 131 | +2 | −12,174 |
| One block, 1.2 s | 36 | +6 | −2,642 |
| One block, 1.6 s | 15 | +1 | −1,332 |
| Four blocks, 2.0 s | 26 | −11 | +1,533 |
| Total | 208 | −2 | −14,615 |

The four-block change spent extra rows to avoid opening a JPEG a second time. Across the five games the reader returned **372,487 rows** of 800 RGB pixels, down from 387,102. Native JPEG reads fell from 4,019 to 4,017. These counts include the extra reads when a dig finished early.

## Time spent deciding

I timed the entire player call on the three 90-second recordings. Of 1,347 decisions, 32 started with a different read. Each pair covers all three recordings. I alternated which player went first across eight pairs. The percentages are medians of the eight paired changes in thread CPU time. The final column gives the median 95th percentile for a single decision.

| Host | CPU saved on 32 decisions | Pairs faster | CPU saved on all 1,347 | Pairs faster | 95th percentile, selected → trial |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Mac arm64](mac.json) | 21.04% | 8/8 | 2.67% | 5/8 | 3.480 → 3.222 ms |
| [Ubuntu x86-64](ubuntu.json) | 19.78% | 8/8 | 0.90% | 8/8 | 3.228 → 3.224 ms |

## A new map

I ran each notebook for 30 seconds on a new map. On each machine, both notebooks saw the same 596 pictures and made the same 149 moves. They dug 11 blocks and bought one power building. The stone counter went from nine to three. In every run the battle was visible for at least 29 seconds. The organizer returned 0.0 and supplied no raw score.

Every run had 148 confirmed actions and zero input timeouts. The game applied 147 of those actions on the same frame in both Mac runs and 137 in both Ubuntu runs. The last move in each run had no following observation.

Both hosts passed the [registered checks](protocol.md). Each ran 1,088 tests on the selected notebook and 1,093 on the trial with zero skips. I applied the change to the [development player](development.json), where 1,082 tests passed. The [selected contest notebook](../../falling-blocks/cleared-entry/qualification.md) has its own qualification step.

## How to check it

[Conditions recorded before timing](https://github.com/lucronn/sdcp/blob/ce055f5df2a10d7e6e8ec98c725e57ff0eb84c80/benchmarks/cavebots/board-clock/protocol.md) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/52161357132) · [Trial source, notebook and two evidence archives](https://github.com/lucronn/sdcp/releases/tag/cave-board-clock) · [File sizes and hashes](archives.json)

Use Python 3.12 with [the organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), a C and C++ compiler, Git, libjpeg development files and Zstandard. Use a full checkout of this repository. Run the following from this directory in a new workspace. The installer downloads the pinned public kit and the selected release, rebuilds the two notebooks and runs both test suites.

```sh
work=$(mktemp -d)
python -B prepare_players.py "$work"
gh release download cave-board-clock --repo lucronn/sdcp --pattern 'cave-board-*.tar.zst' --dir "$work"
for host in mac ubuntu
do
    archive="$work/cave-board-$host.tar.zst"
    python -c 'import hashlib, json, sys
with open(sys.argv[2], "rb") as f:
    actual = hashlib.file_digest(f, "sha256").hexdigest()
if actual != json.load(open("archives.json"))[sys.argv[1]]["sha256"]:
    raise SystemExit("Archive hash mismatch")' "$host" "$archive" || exit 1
    mkdir "$work/$host"
    zstd -dc "$archive" | tar -xf - -C "$work/$host"
    python -B assess.py "$work/$host" --check "$host.json" --live "$work/selected/kit" "$work/selected/source" || exit 1
done
```

The check reconstructs the timing pairs and the differences in JPEG reads from the logs. It checks the practice pictures, serialized requests, controls, previous actions and score rows. It rereads the tile, stone counter and purchase events in the saved JPEGs. The dig logs record the individual row ranges. For the full-game totals, replay every turn using the original cameras. This downloads the five recordings one at a time.

```sh
python -B match.py "$work"
python -m playwright install chromium
python -B live_pair.py "$work/live" "$work/selected/kit" "$work/selected/source" \
    "$work/selected/sdcp-contest.ipynb" "$work/trial/sdcp-contest.ipynb"
python -B assess.py "$work"
```

New runs measure the host that runs them. [Film source](film.py) · [Frame numbers and MP4 hash](film.json) · [Reader change](board-clock.patch) · [Regression tests](test_board_clock.py) · [Issue 341](https://github.com/lucronn/sdcp/issues/341)
