# Can the camera recognize both refills before the car turns?

The selected car crashed at **44.05 seconds with 233 points** on its first life. The new driver saw two blue refills, steered through both **0.20 seconds apart**, and finished the two-minute practice race with **639 points**. It chose the route from the game pictures. Its 599 replies and 2,396 camera frames matched the earlier successful experiment.

On **16 fresh roads**, both notebooks made all **9,584** steering decisions identically. All **38,336** camera frames matched. Each scored **9,129** combined best-life points and crashed **14** times. The previous notebook remains the contest download.

After the health and motion checks, the candidate recognized two moving squares on **3** fresh-road decision pictures from the selected driver. During its own native drives the candidate started **0** two-refill trips.

The gateway recorded **9,796** matching requests before any steering divergence. Median round-trip time was **5.82 ms** for the selected notebook and **5.83 ms** for the candidate. The 95th percentiles were 7.11 and 7.02 ms. Across the panel, the 5 replies that used the two-refill planner took a median 4.82 ms and a maximum 25.88 ms.

Both notebooks matched all **596** decisions and decision pictures across the four stock Mac openings. The three other public games on Ubuntu matched **447** replies and **1,788** pictures. Both save layouts produced the expected result, and the rebuilt candidate passed **762 tests**.

[Watch the 37-second comparison](paired-trip.mp4) · [All measurements](results.json) · [Scorecards](scorecards.png) · [Stock games and saves](stock.json) · [Release decision](qualification.json) · [Original cameras and notebook](https://github.com/lucronn/sdcp/releases/tag/racing-paired-refill-route)

## Measured roads

Every original pair delivered all 599 replies and 2,396 pictures for each notebook.

| Practice road | Previous best | Candidate best | Previous crashes | Candidate crashes | Different controls |
| --- | ---: | ---: | ---: | ---: | ---: |
| 563074 (original) | 241 | 639 | 2 | 0 | 259 |
| 749005 | 449 | 449 | 1 | 1 | 0 |
| 813370 | 287 | 287 | 2 | 2 | 0 |
| 545617 | 218 | 218 | 3 | 3 | 0 |
| 248582 | 695 | 695 | 0 | 0 | 0 |
| 103941 | 662 | 662 | 0 | 0 | 0 |
| 966723 | 689 | 689 | 0 | 0 | 0 |
| 175961 | 679 | 679 | 0 | 0 | 0 |
| 714254 | 661 | 661 | 0 | 0 | 0 |
| 181826 | 680 | 680 | 0 | 0 | 0 |
| 622887 | 689 | 689 | 0 | 0 | 0 |
| 585827 | 659 | 659 | 0 | 0 | 0 |
| 926041 | 663 | 663 | 0 | 0 | 0 |
| 365615 | 688 | 688 | 0 | 0 | 0 |
| 507116 | 97 | 97 | 8 | 8 | 0 |
| 851274 | 660 | 660 | 0 | 0 | 0 |
| 106082 | 653 | 653 | 0 | 0 | 0 |

## Archive work before the native trial

The screen test found **five decisions under the existing allowance** among **4,792** in the eight prior Off Line races. All five were on road 563074, across the two approaches where the native practice experiment collected two refills. They occurred at 42.60, 42.80, 86.60, 86.80 and 87.00 seconds. The other seven roads contained visible pairs, but none passed all the checks. These are archived decisions; the [paired native drives](../refill-reach/) establish the pickup and score results on the original road. [Full screen measurements](exposures.json) · [Development issue](https://github.com/lucronn/sdcp/issues/172)

The test looks for two compact blue shapes with solid four-by-four centers. Their horizontal extents must intersect, both must be outside reach from the stripe, and their separation must permit two contacts close together. It matches the leading square's movement against the previous camera and checks that at least two orange marks support the measured scroll. A newly entering square may appear at the top. It then checks the car's queued moves, the old trip allowance, visible orange pixels, and a route to the second square that also crosses the first within its budget. The first contact must come no more than four ticks before the second. The screen counts 90 matching pair observations before checking the budget and path.

At **42.60 seconds** the route reached the first square after eight off-stripe ticks against a budget of nine. At **43.00 seconds**, the comparable trip needed six off-stripe ticks and only three remained in the budget, so the screen rejected it. At **43.20 seconds**, it found no clear route. The planner still needs to refresh the picture as it steers and meet the real callback deadline. Independent new roads will test transfer.

The nine-tick figure comes from the car pictured when the request starts. The five qualifiers compare that figure to costs **after** the four already accepted inputs. Charging those inputs as well leaves **three** qualifying decisions, all on the second life. On the first successful trip four off-stripe ticks were already committed before the eight controllable off-stripe ticks to the first refill. Its 12 observed off-stripe ticks exceeded the driver's nine-tick estimate. The native outcome shows that the estimate can be too conservative. A planner needs to account for the queue and calibrate the fill estimate separately. [Both reserve counts](exposures.json)

Recomputing the cheapest route to the second square on every new picture reproduced **nine of the ten** accepted replies from the two successful trips. At 43.20 seconds on the first trip it would wait twice instead of steering right and lose its predicted first pickup. Computing the route once from the opening picture and checking the remaining moves against each refreshed camera reproduced **all ten** replies. Both projected square contacts persisted and every remaining footprint stayed clear. On the second trip the first projection started at edge contact. Later cameras showed positive overlap. This is a replay of actual input packets; a live generalized entrant still has to reproduce the result. [Every refreshed decision](replanned.json) · [Checks for the retained route](replan.py)

The first camera could not show the whole return, even along the shortest possible path. At the second contact each car needed at least seven horizontal ticks to reach the stripe. An 18-pixel car footprint on the last tick would extend **46 pixels above** the first camera on life one and **49 pixels above** it on life two. The road was scrolling faster than a down key could move the car. In the actual drives, the cars returned in **seven and nine ticks**. Across all 16 landed return ticks, the camera available to the reply that supplied the key showed the entire footprint clear of orange. This gives the general rule a testable design. It can use updated pictures to verify the return as the road comes into view. [Original and refreshed footprints](return-cameras.json) · [Camera checker](return_cameras.py)

## Frozen native comparison

The candidate runs inside the normal contest participant. It checks two blue squares against road motion, counts all four accepted keys, and uses the colored rows across the full car to budget the route. It credits each pictured refill once. Between replies it verifies the accepted program, projected car center, both moving squares, current fill and every remaining footprint. The final outbound reply requires a visible clear return to the stripe. The ordinary driver resumes afterward. [Participant change](planner.patch) · [Frozen notebooks and source identities](builds.json) · [Regression checks](test_paired_refills.py)

Replaying the candidate on the eight previous roads changed four replies on the original 563074 camera and none on the seven others. On the successful first-life diagnostic camera it independently chose the five registered replies and reproduced all 599 decisions. On the separate second-life diagnostic camera it also chose all five refill replies for that life. [Complete archive replay](frozen.json)

Run the selected and candidate notebooks for two minutes on 563074 and sixteen randomly drawn, previously unused road seeds. Alternate participant order across road pairs. Verify unique layouts from the rendered openings, all 599 decisions and 2,396 recorded pictures per drive, the accepted input timeline, crash cards, last pictured score and callback times. Keep any incomplete attempt, allowing one paired repeat. On the known road, compare both full drives against the archived control and 639-point diagnostic. On each new road report changes even when they cost points. [Frozen road list](courses.json)

To qualify for selection, the candidate must reproduce the target's two pickups and clean finish, improve at least one changed independent road, hold the combined independent best-life score and crash count, and preserve previously clean finishes. Require the non-racing stock controls and save outputs to agree, and check the portable practice notebook and package before switching the public download. If none of the sixteen independent roads benefits, the selected entry stays in place. [Development issue](https://github.com/lucronn/sdcp/issues/172)

## Reproduce the archive screen

Use the eight selected-driver captures from the [before-the-descent release](https://github.com/lucronn/sdcp/releases/tag/racing-before-the-descent). Extract each descent1 through descent8 bundle into `roads/descent1` through `roads/descent8` under the recordings directory. Extract the complete repeat of descent6 into `repeat/descent6`. The [notebook reconstruction](../refill-reach/verify.py) produces the verified, compiled participant at `pins/control/player`. Supply the same matching organizer kit. From this directory run the following.

```sh
python pair_exposure.py /path/to/recordings ../refill-reach /path/to/pins/control/player /path/to/organizer-kit exposures.json --check
```

To reproduce the return-camera measurements, use the output directory from the [five-race replay](../refill-reach/verify.py).

```sh
python return_cameras.py /path/to/refill-rebuild ../refill-reach /path/to/pins/control/player /path/to/organizer-kit return-cameras.json --check
python replan.py /path/to/refill-rebuild ../refill-reach /path/to/pins/control/player /path/to/organizer-kit replanned.json --check
```


## Reproduce the native comparison

Download the original archives, use Python 3.12 or newer with the public organizer kit and practice dependencies, and supply a new output directory. This rebuilds both frozen notebooks, checks every archive digest, and replays each participant on its recorded inputs before recalculating the published scores.

```sh
gh release download racing-paired-refill-route -R lucronn/sdcp --dir /tmp/refill-assets
python pair_results.py /tmp/refill-rebuilt /path/to/organizer-kit --restore /tmp/refill-assets
```

## The road with eight crashes

On road 507116, both cars crashed 8 times. On 2 lives, the energy gauge showed zero filled rows throughout the last three seconds we measured. On two other lives, it still showed nine rows one second before the crash. The next test will compare those approaches. [Last car pictures and fill readings](fresh-crash-cameras.json) · [Reproduce the readings](crash_cameras.py)
