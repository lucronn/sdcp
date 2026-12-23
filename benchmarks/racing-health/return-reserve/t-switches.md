# Was the first changed turn enough to improve road T?

The general trial scored 518 in its best life on road T. The release scored 249. Their first different reply was at 26.20 seconds, with 147 points showing. Both saw the same car heading back to the stripe, with about 16% pictured health. The release queued one empty frame and three up arrows. The trial waited.

Play two additional 120-second Linux races on the original road T seed. First, use the released policy for the whole race and replace just the response at 26.20 with the trial's wait. Then, in a separate game, use the trial for the whole race but restore the released response at 26.20. Change a command only on the original participant-picture hash. Retain each first attempt. Compare against both original full races for number of verified decisions, native pictures up to the first possible effect, first-life score, highest pictured life, all-life points and crashes. The first-only test asks if one wait is sufficient. The opposite test asks if the full trial needs that wait to reproduce its advantage. [Frozen command and picture](archived.json) · [Original paired Linux races](https://github.com/lucronn/sdcp/actions/runs/51278824873)

## What happened

| Reply at 26.20 s | Driver afterward | First life | Best life | Crashes | Points across lives |
| --- | --- | ---: | ---: | ---: | ---: |
| Up | Release | 184 | 249 | 2 | 616 |
| Wait | Release | 654 | 654 | 0 | 654 |
| Up | Trial | 662 | 662 | 0 | 662 |
| Wait | Trial | 518 | 518 | 1 | 663 |

Up means one empty frame followed by three frames up. In each altered race the first 130 requests matched its parent and the first **529 native pictures** were identical. The queued four keys then matched the other parent's reply. All 1,198 decisions in the two new races independently replayed. The single wait was sufficient to make the released driver finish T without a crash. Restoring the released reply also let the trial finish without a crash. The full trial still earned one more point across lives than the 662-point finish. [Measured controls, coasting time and scores](t-results.json) · [Final camera readings](t-cards.png) · [Both original downloads](t-archives.json)

![The same road T camera, projected routes and all four outcomes](t-first-turn.png)

At this decision the car was already moving back to the stripe under its queued keys. The follow-up separates those returns from other turns using visible position and the current queue on six roads. [Registered general policies](committed-return/registration.md)
