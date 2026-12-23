# Choosing a connected log with the faster reader

The selected notebook compares pictured motion in the two log lanes before choosing where to board. On July it got three frogs home. The download includes the notebook, reproducible source, full July scorecard and Ubuntu results. [Get the release](https://github.com/lucronn/sdcp/releases/tag/connected-river-logs) [Registered conditions](registration.md) · [Source patch and two steering tests](reader.patch) · [Notebook identities](builds.json)

The released reader reproduced all 2,999 recorded moves of the earlier full July game. The combined notebook reproduced all 2,997, 448 and 449 recorded moves on the revised July, May and August cameras. An independent build produced the same notebook bytes, passed 649 tests and repeated all 2,093 moves from seven minefields. [Per-camera replay](originals.json) · [Replay script](originals.py) · [Prior minefields](previous-boards.json) · [First live game referee](live.py)

## The faster river reader plays its own full July game

The combined notebook filled **3 of 5 bays** on its first full July practice game. The camera confirmed the landings at 33.6, 173, 229 seconds. It answered 2,991 of 2,999 decisions, missed 8 and recorded 0 action errors. A second score from the publicly downloaded game and notebook reproduced these results. [Full scorecard](https://github.com/lucronn/sdcp/blob/main/benchmarks/moving-lanes/transfer/packed-onward/first-live-july.json) · [Original game](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/full-packed-onward-july.tar.zst)

## Selecting the connected-log river player

The combined notebook is now the selected release. It filled **3 of 5 bays** on the July river. Each native Ubuntu crossing preserved all 149 controls and 596 pictures. The four stock games kept all 596 controls and pictures, both save layouts passed, and the released source rebuilt the notebook and passed 649 tests. [Download the release](https://github.com/lucronn/sdcp/releases/tag/connected-river-logs) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51173870103) · [First July game and native reports](https://github.com/lucronn/sdcp/tree/main/benchmarks/moving-lanes/transfer/packed-onward)

## Replaying ten minutes of Frogger in 75 MB

The July recording contains 11,964 distinct pictures. Keeping only the eight most recent pictures in memory cut the Mac verifier’s median peak from **818 MB to 75 MB**. It reproduced all 2,991 moves in each of four fresh processes. The median replay took 21.2 seconds before and 20.9 seconds after. A deliberately truncated JPEG failed verification. [Raw measurements and corruption check](https://github.com/lucronn/sdcp/blob/main/benchmarks/moving-lanes/transfer/defer-earlier-picture/replay-memory/mac.json) · [Full July camera](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/full-packed-onward-july.tar.zst)

On fresh Ubuntu the same verifier went from **953 MB to 140 MB**. Median replay time went from 29.7 to 29.2 seconds. The same 2,991 controls and the same damaged-picture rejection reproduced on both hosts. [Ubuntu measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/moving-lanes/transfer/defer-earlier-picture/replay-memory/ubuntu.json) · [Native verification](https://github.com/lucronn/sdcp/actions/runs/51245227741)
