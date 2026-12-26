# Where the ship goes before a new key takes effect

At 25 seconds, the old pilot expected the green ship to move down and right. The game was already holding Up and Right. Its next picture put the ship **10 pixels** from the old estimate and **0.7 pixels** from the new one. Both pilots saw exactly the same picture at that point. The first difference on screen came 0.05 seconds later. [Watch the two predictions and both pickups](../../../media/practice-demos/flight-shield-approach/held-keys.mp4) · [Original decision and three picture hashes](decision.json)

On the Mac development course, the trial reached the second shield **2.65 seconds sooner**. It still lost one more ship and finished **$430 behind**. On the two previously unopened Linux courses it collected **four shields against three** and lost **seven ships against thirteen**. The extra protection left the two-course cash total **$10 lower**. I kept the current contest notebook. The registered target for wider testing was at least 5% more combined cash. [All qualification checks](qualification.json)

| 85-second course | Current → trial cash | Current → trial shields | Current → trial ships lost |
| --- | ---: | ---: | ---: |
| Mac development D | $1,790 → $1,360 | 2 → 2 | 3 → 4 |
| Ubuntu held-out G | $1,620 → $1,560 | 1 → 2 | 5 → 3 |
| Ubuntu held-out H | $1,580 → $1,630 | 2 → 2 | 8 → 4 |

On course H the trial collected the first shield at **25.40 seconds**. The current pilot collected the same icon at **44.55 seconds**, lost its last ship at **83.2 seconds**, and restarted. Its result card confirmed $1,580. On course G the current pilot reached the first shield 1.40 seconds sooner. Every pair shared its original camera through the first changed movement. All six games delivered **424 decisions and 1,696 camera frames each**. The organizer supplied no raw scores and saved 0.0 in each Parquet row. Cash in the table is the best corroborated balance in the game pictures. [Mac scorecard](d.json) · [Ubuntu G](g.json) · [Ubuntu H](h.json)
## What the pilot could see

The ship is green, the shield is a stationary white icon, and contact adds a blue ring around the ship. The earlier pilot estimated where the ship would be at its next decision by repeating its last displacement. During a turn, the game was often still applying a different direction. On a previously recorded course I measured how far it traveled with each held direction. The trial uses that estimate only within 24 pixels of a shield, on its 200-pixel-wide steering picture, after two sightings and a recent successful movement receipt. It still checks the route for obstacles. [Pilot change](planner.patch) · [Frozen notebook](https://github.com/lucronn/sdcp/commit/e0440a72e8e4796e72b7e8a2881638b315023299) · [Registration](registration.md)

The table gives the error in the ship's next pictured position, in steering-image pixels. Each row compares the two estimates on the same frames and accepted controls. I fitted the two coefficients on archived course D. C, E and F cover **1,412** other recorded turns with a visible ship away from the edge and an unbroken movement trace. [All samples used and calculation](position.py) · [Measured errors](positions.json)

| Archived course | Turns | Median error, old → new | 90th percentile, old → new |
| --- | ---: | ---: | ---: |
| C | 404 | 5.10 → 1.76 px | 11.58 → 3.82 px |
| E | 501 | 5.00 → 2.08 px | 12.37 → 3.94 px |
| F | 507 | 5.00 → 1.61 px | 11.40 → 3.75 px |

The pickup count uses the original 1600 × 1000 images. A candidate icon has to match the white silhouette in a separate reference photograph. I then require the icon to disappear near the hull and a fresh blue arc to fit the game's 54-pixel-radius ring in two successive pictures. The scorer checks cash and remaining ships directly from the HUD. It keeps the organizer's raw score and Parquet row alongside the pictured results. [Shield shape](shield-shape.json) · [Ring reader](shield_camera.py) · [Score verification](audit.py)

## Reproduce

Use Python 3.12 and install the [pinned organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). Run these commands from this directory. The first command downloads and checksums one original pair, stages the public SDK and reads the game from its pictures. Substitute `g` or `h` for a fresh Linux course. The second command restores the older, checksum-pinned flight cameras and reproduces the position errors and shield silhouette. It requires tar with Zstandard support.

```sh
python reproduce.py d ./cache ./development-check
python restore_positions.py ./cache ./development-check/selected/kit ./development-check/selected/source
```

With downloaded archives, an already-staged kit and the trial source from the release, `decision.py` rechecks both estimates on the common camera at 25 seconds. The [Linux runner](ubuntu.py) rebuilds the exact trial, runs all 934 installed tests and plays both frozen contestants. [Notebook and original camera archives](https://github.com/lucronn/sdcp/releases/tag/flight-shield-approach) · [File hashes](archives.json) · [Native Linux practice](https://github.com/lucronn/sdcp/actions/runs/51962616085) · [Progress issue](https://github.com/lucronn/sdcp/issues/271)
