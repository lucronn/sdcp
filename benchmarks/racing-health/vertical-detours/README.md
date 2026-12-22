# Two ways to stay on the racing stripe

In Off Line, the green stripe earns points and traffic makes it hard to stay there. I tried making the car more willing to move up or down. Both drivers saw the same road. After a minute the released driver led **349 to 345**. [Side-by-side replay](staying-on-the-stripe.mp4) · [Original released score](released-score.jpg) · [Original trial score](trial-score.jpg)

| One minute of public organizer practice | Released driver | Trial |
| --- | ---: | ---: |
| Final points on screen | 349 | 345 |
| Pictures on the stripe | 292 | 288 |
| Pictures off the stripe | 5 | 9 |
| Scheduled turns answered | 299 / 299 | 299 / 299 |
| Game frames drawn | 1,200 | 1,200 |
| Organizer score saved | 0 | 0 |

The first 56 control requests matched. At 11.4 seconds both cars had 63 points and identical camera history. The released driver sent no new keys. The trial queued one frame of Up after three empty frames. Both controls were acknowledged. Each game reached the time limit with no crash, dropped reply or input timeout. The other two decision pictures in each run showed the menu. [The picture both players saw](first-move.jpg) · [Frame numbers and controls](results.json)

The planner normally charges 0.45 for a step up or down and 0.045 for a sideways step. The trial reduced the first cost to 0.15 in all three implementations. The test required at least three more points, fewer pictures off the stripe and no additional game over to qualify for a longer run. The trial missed the first two conditions. I kept the released notebook. This comparison covers one public course on macOS. [Registered test](https://github.com/lucronn/sdcp/issues/114) · [Exact change](vertical.patch)

## Reproduce the comparison

The archive contains both original camera streams, accepted control records, organizer receipts, Parquet score files and final score pictures. Its SHA-256 is `8648df7a0642b1aa5157fdedcf13e5002fcf8ceb1bf39a49f9283e68bc563634`. The verifier reads each original JPEG, measures the playfield, checks the score and stripe, and compares the first different controls on identical inputs. Its independent resize left two intermediate scores unreadable in each run. Both final scores and every stripe reading agreed. [Original races](races.tar.gz) · [Verifier](verify.py) · [Practice source](https://github.com/lucronn/sdcp/releases/download/maze-display-evidence/windowed-practice-source.tar.gz)

From this directory, unpack the races to `originals/` and the practice source to `practice-source/`. With Python 3.12, Pillow, NumPy and Polars installed, run:

```sh
python verify.py originals practice-source --check
python film.py originals race.mp4
```

The film uses FFmpeg and the fonts in this checkout. To rebuild the trial notebook, apply `vertical.patch` with `patch -p1` inside a copy of the practice source and run `python build_submission.py trial.ipynb`. The two expected notebook hashes are in the result file. Both notebooks played the organizer's stock game with the same practice date, seed salt, and four-frame decision interval. [Recorder](../../unfamiliar-paddle/play.py) · [Notebook hashes and outcome](results.json)
