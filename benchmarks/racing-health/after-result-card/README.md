# Change the racing line after a crash

The selected driver crashed 21 times on road 669952. On that road an earlier, always-wider driver finished cleanly. On road 846395 that same change spoiled a clean 665-point finish. [Earlier twelve-road comparison](../keep-height-on-costly-turns/)

This practice driver starts each episode with the selected steering. It saves the printed score from the opening menu. After it has seen a car on the road, a return to the menu with a visibly different score enables the wider turns for later lives. An unchanged or unreadable score leaves the original steering in place. Relaunching the game clears this memory. The participant receives the ordinary organizer camera and scheduled controls. [Participant changes](planner.patch)

## Two-road pilot

Give both notebooks two game minutes per road using the public organizer kit on macOS. The trial goes first on 669952 and the release goes first on 846395. Require 599 replies and 2,396 received frames per run, including identical opening layouts. On 669952 the trial must crash less often and improve its best-life score. On 846395 it must preserve the clean finish, score, every control and every picture. Compare both first lives through the first decision displaying the result card. Keep the selected contest download pending fresh-road qualification. [Registered roads](courses.json) · [Frozen notebooks](builds.json)

Run a pair with the existing course runner. Use a fresh output directory for each pair.

```sh
cd benchmarks/racing-health
export SDCP_CLEARANCE_STUDY=after-result-card
python racing-side-clearance/courses.py /tmp/sdcp-retry/open6 open6
python racing-side-clearance/courses.py /tmp/sdcp-retry/height7 height7
python after-result-card/compare.py /tmp/sdcp-retry /tmp/sdcp-retry/results.json
```
