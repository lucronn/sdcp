# The second right arrow

The maze player had two reasons to go right twice. The corridor was clear, and the player had walked those same squares on its last visit. Agreeing with itself made it wait.

At 2:21.4 on December 11 both notebooks sent Right. At 2:21.6 the trial sent the second Right. The selected notebook waited for a picture and sent its second arrow at 2:21.8. The two original screens show the trial at the bend at **2:22.0**, one decision ahead. Each spent two charge. [Watch the comparison](the-second-arrow.mp4) · [Watch the full ten-minute trial](full-december.mp4) · [Original pictures](corridor-pictures.tar.xz)

## Ten minutes on each board

| Practice board | Best score for both | Selected player reached it | Trial reached it | Time saved |
| --- | ---: | ---: | ---: | ---: |
| [December 11](december.tar.xz) | 1,216 | 8:47.0 | 8:33.0 | 14.0 s |
| [September 14](september.tar.xz) | 957 | 9:48.8 | 9:29.6 | 19.2 s |
| [June 8](june.tar.xz) | 1,911 | 9:23.2 | 9:23.2 | 0.0 s |
| [December 21](later-december.tar.xz) | 1,566 | 7:34.4 | 7:26.4 | 8.0 s |

The trial answered all 2,999 scheduled decisions on every board. Across all 14 completed attempts, the sequence of **5,545 distinct consecutive readings** of floor, square, food and charge matched the selected notebook. The trial had more time for a final attempt on three boards. December 11 still fell 44 points short of the earlier high of 1,260, so I kept the selected notebook. [Game evidence and route comparisons](results.json) · [Selection decision](selection.json) · [Open follow-up](https://github.com/lucronn/sdcp/issues/85)

The clean build passed 481 tests and matched all 743 pictures and replies through the December junction. On the independent September 16 board both players scored 216 and matched all 599 turns. The four regular games matched all 596 pictures and replies and all four scorecards. [Repeat](repeat.tar.xz) · [Control](control.tar.xz) · [Independent maze](independent.tar.xz) · [Regular games](regular.tar.xz)

## What changed

The ordinary corridor planner already checks the two squares, the time and whether the first input was accepted. The trial also requires the remembered crossing to agree about the first and second directions, their intermediate position and what each move costs. It checks memory again before issuing the second arrow. If the board or memory disagrees, it waits for the next picture. [Player patch](player.patch) · [Regression tests](test_recalled_corridor.py) · [Criteria set before play](registration.md)

Compared with the earlier 1,260-point game, the trial reproduced the first **729 pictures and replies**. At 2:26.0 the earlier player went left and the trial went up on the same picture. The trial had 44 charge and wanted nine left at the stairs. With the first step fixed to Left, the best route using stationary supplies priced the exit at 26. The remembered route priced it at 32. The trial followed that route. Both exit values are estimates. [Earlier score and recorded control](results.json) · [Replay of the choice](junction-fork.json)

## Reproduce

Download the [source of the selected parent](https://github.com/lucronn/sdcp/releases/download/maze-crossing-routes/practice-source.tar.gz). With Python 3.11 or later, Pillow, NumPy, Polars and FFmpeg, run the following from this directory in the public checkout. Use a new directory for the rebuilt source.

```sh
python prepare.py /path/to/practice-source.tar.gz /tmp/second-arrow-source /tmp/second-arrow.ipynb
python verify.py --source /tmp/second-arrow-source
python video.py
python film.py
```

The verifier re-reads the score photographs, input receipts and frame hashes in the archived games, including the older December 11 high. It compares each regular game against the selected parent. The video check compares the two enlarged panels and samples of the full movie with the original JPEGs. Scores are the visible in-game scores. The practice gateway returned no raw score and wrote zero to its output row.

With the organizer's public SDK extracted locally, run `python source_replay.py trial /tmp/second-arrow.ipynb /tmp/second-arrow-source /path/to/kit` to replay the trial on seven archived games. The `junction` mode traces the trial's first different direction against the earlier high. The `earlier` and `selected` modes take their respective notebooks and trace the original timing difference. The replay uses the recorded optical readings and the original JPEG when an optical reading is missing. It requires zstd and the earlier maze archives. [Source replay results](archive.json) · [Selected notebook trace](selected-fork.json) · [Earlier notebook trace](earlier-fork.json)
