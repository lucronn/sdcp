# Flying from the player manual

I gave both pilots the game author’s start instructions and controls. In 45 seconds the released pilot cleared **0 gates** on its first flight. The trial cleared **8 gates**. The best score went from **0 to 110**. On a fresh course, the table listed a controller and a keyboard. The trial picked the keyboard’s up arrow and cleared **8 gates** on its first flight. [Watch the 24-second comparison](player-manual.mp4#t=2) · [See the changed binding](player-manual.mp4#t=10)

| Course | First-flight gates, release → trial | Best pictured score, release → trial | Replies, release / trial |
| --- | ---: | ---: | ---: |
| Author’s instructions | 0 → 8 | 0 → 110 | 224 / 224 |
| Mixed devices | 0 → 8 | 0 → 110 | 224 / 224 |
| Ordinary sentences | 8 → 8 | 110 → 110 | 224 / 224 |

The previous table experiment accepted two columns and expected the whole control field to be a table. The new reader picks out an input/action table inside the player instructions. A device column tells it which bindings belong to the keyboard. It checks nearby keyboard commands against the table and declines a conflicting binding. Flight steering still uses the plane and openings in the pictures. The game supplies no title or identifier to the contestant in these three courses. [Author’s original manual](https://github.com/Abolfazl-Arzandi/flying-game/blob/8647c8d1567e2b1c863d1526d1c7769865765e32/README.md#how-to-run) · [Exact manuals and seeded courses](courses.json) · [Reader patch](manual.patch) · [Earlier two-column experiment](../)

On the original prose course, **224 of 224** controls and **896 of 896** original camera frames matched. A gate counts only after the referee sees the plane approach the pillars, pass through the gap and emerge. A best score requires the same digits in two consecutive pictures. The receipts also check the keyboard state after accepted presses, holds and releases. [Pictured passages and accepted controls](results.json)

The previous score reader recognized 348 of 896 pictures in the author's trial flight. Its highest corroborated reading was 98. I transcribed 34 Linux score lines from that flight and reused the existing digit matcher. With those shapes it read 896 of 896 pictures, agreeing with all 348 readings the previous reader could make. Two consecutive pictures confirmed **110** points. The final picture showed **111** once. On the separately seeded mixed-device flight it read 896 of 896 pictures. This is a change to the independent practice scoreboard. [Read the 34 printed score lines](linux-score-lines.png) · [Exact source pictures and labels](hud-labels.json)

## Four stock games

Each notebook went through the July 23 circuit in stock order on one native x86-64 Linux worker. Each game had 30 game seconds. The comparison checks the requested controls, accepted actions, camera digest at every scheduled decision, rendered frame count and pictured outcome. [Original capture job](https://github.com/lucronn/sdcp/actions/runs/51054435536) · [Conditions registered before play](https://github.com/lucronn/sdcp/issues/132)

| Stock game | Matching controls | Matching decision pictures | Pictured outcome, release / trial |
| --- | ---: | ---: | --- |
| off_line | 149 | 149 | 171 / 171 points |
| blarglike | 149 | 149 | 20 / 20 points |
| cavebots | 149 | 149 | ≥ 29.0 / ≥ 29.0 seconds |
| asteroid_capitalist | 149 | 149 | 540 / 540 dollars |

I released the new notebook after all **596** stock controls and all **596** stock decision pictures matched. The performance figures are from public practice games. The release decision preserves the organizer score rows separately. [Selection](selection.json) · [Original file sizes and checksums](archive.json) · [Download the archives](https://github.com/lucronn/sdcp/releases/tag/flight-player-manual)

## Reproduce the result

With Python 3.12, patch, zstd, libjpeg and a C compiler, run these commands from the public checkout. The verifier downloads the original cameras and score files, rebuilds both contestants and repeats the checks.

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/thrust-flight/control-table/portable/verify.py /tmp/verify-flight-manual
```

[Qualified contest notebook](https://github.com/lucronn/sdcp/releases/download/flight-player-manual/sdcp-contest.ipynb) · [Practice source](https://github.com/lucronn/sdcp/releases/download/flight-player-manual/practice-source.tar.gz) · [Installed tests](installed-tests.txt)
