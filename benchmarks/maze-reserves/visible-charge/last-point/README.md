# Saving the last charge

With one charge left, the previous contest notebook pressed left onto empty floor. The new rule pressed right for a battery. The organizer accepted both arrows, and the new player’s charge rose from 1 to 6 at 192.0 seconds. Their highest scores over four minutes were **154 and 408**. [Watch the original cameras and all four scores](https://lucronn.github.io/sdcp/#replay-5bb5759e38408fb6)

| Paired Ubuntu maze | Previous contest download | Last-charge rule | Verified redirections onto batteries |
| --- | ---: | ---: | ---: |
| 2035-11-12 · original miss | 154 | 408 | 1 |
| 2035-11-13 · previously high score | 1,392 | 1,392 | 0 |
| 2035-11-16 · fresh | 468 | 468 | 0 |
| 2035-11-17 · fresh | 910 | 910 | 0 |

The last-charge rule passed every threshold and is now the selected contest notebook. The two fresh boards tied at **468** and **910**. The broader rule had also taken batteries at higher charge. That version scored only 120 on November 13. [Earlier five-board comparison](../README.md) · [Registered conditions](registration.md) · [All current clocks, landings and criteria](results.json)

I installed the candidate from its public release into a fresh registry. The regular project practice command reproduced all **999 moves and 999 pictures** of its 192-point Mac game. Mac and Ubuntu completed 149 turns on each of the four stock games with the previous scores. Both Ubuntu save layouts loaded it. I then installed the public default into both the working project and an empty registry. The working project reproduced the same 999 moves and pictures. [Public default installation and replay](selected-entry.json) · [Candidate installation and replay](practice-entry.json) · [Mac roster](mac-stock.json) · [Ubuntu roster and save checks](ubuntu-stock.json) · [931 installed tests](ubuntu-tests.txt)

Each Ubuntu worker now publishes a small score report alongside its full camera archive. The zipped reports were **2.4–2.9 kB**. The full artifacts were **232–274 MB** per pair. I restored the originals on a second computer, replayed the notebook, rechecked every reported pickup and got the same score reports. [Measured download sizes](score-downloads.json) · [Original cameras and notebooks](https://github.com/lucronn/sdcp/releases/tag/maze-last-point-pickup) · [Ubuntu hosts and package digests](native-runs.json) · [Release file checksums](archives.json)

## Reproduce the result

The [native workflow](../../../../.github/workflows/maze-last-point.yml) stages the two pinned source and notebook archives, plays each pair and scores its original camera on the same worker. Use the shared [restore helper](../../../maze-flower-approach/shared-arrow/pictured-landings/missed-approach/restore.py) with this study directory and the downloaded `ubuntu-*` assets to recover the original per-case directories. To repeat the fresh installation, pass the regular practice project, pinned organizer kit, restored 200-second Mac trial camera and a new work directory to [entry.py](entry.py). [Issue 261](https://github.com/lucronn/sdcp/issues/261)
