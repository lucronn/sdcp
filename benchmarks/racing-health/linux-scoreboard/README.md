# Reading the Linux racing scoreboard

The released driver finished the July race with **169 points**. The old recorder last confirmed **119**, eight seconds before the finish. At 10.2 seconds it read a printed 56 as 66. Both Linux runs from the earlier four-game comparison have the same 149 decision-picture hashes and controls as the new July recording. Their original final picture is identical down to the last byte. [Watch the misread](https://lucronn.github.io/sdcp/#replay-d7f3c9d9331ab705?t=5.3) · [See the finish](https://lucronn.github.io/sdcp/#replay-d7f3c9d9331ab705?t=17) · [Original score recovery](original-scores.json)

I transcribed the digits from the original camera pictures, then added 44 examples of their shapes to the practice recorder. The December race stayed out of development until I froze the reader. Its camera differed from July on 105 of 149 decision pictures. Both games drew 600 frames and received all 149 replies. [Registered test](registration.md) · [Frozen reader](https://github.com/lucronn/sdcp/commit/3bd6fd0746f648b461ea659df2f4f0675c12b3c6) · [Captured games](https://github.com/lucronn/sdcp/actions/runs/51026177240)

| Printed racing scores | Previous correct | Previous wrong | Previous unread | Updated correct | Updated wrong | Updated unread | Printed finish |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| July, Linux | 57 | 10 | 80 | 147 | 0 | 0 | 169 |
| December, Linux | 57 | 10 | 80 | 147 | 0 | 0 | 169 |
| Earlier one-minute Mac race | 296 | 0 | 1 | 296 | 0 | 1 | 349 |

Each race opened with two menu pictures. The table counts the in-game score once per decision. Every earlier wrong Linux reading mistook a 5 for a 6. The practice recorder still requires successive readings to corroborate progress. The competition notebook rebuilds byte for byte and the public organizer still supplies no raw racing score and writes 0.0 in its output. [Full measurements](results.json) · [July labels](july.json) · [December labels](december.json) · [Mac labels](mac.json)

## Use the updated reader

The normal practice command on a fresh Linux worker reproduced all 149 December decision pictures and controls. It read the final 169 on frame 596. The packaged and installed practice sources each passed 545 tests. [Linux run](https://github.com/lucronn/sdcp/actions/runs/51027352523) · [Ordinary practice receipts](repeat.tar.gz)

Download and extract the practice source. Run its normal command with the released notebook, the organizer ZIP and a new output directory. The printed score appears in `practice.json` under `racing`. [Practice source](https://github.com/lucronn/sdcp/releases/download/linux-racing-scoreboard/practice-source.tar.gz) · [Released notebook](https://github.com/lucronn/sdcp/releases/download/visible-gate-approach/sdcp-contest.ipynb)

```sh
python practice_notebook.py sdcp-contest.ipynb race-output --official generalist-gaming-agent.zip --games off_line --minutes .5 --practice-date 2026-12-22 --practice-seed-salt score-read-dec22 --reuse-tool-catalog --hash-frames
```

## Reproduce the measurements

From this directory use Python 3.12, the pinned practice dependencies, a C compiler, libjpeg headers, patch and zstd. The verifier checks the public organizer files, rebuilds the notebook, derives the added shapes from July, and rescores the three original races. Use `--play` to also repeat the live December race with the normal practice command in headless Chromium. [Dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) · [Original camera and organizer files](https://github.com/lucronn/sdcp/releases/download/linux-racing-scoreboard/two-racing-scoreboards.tar.gz) · [Mac race originals](../vertical-detours/races.tar.gz)

```sh
python verify.py /tmp/verify-linux-racing
```
