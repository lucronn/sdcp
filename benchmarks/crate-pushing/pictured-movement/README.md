# When the Down key moves you up

I reversed the arrow keys without changing the puzzle or its instructions. The game acknowledged **148 Up presses** from the released player without the character moving. The revision tried Down, saw the character move up and parked all four crates in **5.8 seconds**. It solved a different warehouse with both axes reversed in **12 seconds**. [Watch the synchronized 16-second replay](https://lucronn.github.io/sdcp/#replay-ab3e1993393e969e)

Each player got four 30-second practice games on Mac and four on Ubuntu. The released player won **1 of 4** on each machine. The revision won **4 of 4** on each. Both solved the ordinary board. The competition organizer supplies no numerical score for these adapted puzzles, so I checked the last legal push and the next two pictures of the victory screen.

| Arrows | Released, Mac | Revised, Mac | Released, Ubuntu | Revised, Ubuntu |
| --- | ---: | ---: | ---: | ---: |
| Normal arrows | 5.0 s | 5.0 s | 5.2 s | 5.0 s |
| Left and right reversed | 0/4 at 30 s | 5.4 s | 0/4 at 30 s | 5.4 s |
| Both axes reversed | 0/4 at 30 s | 5.8 s | 0/4 at 30 s | 5.8 s |
| Both reversed on board 2 | 0/4 at 30 s | 12.0 s | 0/4 at 30 s | 12.0 s |

Times are measured on the game clock at the first photographed victory frame. The referee checks the physical key, its organizer acknowledgment, the final loose crate, its target and a second victory picture. Each pair used the same seed, brief and opening JPEG on its host. The first three conditions share one initial board. The last uses a different four-crate layout. Fifteen games recorded all 149 scheduled decisions. On Ubuntu the released player missed the 0.4-second decision on the ordinary board. Its following camera history still contained those four original frames. All sixteen runs have a complete 596-frame camera and zero dropped or refused actions. [Mac measurements](mac.json) · [Ubuntu measurements](ubuntu.json) · [Eight Ubuntu game jobs](https://github.com/lucronn/sdcp/actions/runs/51883227058) · [Independent referee](compare.py)

## What changed in the player

The crate planner already knew how to solve the puzzle. It now compares the before and after boards following an acknowledged key. A legal one-cell move teaches it the direction of that physical key along that axis. If a planned move appears to do nothing twice, it can try the opposite key once. It learns from that test only if it sees an actual move. It discards feedback from a gap, a dropped input, a different room or unexpected crate movement. Both players used the original arrow-key instructions and saw only the organizer camera and receipts. The fixture changes which physical arrows the game accepts for each direction. [Movement code](movement.patch) · [Regression cases](test_pictured_directions.py) · [Registered test](registration.md)

## What the desktop watcher could verify

I replayed the first two seconds of the same Mac recordings through SDCP's guest and host desktop code, watching a 16 × 16 patch under the character. In the released run the patch stayed the same in all 41 samples. In the revised run it first changed at **0.80 seconds**. The two returned messages were **176 and 213 bytes**, with **zero image bytes**. This replay used recorded pixels and a local transport. The live contest notebooks used the organizer's supplied pictures. [Exact desktop receipts](desktop.json) · [Repeat the desktop replay](desktop.py)

## Reproduce

The source and notebook, both complete camera sets and their SHA-256 hashes are available publicly. The build begins with the selected `movement-instructions` source. It runs the full installed suite of **888 tests**. This practice result covers two warehouses and mirrored axes. This notebook subsequently passed its release checks and became the public practice download. [Release qualification](qualification/) [Notebook and cameras](https://github.com/lucronn/sdcp/releases/tag/pictured-warehouse-movement) · [Archive hashes](archives.json) · [Package identity](package.json) · [Installed tests](installed-tests.txt) · [Public comparison issue](https://github.com/lucronn/sdcp/issues/241)

With the public organizer kit and its Python 3.12 dependencies installed, rebuild from the selected release and replay the raw cameras as follows. If running new games, use a fresh output directory for each role and case.

```sh
python build.py /path/to/selected/practice-source.tar.gz /path/to/organizer /tmp/warehouse-build
python play.py /tmp/warehouse-games /path/to/organizer /tmp/warehouse-build candidate ordinary horizontal both transfer
python compare.py /path/to/extracted/paired-cameras /tmp/warehouse-results.json
```
