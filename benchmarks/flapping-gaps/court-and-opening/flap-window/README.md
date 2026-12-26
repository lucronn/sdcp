# One more frame before the flap

On the March 11 course, the two notebooks received the same picture at **12.60 seconds**. The previous player queued its flap after one frame. The revised player waited two. At 20 camera frames per second the difference is **50 milliseconds**. The previous player hit the upper pipe at 13.85 seconds with one point. The revised player passed it and scored four points in the same life. The March 5 score also went from zero to four. [Watch the matched original cameras](../../../../media/practice-demos/flap-clearance/one-camera-frame.mp4) · [Previous matches](../results.json)

A tap gives the bird an upward impulse. After an acknowledged tap, the player reads the launch frame and measures the rise until the bird starts falling again. For a narrow opening, it compares the space below the bird when it flaps with the space above it at the top of its arc. A missing launch picture or a refused command cannot supply a measurement. [Participant source](flap_flight.py) · [Timing tests](test_flap_window.py)

The first game uses the same one-line restart repair on both sides. The independently authored game runs unchanged. The registered comparison uses nine earlier courses and four previously unplayed seed and viewport combinations. [Test conditions](registration.md) · [Exact cases](cases.json) · [Restart repair](../../repair_restart.py)

## What changed across 13 courses

The revised notebook cleared at least three gates in one life on **13 of 13 courses**, up from **10 of 13**. All seven previous passes in the original nine kept their peak scores. Of the four courses registered before play, the smaller course in the repaired game improved from two points to four. The other three kept their scores. Each pair ran for 30 seconds on the same seed. The referee read 596 original camera frames per run and reconstructed all 149 organizer requests. [Scores, score-change pictures and input counts for all 26 runs](results.json)

| Courses | Previous peak | Revised peak |
| --- | ---: | ---: |
| March 5, upper pipe | 0 | 4 |
| March 11, upper pipe | 1 | 4 |
| Four new courses, in registered order | 2, 3, 4, 3 | 4, 3, 4, 3 |
| Seven other previous courses | 4, 4, 3, 4, 3, 3, 3 | 4, 4, 3, 4, 3, 3, 3 |

## What a single flap changed

A third notebook ran the previous controller on the March 11 course. A test changed just the delay it sent at 12.60 seconds and let the previous controller handle every later decision. All three runs had received identical pictures through that decision. The organizer accepted the delayed command. The camera then matched the revised player through frame 344, including the second point at **16.65 seconds**. The old controller finished with two points after that one intervention. The full revision scored four. [Intervention protocol](single-flap-protocol.md) · [Camera digests, accepted command and score changes](intervention.json) · [Rebuild the diagnostic notebook](single_flap.py)

## A full 90 seconds on the independent game

Both notebooks flew through **13 consecutive gates** on a fresh course in the independently authored game. The thirteenth point appeared at **85.85 seconds** in each run. The video shows all 1,796 pictures the revised notebook received, in order at the original 20 frames per second. The referee read every pictured score and verified all 449 organizer decisions on both runs. This separate endurance test used a seed outside the 13-course comparison. [Watch the whole flight](../../../../media/practice-demos/flap-clearance/thirteen-gates.mp4) · [Score changes and original JPEG digests](endurance.json) · [Trial conditions](endurance-protocol.md) · [Original cameras](https://github.com/lucronn/sdcp/releases/download/measured-flap-window/endurance-cameras.tar.gz)

## Recount the recordings

A fresh Ubuntu build passed 961 installed tests. On the March 11 flight it reproduced the change from one point to four. On March 5 both notebooks scored zero. A stationary “Game Over!” message was visible in every Ubuntu picture and the participant skipped all 149 decisions. Rechecking the same letters at full camera size explains that difference. The measured-flap-window release stayed experimental. Its private Kaggle download matched all 596 starter moves and pictures from the previous selected release. [Ubuntu results](ubuntu.json) · [Native run](https://github.com/lucronn/sdcp/actions/runs/52015518007) · [Kaggle comparison](kaggle/selected-starters.json) · [Restart follow-up](native-print/)

Download the camera bundle and unpack the pinned organizer kit using the [Ubuntu practice workflow](../../../../.github/workflows/flap-window.yml). In the practice Python environment, run the following from this directory with the path to the kit. This extracts the bundle into a temporary directory, reconstructs the wire requests, reads the score changes and checks the results against both published measurements. [Release files](https://github.com/lucronn/sdcp/releases/tag/measured-flap-window)

```sh
python recount_archive.py /path/to/flight-window-cameras.tar.gz /path/to/kit
```
