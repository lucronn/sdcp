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

## Four ways to time a purchase

| April, 90 seconds | Excavations | Paid buildings | First payment | Second payment |
| --- | ---: | ---: | ---: | ---: |
| Scheduled purchase | 25 | 4 | 19.8 s | 27.2 s |
| Early on every eligible offer | 21 | 3 | 19.2 s | 42.4 s |
| Early only before the first paid building | 23 | 3 | 19.2 s | 43.0 s |
| Early only after the first paid building | 27 | 2 | 19.8 s | 26.6 s |

The opening-only and all-early players made identical moves and saw identical decision pictures until the second purchase decision at 42.0 seconds. The later-only and scheduled players first chose differently on a shared picture at 26.2 seconds. The later-only player made the fastest second payment and finished with the fewest buildings. Each new April game returned all 449 decisions and 448 valid prior-action receipts. [All four games and first differing controls](april.json) · [April conditions registered before play](https://github.com/lucronn/sdcp/issues/295)

The opening-only notebook qualified for the June comparison because it bought three buildings to the later-only notebook’s two. On June the selected and opening-only players made **449 identical moves on 449 identical decision pictures**. Both dug **20 blocks** and bought **two buildings**, at 29.0 and 33.8 seconds. Every game here spent 89 seconds in continuous battle. The organizer recorded 0.0 and supplied no raw score. The selected contest notebook is still `nearby-cave-dig`. [June scores and full-sequence comparison](june.json) · [Holdout registered before scoring April](https://github.com/lucronn/sdcp/issues/295#issuecomment-8109051256) · [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/nearby-cave-dig)

## The generator nobody bought

I ran the later-only April notebook a second time. All 449 controls and decision pictures matched its first run. After its last purchase the miner dug two hard blocks and visited the exposed sites seven times. At one site, the picture said **Generator – 1 iron / 6 stone**. On the first visit the miner had **1 iron and 23 stone**. At all four visits the generator label differed from its template in **38 pixels**. The reader accepts up to **36**. The runner-up label differed in 80 pixels. There was one generator site with four failed reads. At the other site the reader correctly identified a smelter on all three visits, each time with less than the three energy it cost. [Original affordable offer](site-pictures/visit-1240.jpg) · [Smelter offer](site-pictures/visit-1444.jpg) · [All seven matched pictures, two paid controls and line readings](recipes.json) · [Input and picture replay](site-visits.json)

Both research notebooks passed 1,001 tests against the code and native helpers installed by the organizer. The five inherited early-offer tests run with an eligible purchase for each notebook. Two additional tests check eligibility before payment, after payment, and after battle reset, and verify that the ordinary purchase path still works in both cases. [Test runner](test_windows.py) · [Test totals](tests.json)

### Restore and score the four new games

[Download the Mac control ledgers, original offer and payment pictures, excavation witnesses and organizer rows](mac-receipts.tar.zst). The compressed archive is 7,622,549 bytes, SHA-256 `21198a2e98bd6e12f8e65f465365700ec628d1d0e2980004a909b9a43d1ff085`. The two previously published April controls are in the [original Mac archive](https://github.com/lucronn/sdcp/releases/download/first-visible-cave-offer/april-mac-receipts.tar.zst).

```sh
python receipts.py restore mac-receipts.tar.zst /tmp/purchase-windows
python compare.py /tmp/april-mac-receipts.tar.zst /tmp/purchase-windows /tmp/selected/source
python june.py april.json --games /tmp/purchase-windows/june --source /tmp/selected/source
python read_recipes.py site-visits.json site-pictures /tmp/purchase-windows/later /tmp/selected/source
```

To run either new notebook through the organizer, build it with the command above, then run `../practice.py` with the selected source directory, kit, notebook path, empty output path, seconds, date and salt, in that order. The exact conditions appear in the April and June protocols. [Passive witness for the repeat April game](site_visits.py)
