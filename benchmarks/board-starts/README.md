# Press Space to start

I added a start screen to four offline practice games. The player already knew how to play all four. It got through zero start screens.

The previous version picked a specialist as soon as it read the controls. Each specialist looked for its board, saw a title and waited for someone to press the key. I moved that check ahead of the first move. [Watch the openings](../../media/practice-demos/board-starts/starts.mp4) · [Code change](start.patch)

## What counts as a start

The player takes the key from the organizer’s written instructions. It looks for one clear instruction naming Space or Enter, four consecutive identical pictures with some contrast, and no board or input already in progress. It presses once. The next response must confirm that keypress, and the board has to appear before the specialist gets a turn. A board that’s already visible goes straight to its player.

I tried both keys with all four specialists. In eight still-screen tests, the previous notebook waited through all 1,192 decisions. Each revised player sent the key once. I also checked moving and missing pictures, conflicting instructions, held inputs, bad acknowledgements, delayed boards, new episodes and the first move on a board that was already visible. [Previous](parent.json) · [Revised](trial.json) · [Test code](proof.py)

## What happened in the browser

I gave each pair the same game bytes, start prompt, instructions, seed, viewport and clock. I alternated which version went first. The previous player waited on the title for all 496 decisions. The revised player started all four on the first decision, 0.2 seconds into the game.

| Game | Clock | Required | Revised player |
| --- | --- | --- | --- |
| Sokoban | 20 s | Park every crate | 7 of 7 parked in 34 moves, 7.4 s |
| Four in a row | 20 s | 4 legal drops | Won on drop 8 at 3.75 s |
| Minesweeper | 20 s | 1 safe reveal | 32 safe clicks opened 68 squares, unfinished |
| Reversi | 40 s | 10 legal moves that flipped a disc | 31 moves, won 43–21 at 24.5 s |

I checked 992 decisions, 3,968 camera pictures and 984 acknowledgements. Each counted move needed a matching change on screen. The practice gateway has no scoring rule for these games. The counts in the table come from the pictures. The video cuts at the last shared picture, 19.8 seconds in. Reversi finished 4.7 seconds later. [Setup](freeze.json) · [Eight records](comparison.json) · [Clocks and actions](compare.py) · [Crates and mines](outcomes.py) · [Disc games](discs.py)

## Two failed setups

I first put the games in frames behind a title. The organizer reported 33 input timeouts across two games. Reversi reached its opening position and stopped there. I kept those eight runs and repeated all four pairs with a removable prompt on the game's own page. [First setup](framed-freeze.json) · [Eight pilot records](framed.json)

That cleared the input timeouts. In four in a row I still saw one red disc and no reply. I had picked a copy that relied on an external script. I ran both players again using the previously verified offline copy, which serves the same jQuery file locally. I checked that only the four-in-a-row assets and kit changed across the four cases. I kept the other three pairs and both player files. [Second setup](direct-freeze.json) · [One-drop game](columns.json) · [Offline dependency check](../four-in-a-row/README.md)

## Qualification

The rebuilt notebook passed 1,112 tests. The public starter games matched on all 596 decisions and decision-time pictures. Kaggle received 1,023,355 bytes for a private CPU run with networking off. I checked all 36 source cells and eight compiled helpers. The downloaded notebook reproduced all 496 revised decisions. The leaderboard score comes from a separate ranked run. [Build](build.json) · [Test results](selection.json) · [Starter games](stock-comparison.json) · [Private run](hosted.json) · [Downloaded player](download.json)

## Reproduce

Run these commands in this directory with Python 3.12, Pillow and FFmpeg with libx264. The [camera archive](cameras.tar.xz) includes all eight recorded runs, action logs, the JPEGs the player received and the license notices. For the independent comparison, install the practice dependencies including Polars and set `KIT` to the organizer's GGA 1.3 kit.

```sh
tar -xf cameras.tar.xz
python -B film_starts.py . ../../site/fonts starts.mp4
python -I -B compare.py . .. "$KIT" checked.json
```

For the player, follow the [previous build](../early-flight/README.md#reproduce). Use its installed source directory for `SOURCE`. Recreating the live test also needs the practice runner and offline assets in the directories listed by [play.py](play.py) under `RUNS`. Use an empty `OUT` directory for a new recording.

```sh
python -I -B build_start.py ../early-flight/trial/sdcp-contest.ipynb "$SOURCE" "$KIT" .. trial
python -B play.py freeze "$RUNS" .. ../early-flight/trial/sdcp-contest.ipynb trial/sdcp-contest.ipynb "$OUT"
python -B play.py play "$RUNS" .. ../early-flight/trial/sdcp-contest.ipynb trial/sdcp-contest.ipynb "$OUT"
```

To replay the published camera requests, use the extracted `pairs` directory and the matching frozen kits. The private replay additionally needs Kaggle's downloaded notebook at `returned/returned.ipynb`.

```sh
cmp "$OUT/freeze.json" freeze.json
ln -s "$OUT/kits" kits
python -I -B replay.py . .. rebuilt.json --local
python -I -B replay.py . .. returned-replay.json
```

[Issue 371](https://github.com/lucronn/sdcp/issues/371)
