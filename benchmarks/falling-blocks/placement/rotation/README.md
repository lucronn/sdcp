# Waiting for a falling block to rotate

On the December 24 board, waiting one turn for a rotation to appear raised the row count from **17 to 32**. The previous player lost at 8:16.2. The revised player was still placing pieces at ten minutes. Both answered all 2,999 turns. The 31-second replay shows their first different move and both complete games in time lapse. [Watch the comparison](rotation-replay.mp4) · [Registered test](https://github.com/lucronn/sdcp/issues/50)

The earlier recording shows the problem at 6:50.60. The player asked a horizontal bar to rotate. The game acknowledged the press, but the next picture still showed the bar horizontal, one cell lower. The player pressed Rotate again. The first press turned the bar vertical at 6:50.85. The second turned it straight back at 6:51.05. [Original pictures and controls](../endurance/trial-long.tar.xz) · [Revised run](repeat-rotation.tar.xz)

The candidate gives an acknowledged rotation one more decision to appear when the pile, orientation and column still match. If the shape turns, the player can move it immediately. A failed receipt allows an immediate retry. The wait expires after one decision. [Controller change](rotation.patch) · [Tests on the original pictures](test_rotation.py)

The falling-block comparison uses the earlier experimental placement notebook (`2e65c094`). The contest notebook installed at the start of the study was `70d7e798`. [Previous qualification](../qualification.json)

## Both ten-minute boards

| Practice board | Previous player | Wait for rotation | First time the revised player reached 20 rows |
| --- | --- | --- | --- |
| Repeat seed | 17 rows, lost at 8:16.2 | 32 rows, still playing at 10:00 | 5:40.25 |
| Fresh seed | 16 rows, lost at 8:16.2 | 34 rows, still playing at 10:00 | 5:28.05 |

The previous player asked for another rotation eight times on the first board and 14 times on the second while the pictured piece still had the same orientation. The revised player did that zero times on both boards. It placed 101 and 99 pieces, respectively. Each of the four runs answered every scheduled turn. [Check the four runs](results.json) · [Earlier player on the fresh board](fresh-previous.tar.xz) · [Revised player on the fresh board](fresh-rotation.tar.xz)

![Rows cleared over ten minutes and four original pictures of the bar. Crosses mark the first game-over pictures.](rows-and-rotation.png)

## Four public games on Mac and Linux

Each game ran for 30 seconds with the same seed and order as the installed notebook's control run. On Mac, all 596 pictures and all 596 moves matched. On the VPS, the candidate answered 594 of 596 turns, up from 591. It matched the control's 169 racing points, 20 maze points, 550 flight dollars and two cave buildings. Its longest pictured battle lasted 25.6 seconds, up from 19.4. Every registered measure held on the first runs. [Four-game comparison](ordinary.json) · [Qualification checks](qualification.json) · [Mac recording](mac-trial.tar.xz) · [Linux recording](linux-trial.tar.xz)

The staged source passed 361 tests on Mac and 350 on Linux. Use `build.py` to reproduce the notebook and `qualify.py` to check the four-game results and registry receipts. [Mac test result](mac-suite.txt) · [Linux test result](linux-suite.txt)

I installed notebook `f19c42c1` on both hosts and launched a fresh six-second maze from each active registry link. Both served the qualified notebook and scored one point. Mac answered 29 of 29 turns and Linux answered 27. The Mac project rebuild and the Linux qualified-source rebuild both reproduced the selected file byte for byte. [Active notebooks and fresh maze results](selection.json) · [Original registry receipts and games](selected/)

## Official public race

The same notebook finished all 600 seconds of Off Line on the VPS through the stock public gateway. It answered 2,985 of 2,999 turns. Fourteen went unanswered. The browser recorded zero restarts, the participant recorded zero callback errors, and the organizer supplied no raw score. Both contest save layouts produced their expected placeholder files. [Race and save results](stock-race.json) · [Original organizer output](stock-race/gateway/) · [Independent check](stock_race.py)

## Reproduce the games

Use a source checkout that rebuilds the selected contest notebook starting with `70d7e798` and an empty working directory. The builder first reproduces the previous placement notebook and then changes one module cell. Mac and Linux produced identical notebooks. December 24 and 25 are practice-clock settings used to select two seeds. The boards run Steven Lambert's public falling-block game through the organizer's Python code and public input interface. [Notebook identities](identity.json) · [Linux build and six gate receipts](linux-build.json) · [Game asset identity and source](../../source.json)

```sh
mkdir work
python build.py "$PROJECT" work
python kit.py repeat work/repeat-kit --from-organizer "$OFFICIAL" --asset "$BOARD_HTML"
python kit.py fresh work/fresh-kit --from-organizer "$OFFICIAL" --asset "$BOARD_HTML"
python ../../../unfamiliar-paddle/play.py "$PROJECT" work/repeat-kit work/rotation.ipynb work/repeat-rotation field_f --minutes 10 --day 2026-12-24
python ../../../unfamiliar-paddle/play.py "$PROJECT" work/fresh-kit work/placement.ipynb work/fresh-previous field_turns --minutes 10 --day 2026-12-25
python ../../../unfamiliar-paddle/play.py "$PROJECT" work/fresh-kit work/rotation.ipynb work/fresh-rotation field_turns --minutes 10 --day 2026-12-25
for game in repeat-rotation fresh-previous fresh-rotation; do
    python ../../../unfamiliar-paddle/pack.py "work/$game" "work/$game.tar.xz"
done
```

Run `python check.py` with NumPy, Polars and Pillow to verify the controls and the board pictures in the archived games. Its first-difference report checks all four pictures delivered at each decision, then compares the two issued actions. It counts a rotation only where a connected four-cell piece can be distinguished from the settled pile. Run `python figure.py` with Matplotlib to redraw the comparison or `python film.py` with FFmpeg to render the replay.
