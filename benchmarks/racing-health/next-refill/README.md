# One refill, one reward

At 3.6 seconds in an Off Line practice race, my player could see one blue square. Its route planner counted 14 refills by predicting 14 frames of contact with that square. In the recording the square disappeared on contact, and the health bar filled once. I changed the planner to count the next refill once and reconsider when it sees the next picture, a fifth of a second later.

![The single blue square and the frames in which each planner counted it](refill.png)

| 90-second organizer practice | Installed score | Trial score | Pictures off the stripe, installed → trial |
| --- | ---: | ---: | ---: |
| Mac | 519 | 529 | 14 → 5 |
| Linux VM | 526 | 529 | 7 → 5 |

Both machines showed the same opening track layout despite their different organizer seeds. At 3 seconds, both players saw the same picture. The installed player requested Up and the trial waited. The trial first led at 17.8 seconds. Each of the four races returned all 449 decisions. I read the displayed scores from the recorded pictures. The organizer returned a null score for each practice run. [Watch the original Mac races side by side](https://github.com/lucronn/sdcp/raw/refs/heads/main/benchmarks/racing-health/next-refill/refill-race.mp4).

On eight independently generated courses, both players finished all eight. The trial took **19 fewer hits**, collected **eight fewer refills** and scored **6,576** against the installed player's **6,596**. That missed the selection threshold I set before playing. I kept the installed player. [Registered test](https://github.com/lucronn/sdcp/issues/59) · [Selection](selection.json) · [Course logs](courses/).

## Reproduce the measurements

From this directory, with Python, NumPy, Pillow, Polars and a C compiler installed, run the following commands.

```sh
python verify.py > /tmp/refill-results.json
diff -u results.json /tmp/refill-results.json
```

The verifier reads the score and stripe from every decision picture, replays the eight course logs for each player and compares the planner with exhaustive search on 82 small fields. With the organizer SDK, add `--sdk /path/to/organizer` to replay all 1,796 control requests. Add `--exact-fixture-jpegs` with a matching imaging stack to verify all 3,600 fixture pictures byte for byte. [Original race packets and pictures](races.tar.xz) · [Measurements](results.json) · [Frozen trial notebook](candidate.ipynb) · [Code change](once.patch).
