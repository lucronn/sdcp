# The player gets its first move back sooner

The old notebook knew it was playing tic-tac-toe and still loaded code for 13 other modules. The revised notebook finishes choosing a game reader as soon as one matches the organizer’s brief. It loads zero additional participant modules during that step for tic-tac-toe, one for the first-person maze and three for Frogger. A change of game still selects a fresh reader. [Source change](reader.patch) · [Modules loaded on each opening](imports.json) · [Game handoff tests](test_dispatch.py)

On two independent Ubuntu machines, the organizer received the first Frogger reply in **107.4 and 138.8 ms** from the previous release and **57.4 and 71.7 ms** from the revision. The workers ran the players in opposite orders. Both saw the same opening pictures and chose the same first move. The median fell **47.5%**, clearing the 20% threshold set before either pair ran. The incoming requests and receipt of the replies both count in this measurement. [16-second comparison](../../../media/practice-demos/first-matching-reader/first-reply.mp4) · [Registered comparison](registration.md) · [Ubuntu worker logs](https://github.com/lucronn/sdcp/actions/runs/51597380513)

| April river, 90 seconds per game | Earlier first reply | Revised first reply | Decision at 0.40 seconds |
| --- | ---: | ---: | --- |
| Earlier player ran first | 107.353 ms | 57.420 ms | Both received it |
| Revised player ran first | 138.756 ms | 71.747 ms | Only the revision received it |

The revision received all **449 decisions** on both machines. All **897 shared inputs** and all **3,588 shared camera pictures** matched. All four games ended the 90 seconds with the same three of five frogs home. Each final input was sent at the last decision and had no following receipt. [Individual pictures, receipts and timings](ubuntu-live.json) · [Four original camera downloads and digests](cameras.json)

## Time inside the player

Six fresh processes per notebook and game received each recorded opening on each host. The table gives median CPU time for the first normal SDK decision. Every pair returned the same first eight controls. On the maze, the earlier recorded player had a different policy and matched only the first of the eight. A separate live maze verified 74 identical decisions from the two notebooks being compared here. [Mac samples](mac-cpu.json) · [Ubuntu samples](ubuntu-cpu.json) · [Live maze comparison](mac-live-maze.json) · [Original openings](https://github.com/lucronn/sdcp/releases/download/first-matching-reader/three-game-openings.tar.zst)

| Game | Mac earlier → revised | Ubuntu earlier → revised |
| --- | ---: | ---: |
| Frogger | 51.0 → 24.9 ms | 101.5 → 54.4 ms |
| Tic-tac-toe | 53.8 → 13.3 ms | 106.2 → 31.3 ms |
| First-person maze | 48.0 → 13.7 ms | 93.8 → 33.1 ms |

The original and revised notebooks each contain 26 cells. Only the agent cell changed. The published source rebuilt the exact candidate notebook using 102 verified SDK files. The installed release passed 792 tests and the development workspace passed 806. [Notebook digests](builds.json) · [Verified public install](public-install.json) · [Source and notebook download](https://github.com/lucronn/sdcp/releases/tag/first-matching-reader)

## Contest selection

This is now the selected practice notebook. The independent four-game runs on each host matched all **596 camera hashes, 596 controls and all four visible scores** between players. Each game drew 600 frames. The Linux release and revision passed 790 and 792 installed tests. The revision ran both Ubuntu save layouts and a private offline CPU save on Kaggle, all with the six compiled helpers. Kaggle’s ordinary save produced the expected placeholder row. [Mac circuits](mac-stock-independent.json) · [Ubuntu circuits and saves](ubuntu-stock.json) · [Mac originals](https://github.com/lucronn/sdcp/releases/download/first-matching-reader/mac-stock-receipts.tar.gz) · [Ubuntu originals](https://github.com/lucronn/sdcp/releases/download/first-matching-reader/ubuntu-stock-receipts.tar.zst) · [Kaggle receipt](kaggle-save.json) · [Selection](selection.json)

To repeat the audit, download the four archives in the manifest. For each run order, restore both cameras to one directory using the existing [camera unpacker](../../unfamiliar-paddle/camera-storage/pack.py). The [receipt archive](https://github.com/lucronn/sdcp/releases/download/first-matching-reader/mac-stock-receipts.tar.gz) includes both small `river/{ab,ba}/routing/runner.json` files. Copy each to its matching run directory. Run `python3 audit_opening.py path/to/root`, with the two run directories named `ab` and `ba`. The [timing driver](openings.py) repeats the same three openings in alternating order.
