# Finding the same card borders faster

My memory-game player spent 93–96 milliseconds per game on five searches for card borders. I reused the Breakout player's edge calculation. It checks neighboring rows and columns, keeping red, green and blue separate so it can still see a border painted in a single color. [Watch the five pictures the notebook searched](five-border-scans.mp4) · [See the source change](reader.patch) · [Registered experiment](https://github.com/lucronn/sdcp/issues/89)

| One-minute card game | Previous CPU for 299 decisions | Trial CPU for 299 decisions | Median paired saving |
| --- | ---: | ---: | ---: |
| First shuffle | 248 ms | 137 ms | 45.4% |
| Second shuffle | 252 ms | 163 ms | 35.7% |
| Smaller window | 525 ms | 512 ms | 11.2% |

Each time column is the median of five complete runs. The saving is the median of the five within-pair reductions, with the notebook order alternating. Two of the five smaller-window pairs ran slower. Both notebooks replayed the same original packets on the Mac while a separate organizer rehearsal was running. [All 15 pairs](measurements.json) · [Original CPU profiles](baseline-profile.json)

The four recorded card games had 628 distinct decision pictures counted within games. Two Breakout games added 540 paddle outlines. Across **181,812,000 output pixels**, the original and revised readers produced identical bytes. The frozen notebooks returned all **1,494 original controls**, including the click coordinates. Separate source builds produced the same notebook and passed 490 tests each. [Verified counts](archive-verdict.json) · [Source archive](practice-source.tar.gz) · [Notebook identities](identity.json)

## Fresh games

On a new shuffle the notebook cleared **2 of five pairs**. The last match I could verify was at **21.6 seconds**. Both frozen notebooks reproduced all **299 controls** from those game pictures. [Play the 59.8-second recording](live/fresh-shuffle.mp4) · [Original packets and score file](live/fresh-card-inputs.tar.gz) · [Independent pictured pairs](live/pictured-pairs.json)

The four regular games matched on **596 of 596 controls** and **596 of 596 pictures**. I kept the previous notebook. The trial needed all five matches to ship. [Full four-game results](live/results.json) · [Selection receipt](selection.json)

## Reproduce

From this directory, use Python 3.12 or later with NumPy and Pillow. GitHub CLI can download the four public card archives. The two Breakout archives are already in this repository. The checker rebuilds both notebooks and reads every original image needed for the comparison. It recalculates the Mac timing statistics from their paired measurements. [Recording sources and checksums](archives.json)

```sh
python check_archives.py --archives /tmp/sdcp-card-archives --fetch > /tmp/sdcp-card-verdict.json
diff -u archive-verdict.json /tmp/sdcp-card-verdict.json
python check_film.py . ../../../site/fonts
```

To repeat the CPU measurements and replay the actual controls with the organizer SDK, extract each of the six input archives into a directory named for its key in `archives.json`. Rebuild the notebooks from this source archive and [the parent source](../../maze-last-return/practice-source.tar.gz) by running each archive's `build_submission.py` with an output notebook path. Run the complete replay with those paths and the local organizer kit.

```sh
python measure.py --repository ../../.. --runs /path/to/six-games --sdk /path/to/organizer \
  --parent /path/to/parent.ipynb --candidate /path/to/trial.ipynb --identity identity.json
```
