# How long does it take to see a click?

Both players won the same Minesweeper game in the same 86 clicks. I cut the time from **51.7 to 43.5 seconds** by looking at pictures the player already had. [Watch both players](../../media/practice-demos/reveal-time/reveal.mp4)

## Where the time went

The organizer sends four camera pictures every 0.2 seconds. I played the [previous notebook](../board-starts/README.md) back through its original requests. It waited 0.6 seconds between clicks. In 30 of the 31 intervals, three identical pictures already showed the result at 0.4 seconds. The first reveal was still spreading. [Recorded intervals](baseline.json) · [Measurement code](baseline.py)

I changed when the player trusts a new number. It checks that the organizer applied the last click to the intended square and confirmed the intervening wait. The left button must be released. The last three pictures must match and only the clicked tile may have changed, from covered to one readable positive number. If the clues force a safe square, the player can click it immediately. Opening a board, watching an area spread, asking for help and marking mines still use their original timing. [Player change](reveal.patch)

## The same moves on the same clock

I ran the two notebooks in alternating order. Each pair used the same seed, instructions, game files, viewport and time limit. The wide board starts behind the Enter prompt I added in the [previous test](../board-starts/start.html). The others start with the board in view.

I timed the twentieth successful reveal from the start of the game to the first picture where the clicked square was visibly open. The next picture had to confirm it. One click can open several squares. The last column counts all safe squares open at the end of the short runs and at 20 seconds on the long run.

| Board | Earlier | Revised | Time saved | Safe squares before → after |
| --- | ---: | ---: | ---: | ---: |
| 900 × 760 | 12.5 s | 8.9 s | 28.8% | 68 → 69 |
| 375 × 740 | 12.7 s | 9.5 s | 25.2% | 64 → 78 |
| 459 × 773 | 13.9 s | 10.9 s | 21.6% | 48 → 72 |

The 20-second games delivered pictures through 19.8 seconds. The 55-second game delivered the picture at exactly 20 seconds. In the long game, 41 earlier clicks saved exactly 8.2 seconds. Both versions opened 80 safe squares and marked all 20 mines. The two short games ended unfinished. [Setup](freeze.json) · [Measurements](comparison.json) · [Independent check](compare.py)

## The first version missed

I set a 15% target on every board and required an earlier win in the long game. My first version won in 45.5 seconds, but the twentieth reveal on that board took 12.9 seconds, a saving of just 7.2%. The two players showed the same winning screen as an [earlier Mac recording](../pictured-minefield/responsive-grid/remaining-flags/pressed-flag/mac-win.jpg). I added the archived Mac labels to the referee after the initial references missed that heading. The referee checks all 80 safe squares and 20 flags as well. [First results](first/comparison.json) · [First player change](first/reveal.patch)

The number reader struggled with the 9 in the displayed count of 19. I already had the opening total and the confirmed flag. When the count is unreadable in both views, the player now checks every pixel below the board for a change. The visible clues still have to prove the next square is safe. Changing an 8 × 8 patch in the corner or erasing the count made it wait. An impossible count blocked both the early and the ordinary move. I froze the second version and reran all six games. [First check](first/footer.json) · [Revised check](footer.json) · [Test code](footer.py)

## Qualification

The six final games delivered 944 decisions, 3,776 pictures and 938 action receipts. I verified each shared click position, each camera request and each clock. I also ran 39 adverse cases, 13 checks of the normal confirmation timing and three simulated operations in progress. [Packet tests](proof.json) · [Test code](proof.py)

The notebook rebuilt byte for byte and passed all 1,112 installed tests. All 596 decisions and decision pictures in the four public starters matched the scored copy. The serialized upload was 1,024,715 bytes. Kaggle completed a private offline CPU run. I checked all 36 source cells and eight native helpers, then replayed the downloaded notebook on all 472 revised requests. [Selection](selection.json) · [Starters](stock-comparison.json) · [Kaggle receipt](hosted.json) · [Replay](download.json)

## Reproduce

Use Python 3.12 with the practice dependencies, the GGA 1.3 organizer kit at `KIT`, and FFmpeg with libx264. Run the commands from this directory. The [final archive](cameras.tar.xz) and [first archive](first/cameras.tar.xz) contain the camera images, actions and organizer records. The last comparison reproduces the failed 15% test and returns exit code 1.

```sh
tar -xf cameras.tar.xz
python -I -B compare.py . .. "$KIT" checked.json
python -I -B film.py . ../../site/fonts reveal.mp4
tar -xf first/cameras.tar.xz -C first
python -I -B compare.py first .. "$KIT" first/checked.json
```

Follow the [previous build instructions](../board-starts/README.md#reproduce) for the parent notebook and the installed source at `SOURCE`. Set `RUNS` to the original practice runner and game directories in [play.py](play.py). To verify the recorded decisions locally, stage the same fixtures in an empty directory at `OUT`. The returned replay additionally needs Kaggle’s download as `returned/returned.ipynb`.

```sh
python -I -B build_reveal.py ../board-starts/trial/sdcp-contest.ipynb "$SOURCE" "$KIT" .. trial
python -B play.py freeze "$RUNS" .. ../board-starts/trial/sdcp-contest.ipynb trial/sdcp-contest.ipynb "$OUT"
cmp "$OUT/freeze.json" freeze.json
ln -s "$OUT/kits" kits
ln -s ../kits first/kits
python -I -B footer.py trial .. . checked-footer.json
python -I -B replay.py . .. rebuilt.json --local
python -I -B replay.py . .. returned-replay.json
```

To run fresh browser games, use `play` in place of `freeze` with the same arguments after staging. The [registered comparison](https://github.com/lucronn/sdcp/issues/372) gives the thresholds.
