# Flying past the shield

In Asteroid Capitalist, the green ship can collect a white shield. In one flight the released pilot flew toward it while a line of blue streaks moved across the ship’s route. The life counter dropped from eight to seven at 26.4 seconds. [Watch the original run beside the trial](wave-crossing.mp4#t=7.1)

I changed one decision. When at least three blue streaks move together in consecutive pictures, the trial checks whether they would cross the short trip to the shield. If they would, it skips the pickup for that turn. The check uses the same game pictures a player can see. [Pilot change](agent.py.patch) · [Four focused tests](test_crossing_dashes.py)

## What happened

On the known course, the first movement request changed at 25.6 seconds. The game had shown both pilots 512 identical pictures by then. The trial kept its eighth ship until 28.0 seconds, 1.6 seconds longer than the release. Both finished the 30 seconds on seven ships and $590. Two earlier steering experiments lost the ship at 26.8 seconds and finished at $600. I froze the pickup rule before either fresh course was played. [Registered criteria](https://github.com/lucronn/sdcp/issues/108) · [Frozen notebook identity](identity.json)

| One minute per pilot | Released | Trial | First different request |
| --- | ---: | ---: | ---: |
| Course A, Mac | $960, 5 ships | $960, 5 ships | 29.0 s |
| Course B, Mac | $870, 7 ships | $930, 4 ships | 26.2 s |
| Course B, Linux | $1,050, 6 ships | $1,050, 6 ships | Identical for all 299 turns |

Across two fresh Mac flights the scorer confirmed **$1,830** for the release and **$1,890** for the trial. They finished with **12 and 9 ships**, respectively. The release test required 3% more game dollars and at least as many ships. I kept the released notebook. Across the two fresh Mac courses the change in game cash was +3.3%. Each flight delivered all 299 decisions. The organizer supplied no raw score and saved zero for each flight.

On Mac course B, the release’s display rose from $870 to $910 at 59.75 seconds. The last two pictures show $910. Only one was a decision picture, so the registered scoring rule counted $870. Using the last visible balances gives $1,870 versus $1,890 across both Mac flights, a 1.1% difference. [See the last four pictures](last-four-pictures.png)

On Mac course A the pilots issued different controls at 29.0 seconds, just before both lost a ship at 29.2. All 1,196 original pictures matched. The trial deferred the shield once on Mac course A, twice on Mac course B and 0 times on Linux course B. The counts come from replaying the game pictures and matching every movement request to the original. [Pickup decisions](pickups.json) · [Results and control checks](results.json)

The frozen source rebuilt the identical trial notebook. It passed 527 tests. [Test run](candidate-tests.txt) · [Selection](selection.json)

## Reproduce the comparison

The evidence archive contains every original JPEG, the four-picture packets, the requested controls and their receipts, the two early calibration notebooks, and the organizer’s output for all ten flights. Repeated pictures share one file. The scorer checks each image digest, re-reads the cash and life counters, verifies the control receipts and compares the opening pictures. [Results](results.json) · [Evidence archive](https://github.com/lucronn/sdcp/releases/download/flight-crossing-evidence/crossing-flights.tar.gz) · [Archive checksum](evidence.json)

From the repository root, with Python 3.12+, Pillow, NumPy, Polars and FFmpeg installed, run the following commands. The film shows the known crossing at half speed, then ten seconds from each fresh Mac course at game speed. The end card includes the native Linux repeat. [Source package](practice-source.tar.gz) · [Native Linux run](https://github.com/lucronn/sdcp/actions/runs/50951017140)

```sh
study=benchmarks/flight-crossing
mkdir -p crossing-source
tar -xzf "$study/practice-source.tar.gz" -C crossing-source
tar -xzf crossing-flights.tar.gz
python "$study/score.py" crossing-flights crossing-source
python "$study/pickups.py" crossing-flights crossing-source
python "$study/film.py" crossing-flights comparison.mp4
```
