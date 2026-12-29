# The 114-game replay

I tried both downloads on every earlier set I had. Revision 24 scored **716 of 912** across 114 familiar practice games. Revision 19 scored **696**. The difference came from four games. The other 110 tied.

[Registered comparison](https://github.com/lucronn/sdcp/issues/399#issuecomment-8198800099) · [All 342 scores and links to their evidence](summary.json) · [Build and camera hashes](registration.json)

| Player | Points | Games with points | Games at the cap |
|---|---:|---:|---:|
| [Ranked build #389](../../first-moves/) | 16 | 7 | 1 |
| [Revision 19](../caption/) | 696 | 109 | 67 |
| [Revision 24](../contrast-checks/) | 716 | 111 | 71 |

Each version had 30 seconds a game. A separate judge checks that the game accepted a move and the corresponding result appeared on screen. Starting a game earns zero. Each additional point needs its own action. The judge stops counting at eight. For example, the disc test counts legal placements. It can give a losing player eight points.

## Where the twenty points came from

| Game | Revision 19 | Revision 24 |
|---|---:|---:|
| [Parcel Pop](games/pairing/drag/result.json) | 0 | 8 |
| [Drift Buoys](games/pairing/aim/result.json) | 0 | 8 |
| [Kiln Row](games/resolve/columns/result.json) | 6 | 8 |
| [Orchard Four](games/pairing/columns/result.json) | 6 | 8 |

Revision 24 cleared all three targets. It gained 20 points, scored in two more games and lost zero individual comparisons against revision 19. Against #389 it scored higher in 107 games and tied seven.

| 19 games per row | #389 | Revision 19 | Revision 24 |
|---|---:|---:|---:|
| Running | 2 | 125 | 125 |
| Dragging | 0 | 139 | 147 |
| Aiming | 0 | 144 | 152 |
| Four in a row | 8 | 110 | 114 |
| Placing discs | 2 | 147 | 147 |
| Minefields | 4 | 31 | 31 |

Both downloads still got zero on [Kiln Four](games/followup/columns/result.json), [Sonar Shelf](games/crossed/field/result.json) and [Frostbound](games/meaning/runner/result.json). Older builds had already scored a point on [Sonar Shelf](../crossed/rematch/results.json) and all eight on [Frostbound](../meaning/rematch/results.json). I followed the [missed jump](../jump-label/) back to the first different decision.

## What I checked

I used the first registered rematch of each set. All 114 game files have distinct hashes. The same games had been used during development. The [independent first-attempt test](https://github.com/lucronn/sdcp/issues/399) is still open.

1. Kaggle finished a private CPU save of [revision 19](r19-hosted.json) and [revision 24](r24-hosted.json) with internet disabled. I checked all 36 cells, 34 modules, eight compiled helper names and the placeholder output. The newer download also repeated [447 puzzle actions](download.json). The [submission rehearsal](rehearsal.json) built the request locally. This comparison used zero ranked entries.
2. I restored the original SDK requests and gave each downloaded player the same 640 × 400 pictures and allowed controls. A replay counts only when all 149 decisions match, including the parameters. I stopped at the first difference and tried another registered camera. If none matched, I ran a new game from the beginning and checked its complete replay.
3. I regraded the pictures and receipts for each credited camera, including #389. Each has 596 images at 20 Hz and 148 acknowledgments. Every pair shares identical pictures up to the first different response. The [controls](tests.json) caught a changed decision at either end of the run, an altered request and a damaged image.
4. Each downloaded build reproduced 16,986 decisions. I discarded 108 partial matches before scoring. The longest reply in the 34 new live games took **126.225 ms**. The slowest replay responses were 135.231 ms and 100.380 ms. All were under 200 ms. Live timings come from the original recorded game. The extra replays measure the current player independently.

## Storage

Of the 228 runs for the two downloaded players, **194** could reuse a complete camera. For the 34 new runs I measured two compressed versions. Complete copies took 49,845,312 bytes. Keeping the six records per game and the 2,462 missing images took **19,418,200 bytes**, a 61% saving. The other 4,039 image references resolve to exact bytes in the original archives. These numbers cover the new camera archives only. [Storage and restore code](recordings.py)

## Reproduce the results

Use Python 3.12 and Git in this folder. This first command checks the score table, the recorded matches and the archive hashes.

```sh
python -I -B scores.py ../.. . | cmp summary.json -
```

For the full check use the [practice environment](../README.md#rebuild-and-replay). Set `RUNS` to the original practice runs folder, `RANKED` to the #389 notebook and `PARENT` to the #397 notebook. Pick a new working directory for `OUT`. The commands rebuild both releases, reproduce the JSON bytes Kaggle returned and check every camera with the two running SDK servers. The verifier compares every replay field apart from elapsed time on the current computer.

```sh
(
set -e
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
mkdir -p "${OUT:?Choose a new OUT folder}"
python -I -B ../caption/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r19"
python -I -B ../contrast-checks/build.py "$PARENT" "$SOURCE" "$KIT" ../.. "$OUT/r24"
cmp ../caption/build.json "$OUT/r19/build.json"
cmp ../contrast-checks/build.json "$OUT/r24/build.json"
R19="$OUT/r19/sdcp-contest.ipynb"
R24="$OUT/r24/sdcp-contest.ipynb"
python -I -B register.py ../.. "$KIT" "$SOURCE" "$RANKED" "$R19" "$R24" > "$OUT/registration.json"
cmp registration.json "$OUT/registration.json"
python -I -B test_tour.py ../.. "$KIT" "$SOURCE" "$R19" "$R24" registration.json . > "$OUT/tests.json"
cmp tests.json "$OUT/tests.json"
python -I -B tour.py verify ../.. "$KIT" "$SOURCE" "$R19" "$R24" registration.json .
)
```

To inspect a single case, add `--sets meaning --games runner` to the final command. The set name identifies the archive holding that rematch. Each game's `result.json` links the three scores to their source cameras and records each attempt up to the first differing action.
