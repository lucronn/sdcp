# A flower on the last move

At 1:58.4 in the September 14 maze, my two players had seen the same 592 pictures. Both had five units of charge. The installed player went left. The trial remembered where three flowers had moved on an earlier visit to the room and went right. Two seconds later, the first player had run out of charge. The trial had caught a flower with its last move and had eleven charge left. [Watch the 24.5-second comparison](the-flower-on-the-last-move.mp4) · [See the two original views at 2:00.4](one-move-left.jpg)

The trial caught another flower and picked up a battery. At 2:05.4 it had 15 charge. The nearest remaining battery was 22 steps away. The stairs were 34. That attempt ended at 2:10.2. [Full trial](full-trial.mp4) · [First 2:15 of the installed player](selected-opening.mp4) · [Measurements from the original pictures](pictures.json)

## Ten-minute result

| September 14 maze | Installed | Trial |
| --- | ---: | ---: |
| Best pictured score | 84 | 98 |
| Highest floor | 7 | 7 |
| Attempts depleted on seven | 8 | 8 |
| Scheduled decisions answered | 2,999 | 2,999 |

The trial hit 98 on attempts four and six. Both players entered floor seven with eight charge on the first visit and seven on all seven returns. The nearest battery was nine steps from the entrance. The trial's ninth attempt was on floor one at the deadline. I kept the installed notebook. The trial missed two conditions I had set before playing. [Registered comparison](registration.md) · [Per-attempt scores and entry charge](results.json) · [Entrance distances](pictures.json) · [Floor-seven issue](https://github.com/lucronn/sdcp/issues/84)

On the separate September 15 board, each player reached floor 17 and scored **408** in two minutes. All 599 pictures and replies matched between players. On the regular 30-second racing, maze, mining and flight games, all 596 pictures, all 596 replies and all four scorecards matched. [Independent board results](results.json) · [Four-game comparison](regular.json)

## How the retry works

The player recognizes a room by its opening picture and records the cells occupied by flowers after each move that spent charge. Duplicate pictures do not count as extra moves. On a return visit, it looks for the same sequence. When its route to the stairs is short of charge, it can search up to 12 previously seen moves for a reachable catch. It checks each new picture and stops using the sequence when the flowers disagree or it picks one up. [Player changes](candidate.patch) · [Four targeted tests](test_flower_visits.py)

On the first visit, the player moved left while the flowers moved. On the second visit it went up. The flowers still occupied the same cells at the start and after each of the first two moves. From that point, either Up or Right could lead to a flower within five moves. Neither Left nor Down could. The trial went right four times, then up. [Routes allowed by the earlier pictures](fork.json) · [Original camera JPEGs](pictures.tar.xz)

## Reproduce the comparison

Use Python 3.11 or newer with NumPy, Pillow and Polars. Download the [pinned practice source archive](https://github.com/lucronn/sdcp/releases/download/paddle-command-clock/practice-source.tar.gz). From this directory, supply a path for each new output and run

```sh
python prepare.py /path/to/practice-source.tar.gz /tmp/flower-source /tmp/flower-trial.ipynb
python score.py --source /tmp/flower-source
python fork.py
python photos.py --source /tmp/flower-source
python regular.py
python recordings.py
```

The recording check also needs FFmpeg and ffprobe. It matches every recorded frame number and game time to its gateway turn, then checks sample decoded video frames against the original JPEGs. Running `python film.py` rebuilds the short comparison from the original JPEGs. [Camera](capture.py) · [Turn numbers and times for the full trial](full-trial.jsonl)

With the organizer's public practice kit unpacked, the following command replays the whole selected-game ledger through the trial source. The first 60 inputs use original JPEGs. Later turns use the optical readings saved by the recorder. The experiment separately played both games through the practice gateway. [Archived source-replay results](source-replay.json) · [Both notebook identities](identity.json) · [Local test result](tests.txt)

```sh
python replay.py candidate /tmp/flower-source /tmp/flower-trial.ipynb /path/to/unpacked/kit
```

The complete [September 14 control](../september-maze.tar.xz), [September 14 trial](trial.tar.xz), [September 15 control](other-control.tar.xz), [September 15 trial](other-trial.tar.xz), [filmed control](control-camera.tar.xz) and [four-game regression run](regular.tar.xz) include the original practice receipts and decision ledgers. Each maze peak and depletion is linked to an original game picture. The gateway returned an empty raw score and wrote 0.0 in its output row. Scores in the comparison come from the game screen.
