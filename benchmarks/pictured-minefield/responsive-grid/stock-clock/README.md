# The selected notebook on four ten-minute games

The responsive-minefield release finished Off Line on both native Linux hosts. Each of the other three games hit its 840-second wall-time allowance. ARM64 applied all **9,410 of 9,410** decisions reached during play. x86-64 applied **8,117 of 8,118**. Each host had 11,996 decisions scheduled. Of the 3,879 missing x86-64 decisions, 3,878 fell after the games had already stopped. [Reconciled clocks, outputs and scores](native.json) · [ARM64 originals](stock-aarch64.zip) · [x86-64 originals](stock-x86_64.zip)

| Game | ARM64 game seconds / 600 | x86-64 game seconds / 600 |
| --- | ---: | ---: |
| Off Line | 600 | 600 |
| Blarglike | 413.35 | 311.30 |
| Cavebots | 467.50 | 335.70 |
| Asteroid Capitalist | 402.25 | 377.60 |

Both save layouts passed on each host. Each participant loaded once and recorded zero callback errors. The organizer supplied no raw game scores and wrote 0.0 in all eight output rows. In the previous native runs, ARM64 applied 9,456 turns and x86-64 applied 8,616. The runs took place on different days. To reproduce both new scorecards from the two checked-in archives, run `python native.py --check native.json` from this directory with Polars installed. [Comparison code](native.py) · [Previous native measurements](../../../submission-output/public-roster/hosted-linux/)

The responsive-minefield notebook and source rebuilt from the tagged download. The local preflight checked 102 organizer files, including 62 game assets. The two native jobs use the same organizer deadlines and both standard Kaggle save paths. [First-run registration](registration.md) · [Release hashes](inputs.json) · [Public issue](https://github.com/lucronn/sdcp/issues/94#issuecomment-7963945095)

The organizer scores competition entries on 32 games. The four sample games in this rehearsal contribute to the 16-game public leaderboard. The other 16 determine the final ranking. Here the organizer exposes the clocks and applied replies; the practice kit supplies no raw scores. [Competition evaluation](https://www.kaggle.com/competitions/generalist-gaming-agent/overview/evaluation) · [Both native runs](https://github.com/lucronn/sdcp/actions/runs/51144657538)

In the parent's six-core Debian run, Off Line had 41 unfilled decision slots during play, Blarglike 68, Cavebots zero and Asteroid Capitalist one. The organizer records how many four-frame control intervals each queued reply waited. Its measured intervals beyond the normal one add up to exactly **41, 68, 0 and 1**. An additional 1,972 scheduled slots fell after games had already stopped. These aggregate counters cannot locate the time spent inside an individual callback. [Recalculated intervals](parent-cadence.json) · [Original Debian logs](../../../three-in-a-row/assigned-mark/stock-clock/) · [Calculation](cadence.py)
