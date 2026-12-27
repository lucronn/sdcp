# Why the miners chose different robots

On the April map, both Cavebots players dug the same iron after buying their first generator. When they chose their next robot, both had nine energy, one iron and two stone. They also had identical excavation counts by role. Both already knew about a patrol robot three blocks north. [Watch the 13-second replay](https://lucronn.github.io/sdcp/#replay-d69f9962b509cd35) · [Original April archive](https://github.com/lucronn/sdcp/releases/download/first-visible-cave-offer/april-ubuntu-games.tar.zst)

At 23.2 seconds the selected player's board reader classified the tile one block west as a bonus and clicked the northern patrol robot. The early-buy player's picture showed a green robot block at the western position. Its first two tooltip reads there were inconclusive. At 23.6 seconds the tooltip identified a patrol robot. The two patrol robots had the same priority, so it clicked the closer one. Replaying the two original Ubuntu notebooks reproduced **898 of 898 controls**. [Picture digests, tile readings and both ranked choices](trace.json) · [Replay from the packaged players](trace.py)

| At the first different robot choice | Scheduled purchase | Early purchase |
| --- | ---: | ---: |
| Distance to chosen patrol robot | 3 blocks | 1 block |
| Time of click | 23.2 s | 23.6 s |
| Time between first and second confirmed generator | 7.4 s | 23.2 s |

## Reproduce the comparison

Use the selected and early-offer notebooks from the [parent experiment](../) and its public organizer kit. The two diagnostic notebooks change one condition in the early-offer code. Their full-file hashes are in [notebooks.json](notebooks.json). All four policies keep the ordinary purchase path. [April design](protocol.md) · [June holdout](holdout.md)

```sh
python build.py /tmp/first-visible-cave-offer/sdcp-contest.ipynb /tmp/arms
python trace.py /tmp/april-ubuntu-games.tar.zst /tmp/selected/source /tmp/trial/installed /tmp/selected/kit --pictures /tmp/robot-pictures > /tmp/trace.json
python render.py /tmp/robot-pictures /tmp/trace.json /tmp/the-next-robot.mp4
```
