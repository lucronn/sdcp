# The maze player on native Ubuntu

On the first Ubuntu maze, the revised notebook reached the exact same 42-point picture **0.8 seconds sooner**. Both scored **390** on the new board. Selecting the trial required one win, so I kept the Fifteen notebook as the default. [Watch both boards](https://lucronn.github.io/sdcp/#replay-161ba1d4d3ea2006)

Each notebook had two game minutes on the stock renderer. The revised player went second on October 18 and first on October 19. The dates identify the organizer's daily layouts. The table uses the highest score visible across attempts. [Registered conditions](registration.md) · [Ubuntu practice jobs](https://github.com/lucronn/sdcp/actions/runs/51916117999)

| Daily board | Selected best | Revised best | Decisions out of 599, selected / revised | Common target score | First reached, selected / revised |
| --- | ---: | ---: | --- | ---: | --- |
| 2033-10-18 | 42 | 42 | 599 / 599 | 42 | 104.6 s / 103.8 s |
| 2033-10-19 | 390 | 390 | 599 / 599 | 390 | 118.4 s / 118.8 s |

The revised player entered floor 14 **1.2 seconds ahead**. One step from the exit, it went left twice and right twice. It came back with the same 25 nutrients and four fewer battery points. The selected player went straight out. The four extra moves took 1.6 game seconds. Both notebooks eventually reached 390. [The five pictured inputs](floor-detour.json) · [Watch the detour](https://lucronn.github.io/sdcp/#replay-161ba1d4d3ea2006?t=36.2)

Why turn away from the exit? I replayed the same picture and changed only the time left. With 3.2 seconds, both notebooks took the exit. With 4.4 seconds, both took a step toward the flower. The revised player arrived early enough to talk itself into the detour. [Selected notebook replay](parent-clock.json) · [Revised notebook replay](trial-clock.json) · [Clock check](clock_probe.py)

At 12.4 seconds on the first board, the notebooks saw identical pixels. The selected notebook waited one turn. The revised player pressed Up. An independent replay reproduced 2,396 recorded decisions from the original JPEGs and input receipts. Kaggle ran the notebook privately on CPU with internet disabled. All 27 cells matched and all 6 native helpers compiled. The saved Parquet contained the expected placeholder. [Per-game measurements](qualification.json) · [Private save](hosted.json)

The original October 19 audit expected two settled maze pictures before the first move. The maze was still drawing when both notebooks pressed Down. I replayed the original JPEGs on Ubuntu. The untouched opening sequence matched through frame 64, and the next picture showed the acknowledged one-square move on the same dated board. Both runs kept their original scores, clocks and input records. [First audit logs](oct19-first-audit.txt) · [Rechecked opening](oct19-recheck.json) · [Native replay job](https://github.com/lucronn/sdcp/actions/runs/51917495788)

| Four-game roster | Other three games, identical actions | Other three games, identical JPEGs | Maze scores, selected / revised | Maze actions matched | Maze JPEGs matched |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac | 447/447 | 447/447 | 20 / 20 | 88/149 | 46/149 |
| Ubuntu | 447/447 | 447/447 | 20 / 20 | 88/149 | 46/149 |

In 32 recorded episodes the same running notebook matched a fresh instance on 6,418/6,418 replies forward and 6,418/6,418 in reverse. The installed suite passed 932 tests on each host. The flat and nested Ubuntu save layouts both produced the expected file. [Mac records](mac-stock.json) · [Ubuntu records](ubuntu-stock.json) · [Episode rehearsal](https://github.com/lucronn/sdcp/actions/runs/51916156290)

The [GitHub replay workflow](https://github.com/lucronn/sdcp/actions/workflows/replay-native-maze-opening.yml) restores the original cameras directly from public releases and checks them on Ubuntu. To run it locally, download the two notebook releases and the native evidence release into three directories. Run `python qualify.py SELECTED_DIR TRIAL_DIR EVIDENCE_DIR --kit ORGANIZER_KIT` with the practice environment to recompute the selection from the archives. The archive includes every decision JPEG compressed without loss, both score histories, inputs and the organizer rows. [Selected baseline](https://github.com/lucronn/sdcp/releases/tag/whole-line-fifteen) · [Maze notebook](https://github.com/lucronn/sdcp/releases/tag/maze-pictured-landings) · [Native recordings and receipts](https://github.com/lucronn/sdcp/releases/tag/maze-native-qualification) · [File digests](archives.json) · [Issue 256](https://github.com/lucronn/sdcp/issues/256)
