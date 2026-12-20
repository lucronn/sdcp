# Two fresh tile puzzles in 26 clicks

The diagram reader later qualified on the current contest notebook on Mac and Linux. It finished another fresh random board in 15 physical clicks. [Follow-up run and release decision](current-player/)

In Simon Tatham’s *Flip*, each tile has a small diagram showing which neighbors a click will flip. The goal is to light all 25 tiles. On two previously unplayed boards, the player that learned each tile by clicking needed **65 clicks**. The player that read the diagrams needed **26**. In the eleven-second replay, both start on the same random board. The counters advance when the VM records each physical button release. [Watch the side-by-side at 2× speed](same-board.mp4)

| Board | Learns by clicking | Reads the diagrams |
| --- | ---: | ---: |
| Fresh board with a fixed pattern | 28 | 14 |
| Fresh board with a random pattern | 37 | 12 |

The diagram player also finished the two earlier problem boards in **10 and 15 clicks**. All four move counts matched the game's own finish message. Across those four games, the player made **39 predictions** using a calibrated diagram for a tile it had never clicked on that board. Each matched the next board observed before another input, or the final board if the game ended. The archive keeps all seven first attempts and 399 recorded observations. [Board assignments registered before play](https://github.com/lucronn/sdcp/issues/37#issuecomment-7894414521) · [Physical clicks and picture comparisons](external.json) · [Independent reads of the move counters](status-readings.json)

## Why the last click mattered

In an earlier recording, click ten solved the puzzle. During the finish animation only nine squares appeared lit, so the previous diagram reader clicked again. Replaying the original pictures gives the same first ten clicks. On the picture **0.996 seconds later**, the revised player waits. On a fresh live comparison both diagram readers finished in ten clicks. The larger savings above compare reading a diagram with learning its effect by clicking. [Original recording](../repeat-fixed/) · [First differing action and recovery tests](archived.json)

![Original board before the winning click, the nine-lit-square finish flash, and the game’s own move counter](finish-frame.png)

After the game acknowledges a click predicted to light the last tile, the player keeps watching the board for up to 2.5 seconds. In a separate test that deliberately kept showing the wrong board, it resumed at the first eligible observation after that window, 2.796 seconds after the click. The rejected-click test resumed in 0.6 seconds. [Replay the exact observations](replay_finish.py) · [Player source](tile_toggle.py)

## Contest compatibility

The registered comparison runs both notebooks through the same four organizer games for 30 game seconds each on Mac and the x86 Linux VPS. The 149 scheduled replies per game give each notebook 596 chances per host. Performance below is read from the game pictures. [Frozen notebooks and run order](protocol.json) · [Qualification](qualification.json) · [Active notebook on each host](selection.json)

| Host and player | Replies | Off Line points | Blarglike points | Cavebots battle HUD | Asteroid Capitalist cash |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac, installed | 596/596 | 169 | 20 | ≥29.0 s | $540 |
| Mac, diagram reader | 596/596 | 169 | 20 | ≥29.0 s | $540 |
| Linux, installed | 595/596 | 169 | 20 | ≥29.0 s | $550 |
| Linux, diagram reader | 596/596 | 169 | 20 | ≥29.0 s | $550 |

**The installed player stays in place on both hosts.** Selection required every reply in all four runs. The installed player missed frame 516 in the Linux maze. The preceding reply took 187.4 ms end to end, with 173.0 ms inside the player and 65.1 ms on its decision thread's CPU. The first attempts remain the comparison of record. [Installed player's original Linux run](linux-selected/) · [Diagram reader's original Linux run](linux-guarded/) · [Open issue](https://github.com/lucronn/sdcp/issues/37)

Both source builds reproduced the same candidate notebook, and 390 tests passed on each host with the organizer SDK on the Python path. The initial test commands omitted that path and had 22 import errors. Correcting the test environment required no change to the player or rerun of a game. [Build fingerprints](builds.json) · [Mac test output](mac-suite.txt) · [Linux test output](linux-suite.txt) · [Frozen candidate](candidate.ipynb)

## Reproduce the measurements

From this directory, use Python 3.11 or newer with Pillow, NumPy, Polars and English Tesseract. These commands rebuild the player, replay the original board pictures, read the game counters, check the organizer’s result files and compare the installed notebook hashes.

```sh
books=$(mktemp -d)
python build.py "$books"
cmp "$books/guarded.ipynb" candidate.ipynb
PYTHONPATH=.. python -m unittest discover -s . -p test_finish.py
python replay_finish.py
python check_external.py --read-counters
python check_external.py
python qualification.py
python check_selection.py
```
