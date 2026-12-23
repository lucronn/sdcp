# Recover only when the car is missing

The edge reader finished the problem road with 678 points but scored 637 against 662 on T. It sometimes adjusted an existing car center by a single pixel. This version preserves the selected notebook’s entire reading whenever it already has one. It measures the edges and colored rows only when the normal reader loses the car. [Previous experiment](../post-impact-car)

Freeze this source before replaying the same six roads. Require more points and fewer crashes than the selected camera-horizon notebook on road 680443. On 600198, Z3, S, T and V require at least the selected score and no additional crashes on each course. Run two minutes per notebook on Linux and keep all 599 decisions, photographed scores and native camera frames. A single paired repeat is reserved for an incomplete native clock. Selection also requires all 30 previous roads, eight unopened roads, three stock games, both notebook save layouts and the installed package. [Registered notebooks](builds.json) · [Candidate source change](planner.patch)

## What happened in the six pairs?

The new reader finished road 680443 at **677 points with zero crashes**. The selected racer scored 259 and crashed twice. It tied the release on Z3, S and V and lost one point each on T and 600198. Across all six complete pairs that was **3,779 against 3,363 points and one crash against three**. The first-stage check retained the selected notebook. [Compare all three racers on camera](reacquire.mp4#t=0.1) · [Scores, clocks and initial control differences](primary.json) · [Selection](qualification.json)

| Road | Selected racer | First edge reader | Missing-car reader |
| --- | ---: | ---: | ---: |
| 680443 | 259 | 678 | 677 |
| 600198 | 441 | 489 | 440 |
| Z3 | 675 | 678 | 675 |
| S | 648 | 658 | 648 |
| T | 662 | 637 | 661 |
| V | 678 | 679 | 678 |

On the original release's 599 pictures from road 680443 the new policy changed three replies. On its own live camera it recovered eight missing measurements and adjusted zero existing centers. On T it first changed a reply at 92.80 s and on 600198 at 107.20 s. In both instances the previous clear picture showed a full car. [Same-camera comparison](target-replay.json) · [Live readings on 680443](events-holdout4.json) · [T](events-t.json) · [600198](events-new3.json)

The installed package passed all 732 tests. [Original captures, frozen notebook and source](https://github.com/lucronn/sdcp/releases/tag/racing-reacquisition-records) · [Archive identities](archives.json)
