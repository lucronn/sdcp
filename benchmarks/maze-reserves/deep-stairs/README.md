# Reading low stairs in one pass

At 39.8 seconds the player saw a wall where the stairs should be. It checked the original picture and found the stairs. In the eight-second stretch that starts there my old reader made **30 extra checks** for that one square. The new one made **one**. [Watch the 19-second comparison](../../../media/practice-demos/maze-deep-stairs/one-pass.mp4) · [Original frames and check counts](film.json)

## Why the larger picture won

The player usually reads the counters at full resolution and the maze at half size. If it loses sight of the stairs, it can reopen the JPEG and check just that square. The decoder starts from the top, so reaching a square near the bottom twice gets expensive.

After the first successful check in the lower half, the new reader uses one full pass on each changed picture. It reads the exit, floor and counters again. When the floor or exit changes, the evidence disappears or the charge runs out, it drops the preference. The counter reader also groups the digits in one pass over the strip. The measurements cover both changes together. [Stair logic](stairs.patch) · [Counter logic](ink.patch) · [Earlier counter trial](../../maze-control-clock/scoreboard-columns/selection.json)

On November 16 the player made **122 → 4** extra checks in the lower half and 55 in the upper half with either version. The 118 turns that switched took a median **5.72 → 4.53 ms** on Mac and **7.09 → 5.78 ms** on Ubuntu, pooling four runs per version. The full reads produced **27% more decoded RGB data** locally, from 1.47 to 1.87 GB across the game. Both versions received the same compressed pictures.

## Three recordings

I replayed the [selected notebook](../../ring-stacking/brief/selection.json) and the [trial](package.json) in alternating order in new processes. The timer covers CPU time inside the player's decision function. The table gives the median of the run totals and the median of the individual runs’ 95th percentiles. I counted reads in a separate run. [Protocol frozen before timing](protocol.md) · [All measurements](results.json) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/52088240780)

| Board | Host | Pairs | Total CPU, before → after | Saved | 95th percentile per turn |
| --- | --- | ---: | ---: | ---: | ---: |
| Nov 12 | Mac | 2 | 3.258 → 3.030 s | 7.0% | 5.95 → 4.84 ms |
| Nov 12 | Ubuntu | 2 | 5.221 → 4.976 s | 4.7% | 8.50 → 8.47 ms |
| Nov 16 | Mac | 4 | 3.923 → 3.675 s | 6.3% | 6.16 → 5.72 ms |
| Nov 16 | Ubuntu | 4 | 4.898 → 4.542 s | 7.3% | 7.43 → 6.62 ms |
| Nov 17 | Mac | 2 | 4.295 → 4.001 s | 6.9% | 6.61 → 5.83 ms |
| Nov 17 | Ubuntu | 2 | 6.421 → 6.045 s | 5.8% | 9.01 → 8.80 ms |

All **3,397 turns** matched the recorded commands on both hosts, including their arguments. Raw board cells, counters, terrain and corrections matched between builds across all pairs. The three pictured peaks were 192, 468 and 910. Both hosts met the 4% CPU target and reduced the 95th percentile on November 16. Both also used less CPU on each control.

## Four fresh games

Each notebook played one 30-second game per host on the same practice seed. All four games completed 149 decisions, with 148 previous-action receipts each. Within each pair, all 149 picture hashes and commands matched. Each had 132 visible boards and sets of counters. All four reached floor 3 and **18 points on screen** at 28.8 seconds. The organizer returned a score row of 0 for each timed practice game.

| Host | Median live reply | 95th percentile | Same execution frame |
| --- | ---: | ---: | ---: |
| Mac | 7.53 → 7.39 ms | 13.85 → 14.76 ms | 148 / 148 |
| Ubuntu | 14.66 → 14.29 ms | 22.95 → 22.35 ms | 106 / 148 |

The Mac's 95th percentile rose by 0.91 ms. On Ubuntu, 15 actions ran one frame earlier and 27 ran one frame later. The replay speedup measures decision CPU. These short games showed mixed results for live reply time and identical scores. I integrated the reader in development. The selected practice notebook is [ring-setup-instructions](../../ring-stacking/brief/).

## Check the results

The installed trial passed 1,036 tests. I verified the counter threshold for all 16,777,216 RGB values and checked 6,685 glyphs on 512 seeded panels plus the alternating-column boundary case. [Pixel comparison](verify_ink.py) · [Fallback tests](test_counter_ink.py) · [Exit tests](test_deep_stairs.py)

Download the two evidence archives to this folder and check their [SHA-256 hashes](archives.json). They include per-turn times, compressed scene records, decoder counts, the fresh ledgers and peak pictures, and the installed test result. The test logs use relative source paths. [Trial notebook, source and both archives](https://github.com/lucronn/sdcp/releases/tag/maze-deep-stairs)

```sh
mkdir mac ubuntu
tar -xzf mac-maze-evidence.tar.gz -C mac
tar -xzf ubuntu-maze-evidence.tar.gz -C ubuntu
python3 -B audit_results.py mac ubuntu > checked.json
diff -u results.json checked.json
```

To rerun the games, use the [workflow environment](../../../.github/workflows/compare-deep-maze-stairs.yml). Run `python -B compare.py nov16-run nov16` for the main recording and substitute `nov12` or `nov17` with a new output folder for each control. Run `python -B fresh.py live-run` for the matched live pair. The replay script fetches the [original recordings](../visible-charge/last-point/reduced-camera/) and [rebuilds the trial](build_trial.py). To render the clip from that main replay, run `python -B film.py nov16-run/camera-nov16 nov16-run/evidence nov16-run/trial/installed nov16-run/base/kit one-pass.mp4` with FFmpeg available.
