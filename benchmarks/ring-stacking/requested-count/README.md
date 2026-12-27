# Checking the ring count before the first move

I asked the player to move six rings. It stopped after 10.9 seconds. It had moved three.

The previous player solved the default stack in seven moves and waited. The new player read the number in the instructions, clicked the pictured plus button three times and checked the stack after each click. It then moved all six rings in **63 legal drops**, the minimum. [Watch both Ubuntu games in 25 seconds](../../../media/practice-demos/requested-ring-count/six-rings.mp4) · [Camera frames used in the replay](film.json) · [Build and recordings](https://github.com/lucronn/sdcp/releases/tag/requested-ring-count)

| Requested stack | Previous player | New player on Mac | New player on Ubuntu | Minimum legal drops |
| --- | --- | ---: | ---: | ---: |
| Five rings, square board | Three in 10.90 s | 50.10 s | 50.10 s | 31 |
| Six disks, wide board | Three in 10.90 s | 101.70 s | 101.70 s | 63 |

These times are the first game pictures showing the whole stack on the rightmost peg. I tested the original [Douile game](https://github.com/Douile/tower-of-hanoi/tree/492a3f0a43fa25b65c10bf42a3c24b926fd10c7a) in the public organizer with its title and category withheld. The game starts with three rings. The square brief asks for “five rings” and the wide one asks for “6 disks”. Each pair received the same opening picture, seed, clock and instructions. This is an additional practice game. The organizer wrote a placeholder zero in each output file. [Frozen protocol](protocol.md) · [Exact cases](cases.json) · [Practice issue](https://github.com/lucronn/sdcp/issues/311)

## What the player waited for

The planner already knew how to transfer a larger stack. Its setup code recognized four rings and allowed one increment. Now it reads a requested count in digits or words, permits one outstanding click, and looks for exactly one new ring before clicking again. A rejected click can be retried. The player withholds another setup click when the picture is ambiguous or a ring has already moved. [Player change](count.patch) · [Six regression tests](test_requested_count.py)

In the six-ring games the player requested the increases at frames **4, 12 and 20**. They took effect at frames **8, 16 and 24**. The new rings appeared at frames **11, 19 and 27**. The player first requested a lift at frame 28. The camera takes a picture just before each input takes effect. The independent scorer reads the original JPEGs, checks the button under each click and matches each lifted ring and legal drop to a delivered Space key. [Receipt and setup checks](score.py) · [Independent ring geometry](../verify.py)

## What I checked

The trial completed both tasks on its first attempt on each host. It answered **1,846 requests** across four games. All 1,842 available receipts checked out. Each game's last reply has no later observation. Every trial finished with the requested stack, zero input timeouts and zero extra drops. The two notebooks also matched all **1,492 earlier commands** on four solved ring boards and the four public starter games. [Original cards and decision](results.json) · [Earlier commands](controls.json) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/52083983198)

The original Mac baseline recording stopped at 28.4 seconds when its request journal ran out of disk space. The organizer's automatic retry failed with the same error. I kept that attempt and registered a replacement before replaying the full comparison. Every one of the 142 retained pictures and moves matched the replacement run at the same decision. The measurements in the table use the complete games. [Interruption and restart](https://github.com/lucronn/sdcp/issues/311#issuecomment-8116304688) · [Incomplete archive](https://github.com/lucronn/sdcp/releases/download/requested-ring-count/mac-interrupted.zip)

The trial package passed **1,022 tests** on each platform. The development checkout passed **1,009 tests** in staging and after applying the ring change. Its other development work gives it a different notebook digest. I used Kaggle’s client offline to prepare a 937,216-byte notebook with all 31 cells and replayed it against the 1,846 trial requests. Every reply matched. At the time of this experiment, the contest download was [visible-racing-bottom](../../racing-health/visible-bottom/selection.json). [Build](package.json) · [Development receipt](development.json) · [Serialization](serialization.json) · [Replay by host and game](serialized-replay.json)

## Reproduce

Use Python 3.12 with the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) and run these commands from this directory in a full checkout. Set `KIT` to the [original organizer kit](../../submission-output/public-roster/hosted-linux/inputs.json) and `READER` to a directory extracted from the [original practice source](https://github.com/lucronn/sdcp/releases/download/visible-racing-bottom/practice-source.tar.gz). The verifier checks each organizer request against its original byte digest and reconciles the full-size game pictures, receipts and Parquet rows. [Archive hashes](archives.json)

```sh
gh release download requested-ring-count -R lucronn/sdcp -D records
python3 -B audit.py records "$KIT" > checked.json
cmp results.json checked.json
python3 -B comparison.py records/ubuntu-rings.zip ubuntu six six-rings.mp4 > frames.json
```

The video follows both cameras on the same game clock. The playback speed changes at setup and during the longer transfers. A circle marks the plus input on its effective frame. The source frame list and JPEG digests identify every picture used. FFmpeg and the [project fonts](../../../site/fonts/) are required.

To repeat the offline upload check, install `kaggle==2.2.6` in the same environment. To repeat the earlier command comparisons, place [mac-ring-games.tar.gz](https://github.com/lucronn/sdcp/releases/download/pictured-ring-stacks/mac-ring-games.tar.gz) and [mac-confirmed-games.tar.gz](https://github.com/lucronn/sdcp/releases/download/confirmed-ring-moves/mac-confirmed-games.tar.gz) in `records`. Restore the [mixed roster camera](../../mixed-practice-roster/complete-camera/README.md) as `MIXED`. Set `OLD` to the [original notebook](https://github.com/lucronn/sdcp/releases/download/visible-racing-bottom/sdcp-contest.ipynb).

```sh
python3 -B wire_replay.py records records/sdcp-contest.ipynb "$READER" "$KIT" > serialized-check.json
cmp serialized-replay.json serialized-check.json
python3 -B controls.py records "$MIXED" "$OLD" records/sdcp-contest.ipynb "$READER" "$KIT" > control-check.json
cmp controls.json control-check.json
```

To build the trial, place the source archive from `visible-racing-bottom` here and run `python3 -B build.py practice-source.tar.gz "$KIT" trial`. Install Chromium with Playwright and use `python3 -Bu record.py fresh-run five six` for a fresh comparison. The [workflow](../../../.github/workflows/practice-requested-rings.yml) runs each pair on a separate Linux worker.
