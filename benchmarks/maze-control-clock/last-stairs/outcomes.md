# The five-second maze experiment

| Run | Release, pictured points | Challenger, pictured points | Game seconds, release / challenger | Clean comparison |
| --- | ---: | ---: | --- | --- |
| January, first attempt | 9,102 | 8,470 | 600 / 586.35 | no |
| January, dedicated Mac | 9,102 | 9,225 | 600 / 600 | yes |
| February | 494 | 494 | 120 / 120 | yes |
| March | 442 | 442 | 120 / 120 | yes |
| August | 504 | 494 | 120 / 120 | yes |

All ten organizer practice rows returned no raw score and saved 0.0. Each pictured score is confirmed on two consecutive game camera decisions with floor × nutrients equal to the displayed points.

The dedicated January pair showed 9,102 points for the release and 9,225 for the challenger. The first different move came at 595.4 game seconds.

February showed 494 points for the release and 494 for the challenger. All 599 pictures and moves matched.

March showed 442 points for the release and 442 for the challenger. All 599 pictures and moves matched.

August showed 504 points for the release and 494 for the challenger. The first different move came at 116.4 game seconds.

The first January run diverged at 1:20, before the rule was eligible. On the separately replayed original camera the new player chose the stairs at 9:55.4. The release stays selected under the registered criteria. [Shared-camera decision](original-decision.md) · [Registration](registration.md) · [Held-out protocol](transfer.md) · [Dedicated Mac protocol](paired-january.md)

Use Python 3.12, a C compiler, libjpeg development headers and Zstandard. From this checkout run

```sh
python -m pip install -r benchmarks/submission-output/public-roster/owned-reader/arm-linux/requirements.txt
python benchmarks/maze-control-clock/last-stairs/restore.py /tmp/sdcp-maze-verify
```

[Game measurements](results.json) · [Files and hashes](archives.json) · [Compatibility measurements](compatibility.json) · [Full game downloads](https://github.com/lucronn/sdcp/releases/tag/maze-finish-clock)

## Reading the last January picture

The challenger reached 9,225 on two consecutive pictures. Its last image showed 9,348 with 0.2 seconds left. Time expired before a second reading. The confirmed gain is 123 points. [Last three pictures for each player](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/opportunities.json)
