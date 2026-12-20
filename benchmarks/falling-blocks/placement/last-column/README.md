# Stopping on the chosen column

At 13.8 seconds, both players saw the blue piece one column short. The game had accepted the previous Right. The installed player pressed Right again and went one column too far. The trial waited for one turn. Its third piece landed **2.35 seconds sooner** and left **zero gaps** underneath. The installed player left three. [Watch the 15-second comparison](https://github.com/lucronn/sdcp/raw/refs/heads/main/benchmarks/falling-blocks/placement/last-column/overshoot.mp4)

![The blue piece one column past the gold marker on the left and on its intended column on the right](overshoot.png)

| Fresh three-minute board | Installed rows | Trial rows | Replies per player |
| --- | ---: | ---: | ---: |
| Mac | 10 | 10 | 899 of 899 |
| Linux VPS | 10 | 9 | 899 of 899 |

I kept the installed player on both machines. The trial needed to clear more rows on each board. All four players survived and every control arrived. The two machines played different piece sequences. On Linux the first changed request was a second Left against the wall. Both pieces stopped on the same square. [Registered threshold](https://github.com/lucronn/sdcp/issues/58) · [Full results](results.json) · [Selection](selection.json)

## What changed

The player compares the current picture with its previous placement choice and the game's input receipt. It can wait once when the same piece still appears one column from its target, the pile and target match, and the previous key is still held. It can retry on the next decision. The old notebook reproduced every one of 899 recorded decisions. The trial changed 13 repeats. The verifier also checked 22 cases covering delayed input, mismatched pictures and retry behavior. [Notebook change](last-column.patch) · [Verifier](probe.py)

The practice gateway ran Steven Lambert’s unmodified falling-block game. It supplies no numeric score. The verifier counts a row when it sees the matching cells disappear between original game pictures. It checks the organizer's receipts, submission row and every recorded decision. These are external practice games. [Upstream board](https://gist.github.com/straker/3c98304f8a6a9174efd8292800891ea1) · [Practice setup](protocol.json)

## Replay

From this directory, with Python, NumPy, Pillow and Polars installed, run the following. The video also needs FFmpeg. Each original archive includes the game pictures, inputs, action receipts and served module fingerprints.

```sh
python verify.py > measured.json
diff -u results.json measured.json
python film.py
```

[Mac installed](mac-installed.tar.xz) · [Mac trial](mac-candidate.tar.xz) · [Linux installed](linux-installed.tar.xz) · [Linux trial](linux-candidate.tar.xz). Both candidate source suites passed all 382 tests. [Mac suite](mac-suite.txt) · [Linux suite](linux-suite.txt) · [Predecessor KVM gates](gates.json)

To play a fresh game, use the competition's configured practice environment. Copy the organizer's `gga` and `kaggle_evaluation` directories into a fresh kit. Copy this directory’s `games.json` into the kit and save the upstream HTML as `assets/board.html` inside it. The required SHA-256 is in the protocol. Extract the published practice runner, then run the trial. The installed notebook can be substituted to replay the comparison. Add `--salt sdcp-last-column-linux` for the second board. [Practice runner](../../../racing-health/visible-cap/runner.tar.xz) · [Installed notebook](../../../racing-health/visible-cap/installed.ipynb) · [Trial notebook](candidate.ipynb)

```sh
tar -xf ../../../racing-health/visible-cap/runner.tar.xz
python play.py runner /path/to/kit candidate.ipynb fresh-trial
```
