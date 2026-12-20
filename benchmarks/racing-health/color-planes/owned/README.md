# Faster racing decisions on Mac and Linux

The racer uses seven masks to locate the car, road stripe, obstacles and pickups. The first native reader gave each mask a view into one large allocation. That sped up classification and slowed down the complete Linux player. Giving each mask its own bytes fixed the regression on a separate recorded race. The input pictures, color rules and steering code are the same. [First trial](../) · [Storage change](ownership.patch) · [Registered qualification](https://github.com/lucronn/sdcp/issues/62)

![Five paired passes show lower decision CPU on Mac and the Linux VM](decision-cpu.png)

| Held-out race, 449 decisions per pass | Installed player | Independent mask buffers | CPU saved |
| --- | ---: | ---: | ---: |
| Mac | 437 ms | 383 ms | 12.5% |
| Linux VM | 1,426 ms | 927 ms | 35.0% |

The table shows median CPU time for a complete replay pass, including picture reading, planning and action selection. Each process received the original organizer packets in order. The players alternated who went first on each decision for five passes. Both Linux processes ran on one virtual CPU. On each host the 3,143 sampled masks matched byte for byte, and each player reproduced every recorded request. The exhaustive check also covered all 16,777,216 RGB values. [Mac samples](mac-paired.json) · [Linux samples](linux-paired.json) · [Held-out recordings](../../next-refill/races.tar.xz)

## Fresh races

| 45-second organizer race | Displayed points, installed / trial | Median live reply, installed / trial |
| --- | ---: | ---: |
| Mac | 261 / 261 | 4.33 / 4.06 ms |
| Linux VM | 261 / 261 | 9.95 / 11.04 ms |

Every race returned all 224 scheduled decisions with zero refusals, drops or agent errors. The organizer returned a null practice score. The visible points come from the recorded game pictures. Linux used less CPU on the timed replay and took longer to return a live reply in this race. The live measurement also covers the organizer relay. [Original race packets and outcomes](races.tar.xz)

## Installed on both hosts

Each notebook played 30 seconds of all four public games on each machine. The 596 commands per host matched in order, and the measured outcomes tied within each pair. Off Line finished at 169 points, Blarglike at 20, and Cavebots built two buildings with 29 seconds of observed battle. Asteroid Capitalist ended at $540 on Mac and $550 on Linux for both players. All 382 project tests passed per host. The first Mac four-game harness lacked three recording modules. I kept its failure record and ran both notebooks through the complete practice project. [Qualification](qualification.json) · [Harness record](harness-record.json) · [Mac circuit](mac-circuit-candidate.tar.xz) · [Linux circuit](linux-circuit-candidate.tar.xz)

The selected notebook is `97be6f3bae`. Both active links served it in a new six-second organizer race. Each returned all 29 requested decisions. [Mac and Linux installation check](selection.json) · [Frozen notebook](candidate.ipynb)

## Reproduce

Use Python 3.12+, a C compiler, NumPy, Pillow and Polars. The first command rebuilds both notebooks and checks the timing journals, score pictures and four-game outcomes. Supplying `--sdk /path/to/organizer/dataset` also replays the recorded actions.

```sh
python verify_owned.py > /tmp/owned-racing-qualification.json
diff -u qualification.json /tmp/owned-racing-qualification.json
python check_selection.py
```
