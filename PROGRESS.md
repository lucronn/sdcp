# Progress log

[Browse the searchable tracker and play the recordings](https://lucronn.github.io/sdcp/)

## Card and mine routes shared one v8 notebook across six fresh games

Four notebooks played six new seeds through the released organizer on Kali. The combined source serialized at **1,026,031 bytes** after the v8 road module was packed losslessly. The restored road source, shared modules, card head and portable digit weights matched their measured bytes. [Source receipts](benchmarks/ranked-vision/dec31/card-mine-ensemble/wire-size.json) · [SDK branch and installed-file checks](benchmarks/ranked-vision/dec31/card-mine-ensemble/callbacks.json)

| Fresh game | Ranked Vision v8 | Compact cards | Portable mines | Combined |
|---|---:|---:|---:|---:|
| Klondike A | 0 | 2 | 0 | 2 |
| Klondike B | 0 | 2 | 0 | 2 |
| Akhtar A | 36 | 36 | 80 | 80 |
| Joey van Ommen Canvas | 0 | 0 | 474 | 474 |
| Akhtar B | 0 | 0 | 0 | 0 |
| Fair Mines | 80 | 80 | 80 | 80 |

The combination passed the registered local comparison.

The portable and combined notebooks missed 42 and 42 Canvas decision slots respectively. All four players hit the same opening mine on Akhtar B. The fresh Fair Mines pair had 70 and 72 held observations for v8 and the combination. [Independent score and opening photographs](benchmarks/ranked-vision/dec31/card-mine-ensemble/visual-controls.json)

On identical recorded inputs the two notebooks reproduced all 117 Fair Mines and 48 Tower Guard replies, including matching Fair Mines actor and coach completion boundaries. [Protected reply replay](benchmarks/ranked-vision/dec31/card-mine-ensemble/protected-replay.json)

[Mine scores and input timings](benchmarks/ranked-vision/dec31/card-mine-ensemble/mine-comparison.json) · [Card actions and scores](benchmarks/ranked-vision/dec31/card-mine-ensemble/card-comparison.json) · [Klondike A photographs](benchmarks/ranked-vision/dec31/card-mine-ensemble/card-a-score-pictures.png) · [Klondike B photographs](benchmarks/ranked-vision/dec31/card-mine-ensemble/card-b-score-pictures.png) · [Complete comparison](benchmarks/ranked-vision/dec31/card-mine-ensemble/comparison.json)

## Linux regraded six scores at the predicted Kaggle CPU game time

Kali's traces at the Ubuntu-predicted game times covered **5/6** normalized Kaggle CPU scores and **4/5** available raw scores. The capped-score mean absolute error was **0.0162** using the predicted stops and **0.0162** using the unadjusted terminal scores. The two shortened Linux readings fell on a menu and a score plateau. 2048 supplied the only positive normalized result and missed by 2,232 raw points. [Six score comparisons](benchmarks/ranked-vision/dec31/linux-scores-at-the-predicted-game-clock/comparison.json) · [Per-title Linux predictions](benchmarks/ranked-vision/dec31/linux-scores-at-the-predicted-game-clock/forecast.json)

The collector now records an organizer wall stop when the game's seed, elapsed game time and render record agree with the gateway's own terminal receipt. On the existing sixteen-title CPU panel it recovered all five early stops and eleven full games. The existing one-minute GPU panel still reports sixteen full games. The score-bound evaluator also covers missing readings and metrics where a lower raw value is better. [Numbered clock receipts](benchmarks/ranked-vision/dec31/linux-scores-at-the-predicted-game-clock/clock-coverage.json) · [Ubuntu regression run](benchmarks/ranked-vision/dec31/linux-scores-at-the-predicted-game-clock/linux-run.log) · [Evaluator](benchmarks/ranked-vision/dec31/linux-scores-at-the-predicted-game-clock/clock_score_bounds.py)

## Short Linux runs forecast the game time available on Kaggle

Across six public practice games, the local Ubuntu rendering rate predicted Kaggle CPU's playable time with a mean absolute error of **99.4 seconds**. Scaling the slowdown using the five other titles reduced that to **22.6 seconds**. The calibrated Ubuntu estimate identified early stops or full runs on **5/6**. Assuming every game reached ten minutes gave an error of **138.3 seconds**. [Per-title held-out predictions](benchmarks/ranked-vision/dec31/linux-game-time-before-kaggle-wall-limits/pack.json) · [Original Ubuntu short run](benchmarks/ranked-vision/dec31/linux-game-time-before-kaggle-wall-limits/ubuntu-short.json)

On a separate set of sixteen CPU games, the calibrated Kali estimate identified early stops or full runs on **14/16**, with **76.5 seconds** mean absolute error. Twelve seconds of prior Kaggle CPU rendering on the same titles gave **3.37 seconds** and identified all sixteen. Ubuntu reproduced the six and sixteen operational projections byte for byte. [Independent-title CPU comparison](benchmarks/ranked-vision/dec31/linux-game-time-before-kaggle-wall-limits/sixteen.json) · [Linux checks](benchmarks/ranked-vision/dec31/linux-game-time-before-kaggle-wall-limits/linux-check.log)

The separate warmed GPU forecast for Ranked Vision v5 predicted **563.2 seconds** on Tower Guard and 600 seconds on the other fifteen games. Kaggle still reported the numbered full-duration practice run as RUNNING after these values were frozen. [Dated forecast](benchmarks/ranked-vision/dec31/linux-game-time-before-kaggle-wall-limits/v5-gpu-forecast.json) · [Kaggle status](benchmarks/ranked-vision/dec31/linux-game-time-before-kaggle-wall-limits/v5-gpu-status-after-freeze.json)

## The Linux judge replayed both players on the six numbered puzzle seeds

Both players ran on x86 Ubuntu using the same six seeds and clocks as the warmed Kaggle rehearsal. The Linux batch finished after Kaggle had returned the scores. This second comparison is retrospective. Mean absolute error on the capped practice scale was **0.0633** using Linux alone and **0.0406** using the preregistered half correction. The full correction, registered as a sensitivity check, scored **0.0180**. Each title carries equal weight. [Forecasts and errors for each seed and player](benchmarks/ranked-vision/dec31/same-seed-linux-puzzle-errors/matched-errors.json) · [Forecast timing and method](benchmarks/ranked-vision/dec31/same-seed-linux-puzzle-errors/registration.json) · [Numbered GPU result](benchmarks/ranked-vision/dec31/same-seed-linux-puzzle-errors/numbered-receipt.json)

The half correction changed the error on Fair Mines. It predicted the win or tie on **6/6** pairs. Direct Linux scored **6/6** on the same comparison. The official leaderboard includes twelve hidden titles. [Running status after registration](benchmarks/ranked-vision/dec31/same-seed-linux-puzzle-errors/running-at-registration.json) · [Archived completion timestamp](benchmarks/ranked-vision/dec31/same-seed-linux-puzzle-errors/completed.json)

## Kaggle CPU reached ten minutes on three of six practice titles

Kali reached **600 seconds on all six** external practice titles with the exact R50 notebook and registered seeds. Kaggle CPU reached 600 seconds on **3**. The normalized score matched in **2 of 3** complete pairs. In 2048, the only positive normalized pair, Kali scored **7,224** against Kaggle’s **9,456**, an error of **0.097** on the capped scale. The other two complete pairs scored zero. Mean absolute normalized error was **0.032333**. [Per-title scores and input receipts](benchmarks/ranked-vision/dec31/six-title-full-clock-and-wall-limits/comparison-linux.json) · [Exact numbered source and archive](benchmarks/ranked-vision/dec31/six-title-full-clock-and-wall-limits/collection.json)

The organizer’s **840-second** wall allowance includes **30 seconds** reserved for stopping and reading the score. On Kaggle CPU the timer stopped PuttLab at **553.5**, Space Huggers at **227.7**, and Canvas Cruiser at **189.15** game seconds. Loading plus play was 810.0 wall seconds on each. The receipts report zero late or slow camera publications, input timeouts and reader failures. [Wall time and camera counts](benchmarks/ranked-vision/dec31/six-title-full-clock-and-wall-limits/horizon-alignment.json) · [Original organizer messages](benchmarks/ranked-vision/dec31/six-title-full-clock-and-wall-limits/wall-limit-console.json)

A retrospective cut of the untouched Kali traces to those three game clocks reproduces both available raw counters and all three normalized scores. Canvas Cruiser stayed at its menu and has no raw counter. All **4,847 of 4,847** acknowledged programs match on their effective grid at the capped horizons, including all **230** non-skip Space Huggers programs. The six practice titles have provisional community references. The direct forecast was sealed at **02:58:05 UTC**, before the hosted panel finished at **02:58:08 UTC**. [Cutoff measurements and score brackets](benchmarks/ranked-vision/dec31/six-title-full-clock-and-wall-limits/horizon-alignment.json) · [Frozen forecast](benchmarks/ranked-vision/dec31/six-title-full-clock-and-wall-limits/linux-forecast.json) · [Kaggle status witness](benchmarks/ranked-vision/dec31/six-title-full-clock-and-wall-limits/linux-forecast-timing.json)

## Linux measured specialist gains on four titles against warmed Kaggle play

On four puzzle titles, the direct Linux estimate of a candidate’s gain had mean absolute error **0.1313** against warmed Kaggle practice. Fitting a fraction of the Linux gain on the other three titles gave **0.1716**, and predicting zero gain gave **0.2844**. Each comparison used the same players, board seed and game clock. Errors are in capped per-title practice score. Ubuntu reproduced the evaluation and passed four regression tests. [Per-title gains and errors](benchmarks/ranked-vision/dec31/paired-linux-gains-before-warmed-play/forecast.json) · [Ubuntu verification](benchmarks/ranked-vision/dec31/paired-linux-gains-before-warmed-play/linux-check.json)

With the model cold on two Moth Watch boards, Linux measured pointer gains of **28 and 23** raw points. With Flash-Next warmed on Kaggle, the same policy gained **−1 and +8**. The cold controls have a separate error report. The forecast for the fifth specialist uses its Ubuntu gains of **4 and 6** Klondike cards and **0** points on 2048. Those card gains equal **0.0769 and 0.1154** on the capped scale. The largest observed controlled-Linux transfer error was **0.275**. [Scores, notebook fingerprints and community references](benchmarks/ranked-vision/dec31/paired-linux-gains-before-warmed-play/panel.json) · [Portable evaluator](benchmarks/ranked-vision/dec31/paired-linux-gains-before-warmed-play/calibration.py)

## Two Klondike judges matched every pictured pile on two fresh Ubuntu shuffles

On two fresh 48-second Ubuntu Klondike shuffles, the original judge and the judge that also counts visible pips each read **6/6 scores and 24/24 pile ranks**. The six distinct JPEGs show the boards at 16, 32 and 48 seconds. Both judges agreed with the two terminal scores from the practice pack, **2 and 6**. The pip reader independently confirmed five numeric pile readings. [Six score pictures](benchmarks/ranked-vision/dec31/counted-card-pips-on-fresh-ubuntu-shuffles/fresh-foundations.png) · [Frozen predictions](benchmarks/ranked-vision/dec31/counted-card-pips-on-fresh-ubuntu-shuffles/prospective-predictions.json) · [Blind transcriptions](benchmarks/ranked-vision/dec31/counted-card-pips-on-fresh-ubuntu-shuffles/pictured-scores.json) · [Per-pile verification](benchmarks/ranked-vision/dec31/counted-card-pips-on-fresh-ubuntu-shuffles/prospective-result.json)

On an earlier Ubuntu board, a corner reader mistook the **2♠ for a 3**. Counting its two central pips corrected the total from seven to six. That photograph occurred in two runs, taking retrospective score agreement from **4/6 to 6/6** across four distinct cameras. On two separate recognition shuffles the new component read **38/44** numeric ranks with zero wrong calls and abstained on all **18** aces and court cards. The weights were frozen before the fresh Ubuntu games. [Earlier 2♠](benchmarks/ranked-vision/dec31/counted-card-pips-on-fresh-ubuntu-shuffles/known-two-of-spades.png) · [Retrospective scores](benchmarks/ranked-vision/dec31/counted-card-pips-on-fresh-ubuntu-shuffles/known-ubuntu.json) · [Recognition coverage](benchmarks/ranked-vision/dec31/counted-card-pips-on-fresh-ubuntu-shuffles/recognition.json) · [Fitted pip layouts](benchmarks/ranked-vision/dec31/counted-card-pips-on-fresh-ubuntu-shuffles/weights.json)

## Fitted tap timing gained a point on INTOW and lost one on SCREEN

A fitted visual timing model and a fixed cadence each delivered **35** taps after the opening on three 24-second Mac organizer games. On CATAPULT both scored **10**. On INTOW the fitted model scored **2** and the fixed cadence **1**. On SCREEN they scored **4** and **5**. The sparse parent scored zero in all three. The organizer missed zero decision slots across the nine games. The registered rule kept the fixed cadence after the SCREEN loss. [CATAPULT picture](benchmarks/ranked-vision/dec31/relative-tap-timing-on-three-titles/catapult.jpg) · [INTOW picture](benchmarks/ranked-vision/dec31/relative-tap-timing-on-three-titles/intow.jpg) · [SCREEN picture](benchmarks/ranked-vision/dec31/relative-tap-timing-on-three-titles/screen.jpg)

The fitted model changed the effective tap grids on 11, 17 and 11 occasions respectively. Shuffling the training-fold camera pictures changed 1,029 of 2,101 model choices before the evaluation. Each title contributed one previously unplayed seed. [Scores, input clocks, sources and selection](benchmarks/ranked-vision/dec31/relative-tap-timing-on-three-titles/scores.json) · [Portable weights](benchmarks/ranked-vision/dec31/relative-tap-timing-on-three-titles/weights.npz)

## Two portable mine routes played the same boards as Ranked Vision v8

On Kali, the 1,025,465-byte portable mine notebook and exact Ranked Vision v8 played five matched GGA 1.3 pairs. The independent camera referee counted revealed squares and verified three delivered hints on each Akhtar board. The Canvas overlay missed 28 decision slots, up from 15. [Paired photographs](benchmarks/ranked-vision/dec31/portable-mine-route/matched-games.png) · [Akhtar hint photographs](benchmarks/ranked-vision/dec31/portable-mine-route/pictured-hint.png) · [Camera identities](benchmarks/ranked-vision/dec31/portable-mine-route/photo-index.json)

| Matched game | Ranked Vision v8 | Portable mine route |
|---|---:|---:|
| Akhtar A | 11 | 80 |
| Joey van Ommen Canvas | 0 | 394 |
| Akhtar B | 6 | 11 |
| Fair Mines | 27 | 27 |
| Tower Guard | 1 | 1 |

The original selection rule retained v8. Both Fair Mines arms delivered the same seven specialist clicks. The 21 later reply differences at matching frames and JPEGs each had a different receipt, held state, program or remaining duration. [Original comparison](benchmarks/ranked-vision/dec31/portable-mine-route/comparison.json) · [Differing input fields](benchmarks/ranked-vision/dec31/portable-mine-route/control-timing.json)

A separate replay reproduced all 117 Fair Mines replies and 60 inherited holds with 9 actor and 3 coach releases at identical callback boundaries. Both Tower Guard players matched all 48 replies and issued zero model requests. The first replay required both inference roles per game. The follow-up checked both roles across the pair. [First replay](benchmarks/ranked-vision/dec31/portable-mine-route/first-protected-replay.json) · [Follow-up registration](benchmarks/ranked-vision/dec31/portable-mine-route/protected-registration.json)

Fresh live SDK controls passed. Fair Mines scored 80–80 and Tower Guard scored 1–1. Fair Mines recorded 70 and 70 held observations respectively. [Protected replay and live scores](benchmarks/ranked-vision/dec31/portable-mine-route/protected-comparison.json) · [Fresh score pictures](benchmarks/ranked-vision/dec31/portable-mine-route/protected-games.png) · [Pictured score counts](benchmarks/ranked-vision/dec31/portable-mine-route/visual-grade.json)

## The compact fifth specialist placed four and six cards on Ubuntu

On two fresh 48-second Ubuntu Klondike shuffles, the four-specialist player placed **0 and 0** cards on the foundations. Adding the fitted rank and suit heads raised this to **4 and 6**. The 8-bit and full-precision readers produced identical final JPEGs on both shuffles. In the 16-second 2048 control the parent, full and compact players scored **188, 188 and 188**. The compact player’s largest episode relay p95 was **109.9 ms**. The compact player passed the registered conditions for warmed GPU practice. [First shuffle](benchmarks/ranked-vision/dec31/compact-card-models-and-linux-score-reader/first-shuffle.png) · [Second shuffle](benchmarks/ranked-vision/dec31/compact-card-models-and-linux-score-reader/second-shuffle.png) · [2048 control](benchmarks/ranked-vision/dec31/compact-card-models-and-linux-score-reader/control.png) · [Scores, weights and input receipts](benchmarks/ranked-vision/dec31/compact-card-models-and-linux-score-reader/comparison.json)

The independent Linux judge used the numbered corners and central card artwork to read the foundation piles. It correctly scored **4/6** card episodes spanning **4** distinct final photographs. It recognized **4/6** occupied pile observations. The earlier artwork reader calibrated on Ubuntu scored **2/6**. Both comparisons used the independent pictured labels and the released pack referee. The compact five-specialist notebook serializes to **1,035,892 bytes**. All three players used the same controlled HTTP model on Linux. [Per-pile readings](benchmarks/ranked-vision/dec31/compact-card-models-and-linux-score-reader/two-reader-result.json) · [Earlier reader](benchmarks/ranked-vision/dec31/compact-card-models-and-linux-score-reader/artwork-result.json) · [Frozen scoring rule](benchmarks/ranked-vision/dec31/compact-card-models-and-linux-score-reader/judge-registration.json) · [Player sources and clocks](benchmarks/ranked-vision/dec31/compact-card-models-and-linux-score-reader/registration.json)

## Ranked Vision v8 reached 13 of 38 shards at its startup deadline

The original private v8 save logged `serving at 810s, model=starting` and raised `RuntimeError: Offline model failed to warm up by the server deadline (starting)`. The loader reached shard 5 at **232 seconds** and stopped at **13 of 38**. The five-shard forecast flags this known deadline miss retrospectively. The five-shard calibration range was 7–28 seconds. [Original Kaggle log excerpt](benchmarks/ranked-vision/dec31/ranked-vision-v8-checkpoint-readiness/v8-notebook-log.json) · [Dated loader and shard lines](benchmarks/ranked-vision/dec31/ranked-vision-v8-checkpoint-readiness/v8-loader-log.json) · [Terminal status](benchmarks/ranked-vision/dec31/ranked-vision-v8-checkpoint-readiness/v8-status.jsonl)

Across completed private saves v2–v7, the five-shard forecast had leave-one-version-out mean absolute error of **43.88 seconds**, compared with **79.67 seconds** for the historical median. The rule for the unchanged retry was sealed at **21:39:32 Eastern** before Kaggle assigned its version. At 21:44:24 Eastern, the unchanged retry was awaiting a version assignment after Kaggle reported its batch GPU capacity limit. The observed forecast and outcome for the retry require its original log. [Frozen rule and historical fits](benchmarks/ranked-vision/dec31/ranked-vision-v8-checkpoint-readiness/registration.json) · [Original v8 assessment](benchmarks/ranked-vision/dec31/ranked-vision-v8-checkpoint-readiness/known-v8.json) · [Retry status at publication](benchmarks/ranked-vision/dec31/ranked-vision-v8-checkpoint-readiness/retry-status.json)

**Linux SDK replay.** With the model held unavailable, exact v8 reproduced all **5 of 5** warmed Kaggle Fair Mines replies on the recorded pictures. The third click used two visible clues at frame 20. Parking used the no-model route after HTTP 503, then completed warmup at frame **88** after the controlled endpoint opened at frame **64**. Its first model-backed action was Enter at frame 112. Both runs used released GGA SDK 1.3 on Ubuntu x86-64. The observations and receipts were recorded, and the model replies came from a controlled HTTP service. [Fair Mines frame 20](benchmarks/ranked-vision/dec31/ranked-vision-v8-checkpoint-readiness/fair-mines-frame20.jpg) · [SDK measurements](benchmarks/ranked-vision/dec31/ranked-vision-v8-checkpoint-readiness/linux-replay.json) · [Fair Mines callback trace](benchmarks/ranked-vision/dec31/ranked-vision-v8-checkpoint-readiness/fair-mines-trace.jsonl) · [Parking readiness and callback trace](benchmarks/ranked-vision/dec31/ranked-vision-v8-checkpoint-readiness/parking-trace.jsonl)

## A fitted Linux model reproduced seven post-win restarts

A compact model fitted on **11 earlier photographs** answered **9** actor requests from the four-specialist player on Ubuntu. It delivered **7 clicks** on the pictured New game button used by warmed Flash-Next. The previous Linux service delivered **0**. On both fresh Fair Mines seeds the first restart followed a visible win. Six post-click photographs showed a fresh board. [Original camera after delivery](benchmarks/ranked-vision/dec31/linux-model-replies-after-a-pictured-win/cleared-board.jpg) · [Click and camera identities](benchmarks/ranked-vision/dec31/linux-model-replies-after-a-pictured-win/restart-witnesses.json)

The original Linux service, fitted service and numbered Kaggle GPU all scored **80, 80 and 8** on the two minefields and Echo Vault. Both Linux services had zero capped score error. The registered score rule retained the original service. The fitted HTTP response took **57–62 ms p95** on the minefields. [Three-way scores, active programs and timing](benchmarks/ranked-vision/dec31/linux-model-replies-after-a-pictured-win/comparison.json) · [Earlier numbered training examples](benchmarks/ranked-vision/dec31/linux-model-replies-after-a-pictured-win/fit.json) · [Frozen conditions](benchmarks/ranked-vision/dec31/linux-model-replies-after-a-pictured-win/registration.json)

## Two eligible game briefs account for the four-specialist practice forecast

Ubuntu reproduced the forecast for the next 16-game, 60-second v8 Kaggle practice panel. Fair Mines and Echo Vault activate the added specialists. On two earlier warmed boards each, v8 achieved **80/80** safe cells and **8/32** rounds on the released practice references. Using those readings on the two eligible titles and the earlier v5 Kaggle readings on the other 14 gives **0.1877–0.2441**. The prior v5 panel measured **0.1123–0.1687**. The width comes from the Cavebots survival counter. The forecast uses four published games and twelve substitutes. [Sources, seeds and predictions](benchmarks/ranked-vision/dec31/practice-forecast-on-eligible-briefs/forecast.json) · [Earlier numbered GPU game measurements](benchmarks/ranked-vision/dec31/six-warmed-four-specialist-comparisons/games.json)

Ubuntu independently reproduced the original bytes and rejected a reused seed, an altered scoring reference and a different participant source. The registered comparison also applies the Ubuntu player difference on just the eligible briefs. The new numbered v8 practice result will measure forecast error. [Native Linux checks](benchmarks/ranked-vision/dec31/practice-forecast-on-eligible-briefs/linux-check.json) · [Forecast implementation](benchmarks/ranked-vision/dec31/practice-forecast-on-eligible-briefs/routed_forecast.py)

## Matching Kaggle’s Mesa revision reproduced eight more input arrivals

Switching Ubuntu from Mesa package revision .04.5 to Kaggle’s .04.4 increased exact input arrivals from **236 to 244 of 348**. Both matched **21 of 38** active programs on the grid where Kaggle applied them. The same 120 of 240 pre-input JPEGs matched across hosts. Both Ubuntu runs scored **132** on 2048 against Kaggle’s **176**. The test used the same browser, player, seeds and organizer with each signed renderer revision. [Per-game scores, pictures and input clocks](benchmarks/ranked-vision/dec31/matched-mesa-revision-on-ubuntu/comparison.json) · [Browser library fingerprints](benchmarks/ranked-vision/dec31/matched-mesa-revision-on-ubuntu/packages.json)

On a fresh 2048 board the two Linux renderers scored **104**, matched all 20 active programs, and produced byte-identical JPEGs on 58 of 59 decision frames. The earlier board had different starting tiles. [Fresh opening photograph](benchmarks/ranked-vision/dec31/matched-mesa-revision-on-ubuntu/opening.jpg) · [Board and camera fingerprints](benchmarks/ranked-vision/dec31/matched-mesa-revision-on-ubuntu/holdout-board.json) · [Registered conditions](benchmarks/ranked-vision/dec31/matched-mesa-revision-on-ubuntu/registration.json)

## Thirty-five taps scored on two held-out one-button games

A class-balanced visual head recovered **2 of 597** accepted taps on two games held out of its fit. The sparse parent recovered **26 of 597**. On two new CATAPULT seeds and two INTOW seeds, the fitted head, the sparse parent and the frequency-matched clock control each scored zero. [Fitted decisions, original camera identities and delivered inputs](benchmarks/ranked-vision/dec31/tap-rate-and-unseen-games/measurements.json)

A separate 24-second test sent **35** additional taps on the second seed of each game. CATAPULT scored **10** and INTOW scored **3**. The sparse parent scored zero on both, with two and zero post-opening taps respectively. Both high-rate runs matched the opening pictures and missed zero slots. [CATAPULT score](benchmarks/ranked-vision/dec31/tap-rate-and-unseen-games/catapult-2.jpg) · [INTOW score](benchmarks/ranked-vision/dec31/tap-rate-and-unseen-games/intow-2.jpg) · [Activity intervention and independent seeds](benchmarks/ranked-vision/dec31/tap-rate-and-unseen-games/rate-registration.json)

## The fitted stock reader added one card on each of two shuffles

A fitted model for the stock and waste piles added one foundation card on each of two fresh 48-second Klondike shuffles. The scores rose from **8 to 9** and **6 to 7**. On the second board the player recycled the stock twice. Both players reached **360** on the 2048 control with identical action traces and final photographs. All six Mac organizer episodes used controlled model replies. [Stock after the two recycle actions](benchmarks/ranked-vision/dec31/fitted-stock-and-waste-reader/recycles.jpg) · [Scores, matched inputs and timings](benchmarks/ranked-vision/dec31/fitted-stock-and-waste-reader/comparison.json)

Both the fitted ridge reader and the nearest-image control identified **154/154** reviewed pile crops. The previous rule identified **149/154** and abstained five times. The pictured recycle icon was identical across fit and evaluation shuffles. [Recognition results and original image identities](benchmarks/ranked-vision/dec31/fitted-stock-and-waste-reader/recognition.json) · [Registered player weights and seeds](benchmarks/ranked-vision/dec31/fitted-stock-and-waste-reader/release.json)

## Recognizing the flag after a minefield hint raised one board from 1 to 78

On three new 18-second boards from Faisal Akhtar’s Minesweeper, the previous player revealed **63, 79 and 1** safe cells. Checking a newly displayed flag against the reference at the foot of the board raised the last score to **78/80**. A fitted flag classifier reached the same three scores. The registered comparison selected the direct visual reference. [Last board at 78](benchmarks/ranked-vision/dec31/confirming-mine-hints-from-the-visible-flag/scored-board.jpg) · [Photograph after the hint](benchmarks/ranked-vision/dec31/confirming-mine-hints-from-the-visible-flag/flagged-cell.jpg) · [Scored games and confirmed inputs](benchmarks/ranked-vision/dec31/confirming-mine-hints-from-the-visible-flag/comparison.json)

Both variants confirmed four pictured hints. The original player confirmed zero. The nine x86 Kali episodes logged **801** delivered programs, **792** acknowledged follow-ups and **0** missed decision slots. The judge reconciled the production confirmations against the original frames after finding that its optional observer had attached after SDK callback registration. [Selection rule, sources and seeds](benchmarks/ranked-vision/dec31/confirming-mine-hints-from-the-visible-flag/registration.json) · [Fitted model](benchmarks/ranked-vision/dec31/confirming-mine-hints-from-the-visible-flag/fit.json) · [Reconciliation code](benchmarks/ranked-vision/dec31/confirming-mine-hints-from-the-visible-flag/reconcile.py)

## Fitted card readers placed seven and five foundation cards on Ubuntu

On two fresh 48-second Ubuntu Klondike shuffles, the privately qualified mine-and-memory player placed **0 and 0** cards on the foundations. Adding fitted rank and suit heads raised these scores to **7 and 5**. Both players scored **172** on the protected 16-second 2048 board. The independent readings of all six final photographs agreed with the released pack referee. [First shuffle](benchmarks/ranked-vision/dec31/linux-fitted-card-and-puzzle-ensemble/first-shuffle.png) · [Second shuffle](benchmarks/ranked-vision/dec31/linux-fitted-card-and-puzzle-ensemble/second-shuffle.png) · [2048 score](benchmarks/ranked-vision/dec31/linux-fitted-card-and-puzzle-ensemble/protected.png)

The fitted ensemble’s highest relay p95 was **111.5 ms**. Its inputs had zero refusals, drops or replacements. The v7 parent recorded 14 program replacements across its two card games. Linux used a shared controlled HTTP model. The prospective Kaggle comparison uses the same seeds and fitted card weights with a v5 parent and warmed Flash-Next. Its two forecasts use earlier Mac boards and the matched Ubuntu boards respectively. [Scores, timing and verified moves](benchmarks/ranked-vision/dec31/linux-fitted-card-and-puzzle-ensemble/comparison.json) · [Source-bound forecast](benchmarks/ranked-vision/dec31/linux-fitted-card-and-puzzle-ensemble/forecast.json) · [Kaggle state after the forecast](benchmarks/ranked-vision/dec31/linux-fitted-card-and-puzzle-ensemble/pending.json)

## Fitted mine clues transferred to a 600-cell Canvas board

On a 26-second board from Joey van Ommen’s Canvas Minesweeper, the original fitted player revealed **0/525** safe cells. Adapting its camera geometry and glyph reading raised that to **294/525** using deductions from overlapping clues. A version that also checked exact mine placements reached **292/525**. The two variants made 36 and 34 such deductions. All three shared the original fitted clue weights and saw the same opening. [Scored photograph](benchmarks/ranked-vision/dec31/independent-minefields-and-fitted-clues/canvas-score.jpg) · [Scores, seed, timing and moves](benchmarks/ranked-vision/dec31/independent-minefields-and-fitted-clues/comparison.json)

On two Faisal Akhtar boards all three players revealed **1/80** safe cells. The adapted players sent the hint click, then failed to recognize the flag it revealed. The study used x86 Kali, three held-out seeds across two previously examined implementations, and controlled model replies. [Flag after the hint](benchmarks/ranked-vision/dec31/independent-minefields-and-fitted-clues/hint-on-akhtar.jpg) · [Frozen comparison and fixture sources](benchmarks/ranked-vision/dec31/independent-minefields-and-fitted-clues/registration.json)

## An earlier Linux-to-GPU score correction reduced forecast error on six fresh puzzle boards

While Kaggle was running, the Linux judge recorded forecasts for 6 new boards across 4 familiar titles. It used one earlier Linux board per title and the corresponding warmed Kaggle score. All twelve player outcomes use the registered community references. Mean absolute error on the capped practice scale was **0.1430** using Linux alone and **0.0805** using the preregistered half correction. The full correction, registered as a sensitivity check, scored **0.0180**. Each title carries equal weight. [Forecasts and errors for each seed and player](benchmarks/ranked-vision/dec31/prospective-linux-puzzle-calibration/previous-board-errors.json) · [Forecast timing and method](benchmarks/ranked-vision/dec31/prospective-linux-puzzle-calibration/registration.json) · [Numbered GPU result](benchmarks/ranked-vision/dec31/prospective-linux-puzzle-calibration/numbered-receipt.json)

The half correction changed the error on Fair Mines. It predicted the win or tie on **6/6** pairs. Direct Linux scored **6/6** on the same comparison. The official leaderboard includes twelve hidden titles. [Running status after registration](benchmarks/ranked-vision/dec31/prospective-linux-puzzle-calibration/running-at-registration.json) · [Archived completion timestamp](benchmarks/ranked-vision/dec31/prospective-linux-puzzle-calibration/completed.json)

## Two minefields and two memory boards tested four fitted specialists on Kaggle

Kaggle’s offline GPU ran Ranked Vision v6 and the four-specialist player on six matched 60-second boards with Flash-Next warm. On Fair Mines the two boards went 46 to 80 and 35 to 80 safe cells. Echo Vault went 0 to 8 and 0 to 8 rounds. Tower Guard went 1 to 1 waves and Glitched 15 went 15 to 15 correctly placed tiles. The registered rule selected **the four-specialist player**. The capped mean gain on the four mine and memory boards was **119/320**. [Original frames, delivered inputs and scores](benchmarks/ranked-vision/dec31/six-warmed-four-specialist-comparisons/games.json) · [Frozen selection rule and seeds](benchmarks/ranked-vision/dec31/six-warmed-four-specialist-comparisons/registration.json) · [Numbered GPU completion](benchmarks/ranked-vision/dec31/six-warmed-four-specialist-comparisons/collection.json)

## Ubuntu llvmpipe reproduced Kaggle's first two 2048 pictures and frame-12 decision

The same R50 notebook played six registered 12-second games on x86 Ubuntu and numbered Kaggle CPU. Ubuntu and Kaggle delivered byte-identical 2048 JPEGs at frames **4 and 8**. Both issued **skip at frame 12** and the organizer acknowledged that program at effect grid 16. The two frame-12 JPEGs differed by 0.916008 per RGB channel on the 0–255 scale. Ubuntu scored **132** and Kaggle scored **176**. [Original 2048 opening hashes and input receipts](benchmarks/ranked-vision/dec31/ubuntu-r50-renderer-control/g2048-original-witness.json) · [2048 pixel errors and scores](benchmarks/ranked-vision/dec31/ubuntu-r50-renderer-control/g2048-frame12.json)

Ubuntu matched **120/240** pre-input JPEGs and **124/354** decision JPEGs byte for byte. It matched **322/348** programs on their exact effect grid, including **21/38** active programs. It reproduced 4/5 readable raw scores and 5/6 normalized scores. On the same 239 pre-input images across all four runs, mean RGB error against Kaggle was 0.349818 for Kali AMD, 0.077182 for Kali llvmpipe and 0.024839 for Ubuntu llvmpipe. The six games use provisional community references. [Six-game scores, clocks and camera errors](benchmarks/ranked-vision/dec31/ubuntu-r50-renderer-control/comparison.json) · [Common camera grids across four runs](benchmarks/ranked-vision/dec31/ubuntu-r50-renderer-control/common-camera-grids.json)

Both browsers reported Chromium `148.0.7778.96`, ANGLE Mesa `25.2.8` llvmpipe and LLVM `20.1.2`. Ubuntu used Mesa package revision `0ubuntu0.24.04.5` and Kaggle used `0ubuntu0.24.04.4`. A separate pointer browser study overlapped Ubuntu's run. At the recorded sample the host had one-minute load 2.25 on 8 logical CPUs and 20.3 GiB available memory. [Runtime and concurrent workload](benchmarks/ranked-vision/dec31/ubuntu-r50-renderer-control/runtime-overlap.json) · [Frozen sources](benchmarks/ranked-vision/dec31/ubuntu-r50-renderer-control/registration.json) · [Numbered Kaggle CPU reference](benchmarks/ranked-vision/dec31/ubuntu-r50-renderer-control/numbered-reference.json)

## A fitted Linux judge recognized a minefield loss, restart and win

The Linux judge learned three printed states from 13 photographs on an earlier numbered Kaggle GPU board and two original Mac templates. On two different Ubuntu boards, it read all **11 distinct labeled JPEGs** correctly, covering eight playing, two won and one lost. Three photographs occurred in more than one player’s run, giving 14 observations across four episodes. The earlier Mac templates abstained on all 14. The new reader used the same 0.80 overlap threshold and 0.12 margin. Ubuntu 24.04.5 x86-64 and macOS reproduced the same model and evaluation bytes. [Coverage and photograph hashes](benchmarks/ranked-vision/dec31/linux-mine-status-transfer/linux.json) · [Five fitted templates and training pictures](benchmarks/ranked-vision/dec31/linux-mine-status-transfer/model.json) · [Ubuntu runtime](benchmarks/ranked-vision/dec31/linux-mine-status-transfer/ubuntu-verification.json)

On the first board the fitted player clicked New game at frame **72**. The organizer applied the click at **76**, the reader saw a clean board at **79**, and the next action took effect at **84**. The player finished at **80 safe cells**. Its parent finished at **16**. The known failure on this Linux board prompted the change. [Three photographed states](benchmarks/ranked-vision/dec31/linux-mine-status-transfer/restart.png) · [Original camera identities](benchmarks/ranked-vision/dec31/linux-mine-status-transfer/figure-sources.json) · [Fit and evaluation registration](benchmarks/ranked-vision/dec31/linux-mine-status-transfer/registration.json)

Before Kaggle accepted the private restart rehearsal, we froze a second practice forecast using the earlier midpoint rule. It estimates **48** safe cells for the parent on the first board, with observed endpoints 16 and 80. The fitted player’s forecast is **80**. Both methods forecast **80/80** on the other minefield and **8/8** on Echo Vault. The held-out numbered GPU result will measure the error. [Frozen forecasts](benchmarks/ranked-vision/dec31/linux-mine-status-transfer/shadow-forecast.json) · [Pending-status witness](benchmarks/ranked-vision/dec31/linux-mine-status-transfer/status-after-forecast.json)

## Kali llvmpipe reduced camera error and tied AMD on practice scores

Two fresh x86 Kali runs used the same R50 notebook, six seeds, Chromium `148.0.7778.96` and 12-second organizer clocks. The default used ANGLE AMD Radeon. Forcing ANGLE llvmpipe reduced mean per-channel RGB error against numbered Kaggle CPU from **0.349818 to 0.077182** on 239 shared pre-input images, a 78% reduction. Across all 351 common decision images, the error fell from 1.594421 to 0.435715 on the 0–255 scale. Exact JPEG matches were zero for both profiles. [Frozen experiment](benchmarks/ranked-vision/dec31/kali-r50-renderer-profile/registration.json) · [Per-game pixel errors and platform versions](benchmarks/ranked-vision/dec31/kali-r50-renderer-profile/comparison.json) · [Numbered Kaggle CPU reference](benchmarks/ranked-vision/dec31/kali-r50-renderer-profile/numbered-reference.json)

Both Kali runs matched **310/345** programs on the same verified effect grid, including **16/36** active programs. Each matched 4/5 available raw scores and 5/6 normalized scores. Both scored **152** on 2048 against **176** on Kaggle. That was the only title with a positive normalized score. Episode wall time across six games was 75.6 seconds on AMD and 114.5 seconds in software. The six titles use provisional community references. [Scores and applied input clocks](benchmarks/ranked-vision/dec31/kali-r50-renderer-profile/comparison.json)

The AMD callback sent ArrowLeft at 2048 decision frame 12. Kaggle sent skip. The software run missed that grid and applied its first input at frame 16. AMD and Kaggle applied their first inputs at frame 8. Kali used Mesa `26.1.6-1` and LLVM `21.1.8` in software. Kaggle used Mesa `25.2.8` and LLVM `20.1.2`. [2048 camera hashes, issued programs and following receipts](benchmarks/ranked-vision/dec31/kali-r50-renderer-profile/g2048-frame12.json) · [Study command](benchmarks/ranked-vision/dec31/kali-r50-renderer-profile/linux_render_profile.py)

## Three fresh minefields reached 80 cells with all three fitted players

Two fitted minefield players counted the possible mine placements around the printed clues. One also read the total number of mines from the screen. On three fresh 32-second Fair Mines boards the existing fitted restart player and both variants each revealed **80 safe cells** on every seed. All nine runs recorded zero terminal losses. On the 12-second Echo Vault control each player completed two rounds and delivered the same programs. The local and total-aware solvers contributed to **15 and 18 decisions**, respectively. The registered score and loss criteria retained the existing fitted restart player. These x86 Ubuntu organizer trials used controlled general-model replies. [Twelve scores, clocks and applied programs](benchmarks/ranked-vision/dec31/mine-frontier-three-fresh-boards/comparison.json) · [Frozen player sources, seeds and selection](benchmarks/ranked-vision/dec31/mine-frontier-three-fresh-boards/registration.json)

In a separate recording from an earlier 27-cell loss, the player guessed at (331, 242). The pictured clues allowed **2 of 1,024** tested placements. Cell (151, 242) was clear in both, and both candidate solvers selected it from that original JPEG. [Original issuing camera](benchmarks/ranked-vision/dec31/mine-frontier-three-fresh-boards/earlier-loss.jpg) · [Clue equations and enumeration](benchmarks/ranked-vision/dec31/mine-frontier-three-fresh-boards/proof.json)

## The first differing 2048 move followed the current camera in eight SDK replays

On the six-title R50 practice panel, x86 Kali delivered **17 of 38** Kaggle non-skip programs on their exact applied grid. Another **6** identical programs occurred one decision slot early or late. All 6 came from 2048. The checker pairs full programs in order and uses each delivery once. On the sixteen-title panel Linux matched **146 of 175** on the exact grid. The other 29 came from Asteroid Capitalist and none matched on an adjacent grid. [Six-title programs and shifted frames](benchmarks/ranked-vision/dec31/first-2048-camera-and-program-alignment/six-titles.json) · [Counts for all sixteen titles](benchmarks/ranked-vision/dec31/first-2048-camera-and-program-alignment/sixteen-titles.json)

The first differing 2048 decision occurred at **frame 12**, 0.6 seconds into the game. We replayed the registered R50 notebook eight times through the released SDK on the Mac, independently switching the two earlier decision pictures, the current picture and the receipt source. Every Kali frame-12 picture produced **ArrowLeft** and every Kaggle picture produced **skip**. All eight runs reproduced the two preceding decisions. The recorder retained the decision JPEGs. The probe supplied empty intervening frame strips and an idle held state in every run. The original 12-second host scores were 184 and 176. [Linux frame 12](benchmarks/ranked-vision/dec31/first-2048-camera-and-program-alignment/local-frame-12.jpg) · [Kaggle frame 12](benchmarks/ranked-vision/dec31/first-2048-camera-and-program-alignment/kaggle-frame-12.jpg) · [Original programs and clocks](benchmarks/ranked-vision/dec31/first-2048-camera-and-program-alignment/probe-registration.json) · [Eight callback replies](benchmarks/ranked-vision/dec31/first-2048-camera-and-program-alignment/callback-replies.json)

## One fallback program changed a Linux Fair Mines replay from 80 cells to 29

On the 60-second Fair Mines seed from Kaggle's numbered three-reader rehearsal, both original fitted players lost with **29 cells** revealed. At grid **112** the offline GPU player sent a click to the pictured New game button. The controlled Linux fallback sent a pointer sequence near the title. We replayed both choices on an x86 Ubuntu host with the stock organizer and the rest of the GPU inputs fixed. The original GPU program scored **80**. Substituting the Linux program scored **29**. Each replay delivered **121/121** active programs on its registered grids. [Scores, applied programs and referee states](benchmarks/ranked-vision/dec31/linux-fair-mines-restart-replay/measurement.json) · [Two original board pictures at ten seconds](benchmarks/ranked-vision/dec31/linux-fair-mines-restart-replay/boards-at-10-seconds.png)

Before the next non-skip fallback program, the original restart returned to play at the referee's frame **118** and reached **72** cells. The substitute stayed on the loss board throughout that interval. Ubuntu also reproduced **4/4** original 60-second raw scores across the two captured players and both input sources. These are replays of recorded actions on one known board. New-board prediction has a separate frozen comparison. [Original scores and replayed scores](benchmarks/ranked-vision/dec31/linux-fair-mines-restart-replay/matched-scores.json) · [Frozen study](benchmarks/ranked-vision/dec31/linux-fair-mines-restart-replay/registration.json)

## Linux and Kaggle CPU compared the same R50 notebook on six practice games

On a numbered Kaggle CPU rehearsal, the x86 Linux judge reproduced **4 of 5** available raw counters and **5 of 6** normalized scores. The Mac had the same counts. The only positive normalized score came from 2048. Both local hosts scored **184** against Kaggle's **176**. Canvas Cruiser stayed at its menu. All 18 episodes used the same R50 player, seeds and 12-second clocks. [Per-game scores and clocks](benchmarks/ranked-vision/dec31/six-title-linux-cpu-forecast/three-host-comparison.json) · [Forecast before Kaggle finished](benchmarks/ranked-vision/dec31/six-title-linux-cpu-forecast/forecast-timing.json)

Across 348 common grid acknowledgements, Linux matched Kaggle's program and execution frame 306 times and the Mac matched 313 times. Among the 38 non-skip programs, those counts were 17 and 18. The six independent practice titles use provisional scoring references. [Linux input timings](benchmarks/ranked-vision/dec31/six-title-linux-cpu-forecast/comparison-linux.json) · [Mac input timings](benchmarks/ranked-vision/dec31/six-title-linux-cpu-forecast/comparison.json) · [Numbered archive receipt](benchmarks/ranked-vision/dec31/six-title-linux-cpu-forecast/collection.json) All three hosts applied the first 2048 ArrowDown at grid **8**. The browser had rendered **5**, **6**, and **7** frames on Mac, Linux, and Kaggle when that reply arrived. The earlier report used rendered arrival to count input effects. [Original SDK receipts and field definitions](benchmarks/ranked-vision/dec31/six-title-linux-cpu-forecast/sdk-clocks.json)

## Three fitted readers won three warmed Kaggle games, and Linux forecast all four outcomes

On Kaggle's offline GPU, a player with three fitted readers raised Fair Mines from **29 to 80** safe cells, Echo Vault from **0 to 8** rounds and Glitched 15 from **4 to 15** correctly placed tiles. Both players reached wave **1** on Tower Guard, where they delegated to Ranked Vision v5. The mean gain across the four familiar practice titles was **0.284375** at the registered practice references. The trial used one new board per title and one shared Flash-Next startup. [Scores, moves and model responses](benchmarks/ranked-vision/dec31/warmed-three-readers-and-linux-forecast/gpu-games.json) · [Source and selection](benchmarks/ranked-vision/dec31/warmed-three-readers-and-linux-forecast/selection.json)

The x86 Linux judge recorded its prediction while the numbered GPU trial was running. It predicted **4 of 4** raw win-or-tie outcomes and **4 of 4** capped outcomes. It matched **5 of 8** raw scores and had mean absolute error **0.15625** on the capped scale. Linux used controlled model replies. Identical seeds produced byte-identical first decision pictures on **0 of 4** boards across hosts. [Forecast as recorded](benchmarks/ranked-vision/dec31/warmed-three-readers-and-linux-forecast/forecast.json) · [Kaggle status at forecast time](benchmarks/ranked-vision/dec31/warmed-three-readers-and-linux-forecast/pending-witness.json) · [Errors for all eight scores](benchmarks/ranked-vision/dec31/warmed-three-readers-and-linux-forecast/settlement.json)

## A model fitted on 32 shots reached hole six on two fresh Comet Golf boards

A camera model fitted to 32 acknowledged practice shots scored **25 and 24** on two fresh Comet Golf boards. Geometric aim scored **10 and 5**, and cold Ranked Vision v5 scored **0 and 0**. Each player had 32 seconds from the same opening picture on each seed. The fitted player reached hole six on both boards. The second geometric run spent longer between decisions. All six runs used local organizer play with Flash-Next held cold. [Six terminal scores and hole numbers](benchmarks/ranked-vision/dec31/fitted-comet-golf/final-scores.png) · [Points, timing and acknowledged inputs](benchmarks/ranked-vision/dec31/fitted-comet-golf/comparison.json)

The model learned how far the ball traveled after a click and how its path curved near a planet. The localizer and the simpler color reader each found both pictured objects in all ten opposite-seed test pictures. The fitted player's gameplay result qualified it for a fresh warmed practice comparison. The two evaluation seeds came from a title already used for fitting. [Model fit and held-out errors](benchmarks/ranked-vision/dec31/fitted-comet-golf/fit.json) · [Registered comparison](benchmarks/ranked-vision/dec31/fitted-comet-golf/registration.json)

## A fitted loss-message reader restarted two lost boards and preserved a live board

The four-specialist player revealed **27** and **16** safe cells on two fresh 48-second Fair Mines boards. Adding a fitted reader for the loss message and New Game button raised these scores to **30** and **79**. Its two restart clicks came from pictures that independently showed terminal boards. After each click the referee observed a playing board at zero before the next effective input. The geometry-only player also clicked New Game on a playing board at **79** cells. All three players finished **3** rounds on the Echo Vault control. These local organizer games ran with the general model held cold. The fitted reader advanced to a warm comparison. [Exact loss picture](benchmarks/ranked-vision/dec31/loss-message-restart/lost-board.jpg) · [Active board with the same button](benchmarks/ranked-vision/dec31/loss-message-restart/active-board.jpg) · [Scores, input frames and matched camera witnesses](benchmarks/ranked-vision/dec31/loss-message-restart/frame-aligned.json)

The first judge used the most recent score poll before each click. The corrected audit matched the issuing JPEG to an independently graded photograph from the same seed. It kept unmatched pictures unresolved. [Original comparison](benchmarks/ranked-vision/dec31/loss-message-restart/original-comparison.json) · [Preregistered selection rule](benchmarks/ranked-vision/dec31/loss-message-restart/registration.json) · [Model fit](benchmarks/ranked-vision/dec31/loss-message-restart/training.json)

## Two fitted puzzle readers gained 52 safe cells and eight memory rounds on Kaggle

On Kaggle's offline GPU, Ranked Vision v5 revealed **28** safe cells on Fair Mines. Adding the fitted mine and memory readers raised that to **80**. On Echo Vault the two players completed **0** and **8** rounds. Both reached wave **1** on Tower Guard, where the fitted player delegated to v5. Flash-Next was ready before the matched 60-second games. The original cameras and receipts verified the scores, starting boards and protected inputs. [Numbered practice scores and timing](benchmarks/ranked-vision/dec31/warmed-mine-and-memory-readers/camera-audit.json) · [Player fingerprints and selection](benchmarks/ranked-vision/dec31/warmed-mine-and-memory-readers/selection.json)

The mean gain was **0.300** across these three practice games using community bot references. The comparison used one seed per title. Kaggle's ranked score averages sixteen games. [Per-game differences and references](benchmarks/ranked-vision/dec31/warmed-mine-and-memory-readers/comparison.json)

## A fitted price reader recovered the cost of a purchase on two Linux game boards

On two fresh Penguin Clicker boards the fitted player bought a worker for one fish. Through the first 18 contacts, buying left the player **2 and 4 fish ahead** of repeated catching. The purchase had covered its price and the missed catch within four seconds on each board. Both same-seed reruns reproduced **84 and 78 passive fish** over the 60-second clock. [Offer on screen](benchmarks/ranked-vision/dec31/portable-purchase-prices/before-purchase.jpg) · [Worker and new price after release](benchmarks/ranked-vision/dec31/portable-purchase-prices/after-purchase.jpg) · [Price reader fitting](benchmarks/ranked-vision/dec31/portable-purchase-prices/font-fit.json)

The first full-clock trials scored **377 vs. 297** and **365 vs. 294** gross catches, fitted player first. The arms’ input timing diverged after the matched opening in the first trials and in the reruns. The registered comparison retained v5. On Quick Click both arms scored zero. Orchard Keeper delegated to v5 and also scored zero. All eleven Linux organizer episodes used controlled model replies. [Per-game scores, delivery and retests](benchmarks/ranked-vision/dec31/portable-purchase-prices/scores-and-contacts.json) · [Registered schedule](benchmarks/ranked-vision/dec31/portable-purchase-prices/registered-linux-games.json) · [Retest rule](benchmarks/ranked-vision/dec31/portable-purchase-prices/retest-rule.json)

## Four fitted game specialists played together, and the GPU judge compared the two ranked entries

With Flash-Next held cold on the Mac, three players each played the same five boards. The four-specialist player revealed **37 safe cells** on Fair Mines and completed **5 rounds** on Echo Vault. The fitted tile-and-landing player in private Ranked Vision v6 scored zero on both. The three-puzzle player matched both scores. On Bridge the Gap the four-specialist player and v6 each scored **3** and the three-puzzle player scored **0**. All three placed **15 tiles** on Glitched 15 and scored **1** on Tower Guard. All five opening pictures matched within each comparison. The registered rule selected the four specialists for a warm GPU comparison. [Original scores, game clocks and delivery](benchmarks/ranked-vision/dec31/four-specialists-and-v5-judge/five-games.json) · [Participant identities and selection rule](benchmarks/ranked-vision/dec31/four-specialists-and-v5-judge/four-specialist-registration.json)

Kaggle’s offline GPU ran the exact 0.342 entry, Ranked Vision v2, and the submitted v5 on the same 16 one-minute games with Flash-Next ready. V5 missed **18** decision slots and v2 missed **1,259**. The four published games tied on their recorded values. The twelve substitute games changed the mean by **-0.007740**. Applying that change to v2’s official 0.342 gives **0.334260** under the assumption that the hidden games change by the same amount. The comparison finished after submission and before Kaggle returned a score. The competition allows ten minutes per game and supplies its own hidden titles and reference scores. [Two measured hypotheses and per-game inputs](benchmarks/ranked-vision/dec31/four-specialists-and-v5-judge/v2-v5-judge.json) · [Numbered GPU receipts](benchmarks/ranked-vision/dec31/four-specialists-and-v5-judge/gpu-runs.json) · [Pending ranked receipt](benchmarks/ranked-vision/dec31/four-specialists-and-v5-judge/pending-v5.json)

## Kaggle tested two local landing forecasts and a fitted combination

Two 30-second Bridge the Gap boards compared the fitted landing player with Ranked Vision v5. The Mac forecast **19/3 and 13/0** and x86 Linux forecast **12/3 and 8/0**, giving fitted/v5 raw points in each pair. Both forecasts preceded the private Kaggle request. Kaggle CPU scored **12/3 and 8/0** with both players held cold. [Rendered score and input receipts](benchmarks/ranked-vision/dec31/held-out-landing-forecasts/kaggle-games.json) · [Linux predictions](benchmarks/ranked-vision/dec31/held-out-landing-forecasts/linux-forecast.json) · [Mac predictions](benchmarks/ranked-vision/dec31/held-out-landing-forecasts/mac-forecast.json) · [Kaggle save](benchmarks/ranked-vision/dec31/held-out-landing-forecasts/numbered-save.json)

A predictor fitted on 26 matched episodes from five other games gave the Mac 36.5% of the raw forecast and Linux the rest. Its four predictions were frozen while Kaggle was still running. Mean absolute error was **3.00** points for Mac, **0.00** for Linux and **1.10** for the blend. The practice reference caps at three points per board. [Held-out errors and capped scores](benchmarks/ranked-vision/dec31/held-out-landing-forecasts/held-out.json) · [Fitted weights and title sensitivity](benchmarks/ranked-vision/dec31/held-out-landing-forecasts/weights.json) · [Kaggle status after freezing](benchmarks/ranked-vision/dec31/held-out-landing-forecasts/pending-receipt.json)

On the local Linux run, the grader verified every callback through the final decision, including a successful pregame health check and the imposed in-game unavailability. Four complete traces passed and seven altered controls failed. A second labeled-field reader recovered readings when OCR added punctuation before “Highest.” [Original Linux score photographs](benchmarks/ranked-vision/dec31/held-out-landing-forecasts/linux-score-crops.jpg) · [Trace checks](benchmarks/ranked-vision/dec31/held-out-landing-forecasts/cold-trace-checks.json)

On the first Kaggle board the original whole-line reader recorded peaks of 8 and 1. The final pictures show 12 and 3. After the run I corrected the grader to check both camera readers for a later confirmed peak before comparing with the organizer. The same grader reproduced the previously frozen Linux forecast. [Four final Kaggle counters](benchmarks/ranked-vision/dec31/held-out-landing-forecasts/kaggle-score-crops.png) · [Both readers and original JPEG identities](benchmarks/ranked-vision/dec31/held-out-landing-forecasts/kaggle-reader-audit.json)

## Which games exercise the fitted specialists in Ranked Vision?

Kaggle completed private Ranked Vision **v6** on its offline RTX PRO 6000. All **56 notebook cells** matched the player with fitted tile and landing models. The packaged Flash-Next answered both color checks. The two new specialists were eligible on **0 of 16** local judge briefs and **2 of 54** Open Jam briefs, Bridge the Gap and Glitched 15. V6 reproduced v5’s opening command on all sixteen recorded judge pictures. [Private GPU receipt](benchmarks/ranked-vision/dec31/specialist-brief-coverage/v6-save.json) · [Per-title coverage](benchmarks/ranked-vision/dec31/specialist-brief-coverage/coverage.json) · [V6 opening actions and cameras](benchmarks/ranked-vision/dec31/specialist-brief-coverage/landing_and_tiles.json)

Adding the minefield and memory readers reached **two** of the sixteen judge titles. With Flash-Next held cold, the four-specialist player clicked a cell on Fair Mines and pressed Enter on Echo Vault. V5 skipped both opening frames. The other fourteen commands agreed. The 54 Open Jam briefs yielded the same two eligible titles for both ensembles. These measurements cover written eligibility and first-frame decisions. A local aggregate drawn from the sixteen games cannot directly test the new tile or landing policy. [Four-specialist actions](benchmarks/ranked-vision/dec31/specialist-brief-coverage/four_specialists.json) · [Submitted v5 actions](benchmarks/ranked-vision/dec31/specialist-brief-coverage/v5.json) · [Evaluator](benchmarks/ranked-vision/dec31/specialist-brief-coverage/brief_coverage.py)

## Two fitted readers placed 15 tiles on a fresh Kaggle GPU board

On a fresh Glitched 15 shuffle, Ranked Vision v5 placed **2** tiles and v5 with fitted digit and whole-label readers placed **15**. The reference-capped game score rose from **0.25 to 1.00**. The private rehearsal ran both players on the same six two-minute openings on Kaggle's offline GPU with Flash-Next ready. The reader gained **0.126634** in mean capped score across six games. Across the other five, the mean gain was **0.001961**. [All twelve game results and delivery timings](benchmarks/ranked-vision/dec31/whole-label-gpu-transfer/scores.json) · [Numbered GPU save](benchmarks/ranked-vision/dec31/whole-label-gpu-transfer/numbered-save.json) · [Frozen selection rule](benchmarks/ranked-vision/dec31/whole-label-gpu-transfer/registration.json)

The whole-label head fitted 6,357 parameters on 7,942 rendered labels. It read 763 of 823 held-out font images correctly. The organizer log recorded 6 fitted-board confirmations. [Training and portable export](benchmarks/ranked-vision/dec31/whole-label-gpu-transfer/training.json)

## Reading the play-area edges changed the fitted landing score

On a board where the original landing controller scored 0, locating the play area inside the camera frame allowed the fitted controller to score **3**. Across two fresh 30-second boards it scored **19 and 13**. The previous landing and timing combination scored **12 and 5**, median-duration holds scored **2 and 4**, and Ranked Vision v5 scored **3 and 0**. Flash-Next was cold for every arm. The fitted player qualified for a warmed GPU comparison. [Paired organizer scores and input receipts](benchmarks/ranked-vision/dec31/inset-landing/scores.json) · [First score photograph](benchmarks/ranked-vision/dec31/inset-landing/first-score.jpg) · [Second score photograph](benchmarks/ranked-vision/dec31/inset-landing/second-score.jpg) · [52 training holds and fitted weights](benchmarks/ranked-vision/dec31/inset-landing/training.json)

The previous referee missed the labels on the wider Mac typeface. Reading the two HUD fields separately confirmed the original tap/hold, combined, v5 and placement scores of 1, 0, 1, 0. [Original JPEG identities and corrected readings](benchmarks/ranked-vision/dec31/inset-landing/first-board-audit.json)

## The fitted tile and landing player gained 0.006244 across six Kaggle GPU games

On Kaggle's offline GPU the combined fitted tile and landing player gained **0.006244** in mean reference-capped score over Ranked Vision v5 across six matched two-minute games. Bridge the Gap rose from **2 to 15** points. Glitched 15 rose from **5 to 15** correctly placed tiles. Both tile scores reached the practice reference. The registered rule selected the combined player for numbered private qualification. [Six game scores and timing](benchmarks/ranked-vision/dec31/warmed-tile-and-landing/scores.json) · [GPU and model receipt](benchmarks/ranked-vision/dec31/warmed-tile-and-landing/numbered-save.json) · [Fitted model identities and selection rule](benchmarks/ranked-vision/dec31/warmed-tile-and-landing/selection.json)

On Roads the candidate scored **584** and v5 scored **2092**. The written controls delegated to the general player in both cases. From the identical opening, v5 first issued a sequence on frame 28 and the candidate first clicked on frame 36. V5 recorded 179 model completions and 191 missed slots. The candidate recorded 92 completions and 57 missed slots. [Roads input receipts and tested routing predicates](benchmarks/ranked-vision/dec31/warmed-tile-and-landing/roads.json)

## A fitted purchase policy doubled earning power on its training game

On Quick Click a pictured 10-click purchase doubled earning power. Across identical subsequent earning inputs, buying produced **103** gross clicks in 24 seconds, repeated earning produced **59**, and saving produced **58**. The unaffordable 300-click upgrade produced **58**. [Matched purchase and fit](benchmarks/ranked-vision/dec31/purchase-transfer/training.json) · [Original intervention cameras](benchmarks/ranked-vision/dec31/purchase-transfer/purchase-review.jpg)

On held-out Penguin Clicker the fitted player caught **25** fish manually, repeated clicking caught **18**, and v5 caught **0**. The fitted player missed 4 decision slots and repeated clicking missed 43. The price reader failed on the Buy Penguin glyphs. Neither arm made a purchase, so the registered rule retained v5. All three 32-second episodes used the same opening and controlled local Flash-Next replies. [Scored inputs](benchmarks/ranked-vision/dec31/purchase-transfer/scores.json) · [Frozen comparison](benchmarks/ranked-vision/dec31/purchase-transfer/registration.json) · [Price readings](benchmarks/ranked-vision/dec31/purchase-transfer/price-diagnosis.json) · [Original transfer cameras](benchmarks/ranked-vision/dec31/purchase-transfer/transfer-witnesses.jpg)

## Omitting the opening Enter reproduced a one-round Linux judge discrepancy

The first Linux replay of Echo Vault scored zero. Its first callback took 199.905 ms and missed the grid that issued the opening Enter. Two unchanged Linux repeats scored **1** and matched **298/298** acknowledged programs at their effective frames, reproducing the Kaggle score. Dropping only that Enter scored **0** and reproduced **58/58** original Linux opening JPEGs byte for byte. Ledge Runner scored **148** on every host and replay. The repeats used a shorter title warmup. [Scores, rendering and input delivery](benchmarks/ranked-vision/dec31/echo-opening-delivery/scores.json) · [Original score pictures](benchmarks/ranked-vision/dec31/echo-opening-delivery/score-witnesses.png)

## Three fitted puzzle readers matched their standalone scores in one player

One notebook combined fitted sliding-tile, minefield and memory-sequence readers. On four matched Mac organizer openings it revealed **80 safe cells** on Fair Mines, solved **5 rounds** on Echo Vault and placed **15 tiles** on Glitched 15. Cold v5 scored 0, 0 and 5. Both reached wave 1 on Tower Guard. The raw sliding-tile scores both capped at the community reference. The combined player matched each standalone. The first standalone Tower Guard opening differed at frame four. Its full three-title session was repeated once under the recorded rule, and the second opening matched. [Per-game scores and inputs](benchmarks/ranked-vision/dec31/three-puzzle-readers/compared-games.json) · [Original openings and repeat rule](benchmarks/ranked-vision/dec31/three-puzzle-readers/opening-repeat.json) · [Source and transport identities](benchmarks/ranked-vision/dec31/three-puzzle-readers/sources.json)

## Two local judges forecast a three-player moving-target trial on Kaggle CPU

A moving-target pointer learned from 22 confirmed clicks in Sciara of Colors. The held-out game was Moth Watch. The Mac and x86 Linux judges committed their scores before a numbered Kaggle CPU save played the same three notebooks. Across two 48-second seeds, Kaggle recorded fitted **28 and 23**, constant **28 and 23**, v5 **0 and 0**. The Mac predicted **6/6** pairwise results including ties. Linux predicted **6/6**. Flash-Next was cold for all participants. [Three-host scores, delivered clicks and model ordering](benchmarks/ranked-vision/dec31/moving-target-forecast/three-host-results.json) · [Forecasts](benchmarks/ranked-vision/dec31/moving-target-forecast/pre-run-forecasts.json) · [Training examples and weights](benchmarks/ranked-vision/dec31/moving-target-forecast/training.json) · [Numbered Kaggle run](benchmarks/ranked-vision/dec31/moving-target-forecast/kaggle.json)

## The complete Kaggle GPU handoff trial compared fitted tap and hold models with v5

The four matched games on Kaggle GPU scored divarr **138–30**, bridge the gap **0–2**, parking **72–52**, cat out **30–22**, with the fitted tap/hold player listed first. Both players used startup controls for 30 seconds and could use Flash-Next after that. The fitted player won 3 of four with a mean paired raw-score share of **0.4947**. The registered criterion required a share above 0.5. On the separately warmed PARKING seed the fitted notebook scored **40** and v5 scored **83**. Reading each labeled HUD field separately recovered two peaks in the original photographs. [Registered selection and scores](benchmarks/ranked-vision/dec31/tap-hold-warm-handoff/registered-outcome.json) · [Original Bridge the Gap frame](benchmarks/ranked-vision/dec31/tap-hold-warm-handoff/bridge_the_gap.jpg) · [Original Cat Out frame](benchmarks/ranked-vision/dec31/tap-hold-warm-handoff/cat_out.jpg) · [Inputs and offline model activity](benchmarks/ranked-vision/dec31/tap-hold-warm-handoff/measured-inputs.json)

## Fitted puzzle readers reached seven rounds on an independently authored Simon game

Four players completed twelve cold Mac organizer episodes on three independently authored puzzles. On Soriano’s Simon the fitted overlay and the simple rule each reached **7 rounds**, up from **3** for v5. On Akhtar’s Minesweeper the fitted player and v5 each revealed **77 safe cells**. The rule revealed **29**. All four solved **1 round** on Kumari’s SimonSays. Each overlay delivered **437 inputs** and missed zero decision slots. The games supplied no native score. A review of the mine camera added a black printed five omitted by the automatic counter. The fitted player tied the rule on both memory games. [Scores and input delivery](benchmarks/ranked-vision/dec31/independent-puzzle-transfer/scores.json) · [Mine score review](benchmarks/ranked-vision/dec31/independent-puzzle-transfer/mine-score-review.json) · [Digit recognition](benchmarks/ranked-vision/dec31/independent-puzzle-transfer/digit-check.json) · [Fixtures and notebook sources](benchmarks/ranked-vision/dec31/independent-puzzle-transfer/registration.json)

## A fitted Linux relay delay was tested against fresh Kaggle CPU gameplay

Two new Falling Blocks seeds compared plain x86 Linux with Linux using a relay delay fitted from an earlier Kaggle CPU run. Each host played both v5 and the fitted placement model. Across four fresh scores, mean absolute error relative to Kaggle CPU was **52.5 points on plain Linux** and **50.0 with the fitted delay**. Plain Linux agreed on 450/1,264 input programs at their effective grid frames. The calibrated run agreed on 793/1,257. The study used 64-second games, the released organizer and cold models. [Prospective results by seed and player](benchmarks/ranked-vision/dec31/fitted-linux-relay/comparison.json) · [Pre-run timing profile](benchmarks/ranked-vision/dec31/fitted-linux-relay/profile.json) · [Frozen comparison](benchmarks/ranked-vision/dec31/fitted-linux-relay/registration.json)

## A fitted menu reader reached play on a held-out game

A five-weight camera model learned from paired clicks on three training titles. On I’ve Lost My Parents it selected the visible start button and entered play at **0.55 seconds**. Text matching reached play at the same time. The earlier fitted reader abstained. On Rainbow Dash the new model abstained and the text reader clicked the title. All six 16-second Mac episodes scored **zero**. The text arm’s Rainbow Dash opening differed slightly from the other two original JPEGs. Each reader reproduced its own decision on all three pictures. The frozen selection rule retained v5. Flash-Next used a controlled local response in these games. [Training pairs and coefficients](benchmarks/ranked-vision/dec31/paired-opening-preferences/training.json) · [Scored games, actions and selection](benchmarks/ranked-vision/dec31/paired-opening-preferences/episodes.json) · [Opening camera comparisons](benchmarks/ranked-vision/dec31/paired-opening-preferences/opening-cameras.json)

## Historical Kaggle entries changed by different amounts on alternate public boards

On a different virtual date and organizer seed, the Blarglike contribution fell by **0.047239** on the sixteen-game scale for each of two historical notebooks. On a fresh seed using the same virtual date, entry 60604440 again capped that game's contribution at 0.0625. The completed 600-second retry recorded at least 10,115 points and missed one decision slot. For entry 60649316, the repeated four-title measurements still exceeded its official 0.161 by at least **0.012794** under the highest-balance cash rule and **0.041657** under summed cash. The historical comparisons vary by seed, date and runtime. Kaggle supplies the other twelve games and their references. [Four-game contributions and both cash rules](benchmarks/ranked-vision/dec31/public-seed-transfer/measured-contributions.json) · [Same-date test](benchmarks/ranked-vision/dec31/public-seed-transfer/fresh-seed.json) · [Notebook and evidence identities](benchmarks/ranked-vision/dec31/public-seed-transfer/sources.json)

## Two fitted puzzle readers played from one Ranked Vision notebook

On a fresh Fair Mines seed, the combined player and the standalone digit reader each revealed **80 safe cells** in 28 seconds. V5 revealed 0. On Echo Vault the combined player and the standalone flash reader each completed **5 rounds** in 32 seconds. V5 completed 0. On Tower Guard the router delegated to v5, and both players scored 1. All arms ran on the Mac with Flash-Next unavailable. The two specialist games were familiar titles with new seeds. [Eight organizer episodes](benchmarks/ranked-vision/dec31/puzzle-reader-pair/episodes.json) · [Participant sources and fitted assets](benchmarks/ranked-vision/dec31/puzzle-reader-pair/players.json)

## Two local judges forecast a fitted Falling Blocks player's scores before Kaggle CPU ran it

The Mac forecast raw gains of 90 and 320 for a nine-parameter block-placement model on two 64-second seeds. Local x86 Linux forecast ties at 480 and 880. Both forecasts were frozen before the numbered Kaggle CPU run. On Kaggle the fitted player scored **480 and 470**, and v5 scored **480 and 470**. Local Linux predicted the direction or tie in 2/2 comparisons and the Mac in 0/2. A separate repeat of the two Linux seeds measured fitted-minus-v5 gains of 0 and 0. Both players used the same board reader and input controller with Flash-Next unavailable. [Frozen forecasts](benchmarks/ranked-vision/dec31/falling-blocks-forecast/forecast.json) · [Kaggle outcomes and forecast errors](benchmarks/ranked-vision/dec31/falling-blocks-forecast/results.json) · [Per-episode timing and receipt counts](benchmarks/ranked-vision/dec31/falling-blocks-forecast/kaggle.json) · [Cross-host and repeat input alignment](benchmarks/ranked-vision/dec31/falling-blocks-forecast/alignments.json) · [Fit and held-out boards](benchmarks/ranked-vision/dec31/falling-blocks-forecast/fit.json)

## The fitted navigation student played two held-out titles against the frozen readout and v5

A fitted SmolVLM navigation adapter received two consecutive game pictures and a brief. It learned from 39 free directional inputs and 40 skips on four titles. The native and exported models agreed on all 47 held-out decisions, but the adapter recovered **0 of 5** demonstrated directions. On two fresh 24-second games, it delivered 34 motion programs and scored **1 on Ledge Runner and 0 on Ember Courier**. The frozen readout scored 0 and 0. Cold v5 scored 7 and 0. The registered score criterion retained v5. A second independently scored GPU teacher supplied 65 usable fit decisions. Of these, 64 repeated the same pictured pair, game frame and program as the first teacher, and one added a down move in Falling Blocks. [Fitted weights and held-out metrics](benchmarks/ranked-vision/dec31/warm-navigation-student/fit.json) · [Six independently regraded organizer episodes](benchmarks/ranked-vision/dec31/warm-navigation-student/organizer.json) · [Camera pairs and shared teacher programs](benchmarks/ranked-vision/dec31/warm-navigation-student/teacher-overlap.json)

## The sixteen-game GPU judge measured Ranked Vision v2 and v4 on the same one-minute seeds

Kaggle completed both offline GPU runs. Flash-Next was ready on the opening frame of each panel and served 810 requests with v2 and 838 with v4. Across 16 games, the organizer recorded **1,259 missed decision slots for v2 and 10 for v4**. Ledge Runner improved from 41 to 148 raw points and Sunset Racer from 1,519 to 4,196. Fair Mines fell from 18 to 4 and Moth Watch from 26 to 9. The recorded four-game published component tied. The twelve substitutes added **0.027345** to the sixteen-game practice mean. Each practice episode covered 60 seconds of a 600-second competition clock. The twelve substitutes use community references, and the Cavebots survival reading is a lower bound. [Frozen comparison](benchmarks/ranked-vision/dec31/gpu-judge-v2-v4/registration.json) · [Per-game points, input receipts and missed slots](benchmarks/ranked-vision/dec31/gpu-judge-v2-v4/comparison.json) · [Numbered GPU runs](benchmarks/ranked-vision/dec31/gpu-judge-v2-v4/numbered-saves.json)

## Local judges compared the same policies as Kaggle CPU on three games

On Fair Mines, Glitched 15 and Paddle Duel, the local x86 Linux judge and Kaggle CPU agreed on **14/14** within-seed policy comparisons, including all **8** with different scores. The Mac agreed on **12/14**, including **6/8** with different scores on Kaggle. On both Glitched 15 shuffles the Mac gave both fitted readers 15. The single reader scored 0 and 11 on Linux and Kaggle CPU, while the combined reader scored 15 on both. Each of the three titles contributed two matched seeds. On the two three-player trials each seed contributed three comparisons. These measurements use CPU gameplay with the registered model settings. [Per-episode scores and source identities](benchmarks/ranked-vision/dec31/local-model-order/episodes.json) · [Every paired outcome](benchmarks/ranked-vision/dec31/local-model-order/comparison.json) · [Reproduction script](benchmarks/ranked-vision/dec31/local-model-order/policy_order.py) · [Kaggle paddle receipt](benchmarks/ranked-vision/dec31/local-model-order/paddle-save.json)

## Kaggle accepted Ranked Vision v5 for official scoring

Kaggle scored Lucron’s Ranked Vision v2 submission **60761579** at **0.342**. At 7:00:01 p.m. Eastern on December 31, Kaggle accepted Ranked Vision v5 as submission **60789802**. The account roster identifies v5 source `1393c021ecbd` and reported **PENDING** at this check. The one-entry daily allowance was then exhausted. The judge’s pre-submission family baseline was **0.342**, based on v2 alone. [Scored v2 notebook](https://www.kaggle.com/code/lucron/sdcp-ranked-vision?scriptVersionId=390888686) · [Submitted v5 notebook](https://www.kaggle.com/code/lucron/sdcp-ranked-vision?scriptVersionId=391163463) · [Reconciled account receipts](benchmarks/ranked-vision/dec31/accepted-ranked-v5/accepted.json)

## The fitted clue reader reproduced 80 cells on Mac, x86 Linux and Kaggle CPU

Two fitted clue readers played two fresh Fair Mines boards on each of three hosts. The digit reader and the digit-plus-label ensemble each revealed **80 safe cells on both seeds**. Ranked Vision v5 revealed **zero on both**. Every specialist episode confirmed 31 clicks selected by clue deductions. The single reader tied the ensemble on points and met the registered rule for further GPU comparison. All 18 episodes used the ordinary organizer with Flash-Next unavailable. [Raw scores, participant identities and per-seed input timing](benchmarks/ranked-vision/dec31/minefield-three-renderers/three-hosts.json) · [Numbered offline Kaggle CPU save](benchmarks/ranked-vision/dec31/minefield-three-renderers/kaggle-save.json)

The two local renderers produced different opening JPEG bytes from Kaggle on all six paired episodes. The points still agreed. Each comparison records the number of identical acknowledged programs and how often those programs took effect on the same game frame. [Mac and Kaggle comparison](benchmarks/ranked-vision/dec31/minefield-three-renderers/kaggle-comparison.json) · [Mac and independent Linux comparison](benchmarks/ranked-vision/dec31/minefield-three-renderers/linux-comparison.json)

## Four local public games exceeded three official leaderboard totals

Three scored notebooks replayed the four downloadable games for ten minutes each on the December 31 practice seeds. The lower bounds on their local contributions from those games alone exceeded their official sixteen-game totals by **0.020454 to 0.069958**, depending on the notebook and how Asteroid Capitalist cash was counted. Each of the twelve community substitutes awarded zero in these runs. The comparison exposes the error in transferring these particular local scores to the leaderboard. [Six comparisons and official submission IDs](benchmarks/ranked-vision/dec31/historical-public-score-floors/scores.json)

For entry **60649316**, a surviving Blarglike screenshot shows **1,288** points and matches the HUD on two recorded turns. The ten-minute game continued after its camera log stopped at 1,020 of 2,993 callbacks. The pictured score already clears the 902-point reference, fixing that normalized game score at 1.0 and removing 0.0625 from the local panel’s uncertainty. [Original score picture](benchmarks/ranked-vision/dec31/historical-public-score-floors/blarglike.jpg) · [Frame numbers, rule and input-ledger digest](benchmarks/ranked-vision/dec31/historical-public-score-floors/recovered-reading.json)

## Fitted landing and tile readers matched both standalone players

A landing policy fitted on 52 visible holds from a public Bridge the Gap demonstration played two fresh 45-second seeds. It scored **5 and 18**. The right-only controller scored **5 and 17**, the median-duration controller **2 and 3**, and Ranked Vision v5 **0 and 0**. Flash-Next was unavailable to all four local players. [Measured scores and delivered controls](benchmarks/ranked-vision/dec31/fitted-landing-tiles-and-pointer/landing-scores.json) · [Training and held-out holds](benchmarks/ranked-vision/dec31/fitted-landing-tiles-and-pointer/landing-fit.json)

On two additional 45-second openings, the combined landing and tile readers scored **4 on Bridge the Gap** and **12 on Glitched 15**. Each standalone specialist reached the same score as the combination on its own game. V5 scored **0 and 3**. The combination advances to a six-game comparison with a warm model on Kaggle’s offline GPU. [Paired scores, action timing and model use](benchmarks/ranked-vision/dec31/fitted-landing-tiles-and-pointer/combined-scores.json)

Two fitted pointer heads launched Sciara of Colors and earned **140** on one fresh seed. V5 and the launch-only player scored zero. The color-distance controller also scored 140. The fitted player delivered 32 target clicks and missed 10 decision slots, compared with 27 target clicks and 26 misses for color distance. On held-out Blast 13KB the learned opener clicked the sound control. Later fallback inputs preceded the child’s one point. [Six camera-verified scores](benchmarks/ranked-vision/dec31/fitted-landing-tiles-and-pointer/pointer-scores.json) · [Fitted weights](benchmarks/ranked-vision/dec31/fitted-landing-tiles-and-pointer/pointer.npz) · [Training inputs and export checks](benchmarks/ranked-vision/dec31/fitted-landing-tiles-and-pointer/pointer-fit.json)

## Mac and x86 Linux replayed the same sixteen-game Kaggle CPU judge

The same R50 notebook played the organizer’s sixteen-game, twelve-second schedule in fresh Mac, x86 Linux and Kaggle CPU processes. Both local hosts matched **14 of 15** exact normalized readings. The fifteenth was Asteroid Capitalist at **160 on Kaggle, 180 on Mac and 200 on Linux**. Cavebots supplied a lower bound. Ten of the fourteen matches were opening menus with zero award and no raw score. Four of five comparable raw readings matched on each host. [Per-game scores and timing](benchmarks/ranked-vision/dec31/matched-mac-linux-kaggle-judge/three-hosts.json) · [Numbered Kaggle CPU receipt](benchmarks/ranked-vision/dec31/matched-mac-linux-kaggle-judge/kaggle.json)

Across 943 shared opening frames, the mean absolute RGB difference from Kaggle was **0.178 on Linux** and **1.247 on Mac**, on a 0–255 scale. Out of 927 shared input acknowledgements, Linux delivered the identical program on the identical effective frame 821 times and Mac did so 831 times. The sixteen-game schedule uses the four public organizer games and twelve community substitutes. [Linux audit](benchmarks/ranked-vision/dec31/matched-mac-linux-kaggle-judge/linux-audit.json) · [Mac audit](benchmarks/ranked-vision/dec31/matched-mac-linux-kaggle-judge/mac-audit.json) · [Comparison code](benchmarks/ranked-vision/dec31/matched-mac-linux-kaggle-judge/matched_runtime.py)

The ten-minute R50 historical capture predates the camera-error field in current judge output. The corrected minute reader matched full camera ledgers against organizer steps and recovered 13 usable trajectories. Orchard Keeper had retried, and Ember Courier and Cavebots reached their wall-clock limits early. Regrading the newer 60649316 run reproduced its readings and kept its truncated Blarglike camera unavailable. [R50 horizons](benchmarks/ranked-vision/dec31/matched-mac-linux-kaggle-judge/r50-horizons.json) · [60649316 horizons](benchmarks/ranked-vision/dec31/matched-mac-linux-kaggle-judge/60649316-horizons.json) · [Minute reader](benchmarks/ranked-vision/dec31/matched-mac-linux-kaggle-judge/score_horizons.py)

## Five public demonstrators supplied action windows for two fitted camera heads

Five public game agents played five Open Jam titles for two minutes each. The teaching bank retained **988** SDK-confirmed choices. **241** supplied four consecutive pictured decision frames and an acknowledged skip after the first input. Both pretrained camera experts were fine-tuned to predict the change in sixteen screen regions from each delivered program. Every recording of a test title was withheld from that fold. [Training examples](benchmarks/ranked-vision/dec31/multi-teacher-camera-transitions/training-inputs.npz) · [Episode counts and source returns](benchmarks/ranked-vision/dec31/multi-teacher-camera-transitions/episode-coverage.json) · [Public demonstration dataset](https://www.kaggle.com/datasets/evgendvorkin/gga-agent-benchmark-and-solver-library)

The two fitted heads together had title-averaged motion error **0.04613**. The original tap and hold heads recorded **0.04416**, the fitted picture-only control **0.04453**, and shuffled commands **0.04644**. The action input improved on both fitted controls in 2 of 5 held-out titles. The registered rule kept the existing gameplay candidate. [Cross-validation and export checks](benchmarks/ranked-vision/dec31/multi-teacher-camera-transitions/evaluation.json) · [Fitted tap weights](benchmarks/ranked-vision/dec31/multi-teacher-camera-transitions/motion-tap.npz) · [Fitted hold weights](benchmarks/ranked-vision/dec31/multi-teacher-camera-transitions/motion-hold.npz)

A separately trained pointer player, its camera-free control and the local v5 player scored zero on Falling Down and Sciara of Colors in six matched 18-second organizer episodes. Flash-Next was unavailable in those local runs. [Game scores and delivered programs](benchmarks/ranked-vision/dec31/multi-teacher-camera-transitions/pointer-sdk-games.json)

## Local x86 Linux reproduced Kaggle's advantage for the two fitted tile readers

An independent x86-64 Linux host ran the organizer, both frozen tile readers and the original two two-minute Glitched 15 shuffles. Kaggle CPU and local Linux each scored **0 and 11** with the single reader and **15 and 15** with the digit and whole-label ensemble. The Mac scored 15 in every game. Linux reproduced both gains across the four independently regraded episodes. [Per-reader scores](benchmarks/ranked-vision/dec31/linux-fitted-tile-judge/scores.json) · [Numbered Kaggle CPU request](benchmarks/ranked-vision/dec31/linux-fitted-tile-judge/numbered-save.json)

The new Linux run delivered the same program on the same effective frame in **2,027 of 2,334** shared acknowledgements. The four opening pictures differed from Kaggle by 0.037–0.039 RGB intensity levels on the 0–255 scale. The recorded Mac opening differences were 0.524–0.525. The Linux and Kaggle processes both used Playwright 1.60.0. [Linux timing and renderer measurements](benchmarks/ranked-vision/dec31/linux-fitted-tile-judge/linux.json) · [Mac comparison](benchmarks/ranked-vision/dec31/linux-fitted-tile-judge/mac.json)

## Kaggle tested fitted pointer regions and button substitutions against v5

On an offline RTX PRO 6000, Flash-Next played three public Game Gym titles on two seeds with four sets of pointer marks. A 768-parameter model ranked visible regions for the actor and coach. The organizer confirmed **97 marked inputs** from that player across its six one-minute games. It won **2**, tied **1** and lost **3** against v5. Its Orchard Keeper scores were 78 and 0 against 139 and 105. The published comparison includes the size-only and delayed-ranking controls and the original seeds. The registered decision retained v5. [Six paired scores and fitted weight identity](benchmarks/ranked-vision/dec31/fitted-pointer-and-button-trials/pointer-comparison.json) · [Numbered GPU receipt](benchmarks/ranked-vision/dec31/fitted-pointer-and-button-trials/pointer-collection.json)

A separate twelve-episode Kaggle CPU run replayed v5’s accepted GPU inputs on DIVARR and PARKING. Replacing 58 eligible commands with the fitted tap and hold policies changed DIVARR from **80 to 40** on the first seed and **120 to 280** on the second. PARKING changed from **377 to 53** and tied at **91** on the other seed. All four unchanged replays reproduced their original GPU scores. Across twelve games the organizer recorded 3,576 follow-up receipts and 0 missed slots. The substitution did not qualify for a live GPU trial. [Per-game camera readings and delivery](benchmarks/ranked-vision/dec31/fitted-pointer-and-button-trials/button-replay.json) · [Registered conditions](benchmarks/ranked-vision/dec31/fitted-pointer-and-button-trials/button-registration.json)

## The Mac and Kaggle compared two fitted tile readers on fresh shuffles

The existing digit reader and the combined digit and whole-label reader played two new Glitched 15 shuffles for 120 game seconds each. Scores give the single and combined reader in that order. On seed **2596603198**, the Mac scored **15 and 15** and Kaggle CPU scored **0 and 15**. On seed **655321584**, the Mac scored **15 and 15** and Kaggle CPU scored **11 and 15**. Across **2,227** shared acknowledgement frames, **2,043** carried identical programs and **1,776** carried identical programs at the same effective frame. The paired CPU scores qualified the combined reader for a six-game GPU trial against v5. [Original scores, input alignment and renderer versions](benchmarks/ranked-vision/dec31/tile-reader-renderers/measurements.json) · [Private Kaggle save](benchmarks/ranked-vision/dec31/tile-reader-renderers/cpu-request.json)

The whole-label model fine-tuned 6,357 parameters on 7,942 rendered examples. It classified 763 of 823 held-out font images correctly. On three previously inspected Kaggle camera pictures, the combined reader recovered 3 complete boards and the original reader recovered 1. The fresh game runs above have separate seeds. [Training and export](benchmarks/ranked-vision/dec31/tile-reader-renderers/training.json) · [Development cameras](benchmarks/ranked-vision/dec31/tile-reader-renderers/camera-check.json) · [Frozen comparison](benchmarks/ranked-vision/dec31/tile-reader-renderers/cpu-registration.json)

## V5 beat the scored v2 notebook on two matched GPU arcade games

Lucron’s submission **60761579** earned **0.342** with Ranked Vision v2. On the same one-minute public arcade openings, the offline Kaggle GPU scored v2 and v5 at **72 and 80** on DIVARR, and **122 and 377** on PARKING. V2 missed 260 decision slots and v5 missed 2. Both model servers were warm. The comparisons used the same game program, brief, seed, opening picture and Chromium version for each title. [Paired scores and exact practice conditions](benchmarks/ranked-vision/dec31/scored-v2-and-v5-arcade-replays/measurements.json) · [Scored v2 notebook](https://www.kaggle.com/code/lucron/sdcp-ranked-vision?scriptVersionId=390888686)

The Mac organizer replayed all **930** acknowledged programs at their original effective frames and reproduced all four raw scores. The two practice references were 72 and 122, v2’s scores on these openings. Capping each fraction at one gave both players full credit on both titles. The frozen sixteen-game judge uses four published games and twelve community substitutes to study transfer to the leaderboard. [Regraded v2 camera archive](benchmarks/local-competition-judge/replays/ranked-v2-comparison.tar.gz) · [Regraded v5 camera archive](benchmarks/ranked-vision/dec31/v5-input-replay/points-practice.tar.gz)

## V5 gained points on five of six matched Open Jam games

The parent arms from two completed Kaggle GPU saves used the same six openings and seeds. V5 earned more raw points on 5 games and tied on Bridge the Gap. Its mean capped practice fraction was **0.8047**, compared with **0.6902** for v4. Roads improved from 646 to 1,818 even though v5 missed 175 decision slots and v4 missed 52. Each game ran for two minutes with a warmed Flash-Next model, against the community bot reference for that duration. [Regraded scores, source versions, input timing and opening-camera hashes](benchmarks/ranked-vision/dec31/v4-v5-open-jam/comparison.json)

## The fitted tap and hold models won the fresh startup comparison

With Flash-Next unavailable for the full minute, the fitted tap and hold models scored **100, 0, 100 and 33** on fresh seeds of DIVARR, Bridge the Gap, PARKING and Cat Out. Ranked Vision v5 scored **386, 0, 5 and 22** on the same openings. The fitted ensemble won twice, tied once and lost once. Its mean paired score share was **0.5645**. Against a fallback using the game clock, it won three times and tied once. The original four seeds gave two wins and two losses against v5. The registered rule selected the fitted ensemble for hosted practice. [Fresh inputs and score measurements](benchmarks/ranked-vision/dec31/fitted-startup-and-decoder-gameplay/fresh-seeds.json) · [Original seed comparisons](benchmarks/ranked-vision/dec31/fitted-startup-and-decoder-gameplay/original-seeds.json)

On four one-minute Mac organizer episodes, the SmolVLM decoder adapter beat its fitted bias-only variant on three games and tied on Ember Courier. Against cold v5, it scored **5 versus 0** on Sunset Racer and **3 versus 33** on BWALLS. Both players scored **11** on MORTAR and **0** on Ember Courier. The adapter predicted one action throughout each title. V5 remained selected under the registered rule. [Decoder scores, choices and missed slots](benchmarks/ranked-vision/dec31/fitted-startup-and-decoder-gameplay/decoder-gameplay.json) · [Frozen participants](benchmarks/ranked-vision/dec31/fitted-startup-and-decoder-gameplay/decoder-sources.json)

## DIVARR accounted for most of the v5 practice gain

Independent readers regraded all 32 episodes from four private Kaggle GPU saves. On the two DIVARR seeds, v4 scored **57 and 53** and v5 scored **80 and 120**. On PARKING, v4 scored **345 and 336** and v5 scored **377 and 91**. Across all eight games, v5 gained **2.1445 percentage points** after capping each seed at its reference. Removing the cap put v5 **2.3181 points behind v4**. Six of the eight games were constructed practice tasks. [Each title’s contribution, original scores and camera evidence](benchmarks/ranked-vision/dec31/judge-influence-and-startup/measurements.json)

Kaggle’s sixteen-game judge for v5 stopped during startup on private save 2. The Mac reproduced the missing import with the archived launcher. Adding the participant’s working directory to its import path let the real v5 picture-point module load, and the released organizer service answered both a readiness ping and a decision request. [Before and after](benchmarks/ranked-vision/dec31/judge-influence-and-startup/import-check.json) · [Exact notebook for official submission 60761579, scored at 0.342](https://www.kaggle.com/code/lucron/sdcp-ranked-vision?scriptVersionId=390888686)

## Two-view steering reached 700 points on Reverse Ground Battle

On one held-out seed, averaging the steering model’s predictions across a camera view and its horizontal reflection scored **700** on Reverse Ground Battle. Disagreement routing scored **200**. The single view and the camera-free prior each scored **0**. All four scored **0** on Gauntlet. In a separate fresh-seed comparison, v5’s startup player scored **500** and a v5 overlay using the camera-free directional prior scored **200**. [Steering and input measurements](benchmarks/ranked-vision/dec31/controller-selection-and-steering/steering.json) · [Fresh-seed v5 comparison](benchmarks/ranked-vision/dec31/controller-selection-and-steering/v5-followup.json)

A separate model learned when to press once or repeat a fixed cadence from nine matched whole-game returns. Against cadence it scored **43 to 15** on LIGHTDARK, **0 to 0** on MRIDER and **91 to 210** on GOLFME. Its registered rule required two wins to stage a ranked overlay. [Selector scores and delivered actions](benchmarks/ranked-vision/dec31/controller-selection-and-steering/selector.json)

## Six Open Jam games tested the fitted tile reader against Ranked Vision v5

The parent reached **4** and the fitted tile player reached **1** on Glitched 15. Two fresh agents played the same six public game openings on a single offline Kaggle GPU. The change in the mean capped practice score was **-54656862745098037/300000000000000000**. [Scores, cameras and delivered controls](benchmarks/ranked-vision/dec31/tile-gpu-1393c021ecbd/comparison.json) · [Hosted practice receipt](benchmarks/ranked-vision/dec31/tile-gpu-1393c021ecbd/gpu-save.json)

## The Mac reproduced all sixteen v5 Kaggle practice scores and all 4,749 acknowledged inputs

Ranked Vision v5 ran eight one-minute games on each of two seeds on Kaggle’s offline GPU. The released Mac organizer replayed the acknowledged input programs. Both hosts scored DIVARR **80 and 120**, PARKING **377 and 91**, and all six diagnostic games **8** on each seed. Every one of the **4,749** acknowledged programs arrived on the same effective frame. [First seed](benchmarks/ranked-vision/dec31/v5-input-replay/points-practice.json) · [Second seed](benchmarks/ranked-vision/dec31/v5-input-replay/points-fresh.json)

All **4,784** shared arcade JPEGs matched byte for byte. The other **14,352** shared frames came from the six diagnostic games, whose two hosts rendered different JPEGs. Independent score readers recovered the same scores from the original pictures. The replay checks the public game clock, input delivery and pictured scores. Kaggle supplies the twelve hidden titles and their references. [Registered sources](benchmarks/ranked-vision/dec31/v5-input-replay/registration.json) · [Verification and replay archives](benchmarks/ranked-vision/dec31/v5-input-replay/README.md)

## Additional steering demonstrations tied the original model on three fresh games

Two 96-step fine-tunes of the compact visual steering model played three fresh seeds. On Sunset Racer the original and corrective models each scored **4**. The model trained only on additional teacher play scored **0**. All three scored zero on Ledge Runner and Lantern Cave. The nine one-minute Mac episodes produced 2,682 acknowledged follow-ups, zero missed decision slots and nine independently matched picture grades. [Scores and timings](benchmarks/ranked-vision/dec31/steering-corrections/comparison.json) · [Camera grades](benchmarks/ranked-vision/dec31/steering-corrections/pictured-grades.json)

Each update used the same initial 19,499-parameter model, replay pool and 70 additional labels. The corrective labels came from pictures visited by the student. The registered comparison retained the original. [Training record](benchmarks/ranked-vision/dec31/steering-corrections/fit.json) · [Evaluation conditions](benchmarks/ranked-vision/dec31/steering-corrections/registration.json) · [Input audit](benchmarks/ranked-vision/dec31/steering-corrections/audit.json)

## Three historical players reached two public game ceilings by minute three

The three historical SDCP notebooks each earned **3,181 additional raw points** on Off Line between minute one and minute ten. All three reached the organizer’s normalized maximum on Off Line and Blarglike by minute three. Across 29 closed Mac organizer attempts, the camera and input audit verified 80,650 successful input receipts and 43 matched player–minute comparisons. A truncated Blarglike recording supports three minutes and a wall-capped retry supports nine. [Measured trajectories and coverage](benchmarks/ranked-vision/dec31/historical-game-clocks/measurements.json) · [Snapshot and source fingerprints](benchmarks/ranked-vision/dec31/historical-game-clocks/snapshot.json)

The raw-score comparisons cover six of the 48 possible player-pair and title combinations. Sixteen paired ten-minute zero awards are recorded separately. The prospective Ranked Vision v5 baseline was 0.342 from one official score in its model family. [Official results and frozen forecast](benchmarks/ranked-vision/dec31/historical-game-clocks/measurements.json)

## Kaggle CPU verified the repaired judge’s input paths

The first v5 GPU practice judge stopped before gameplay when it could not find the offline wheelhouse. Kaggle completed private CPU save **sdcp-judge-input-audit/1** with the same corrected input-checking code and source references staged for the v2, v4 and v5 judge panels. It found the wheelhouse under `datasets/dfranzen/pennyroyal-v253` and the 7,215,554,546-byte SGLang cache under `notebooks/ozertuu/gga-0-414-sglang-cache-builder`. The wheelhouse lock, cache size and 4 KiB prefix, both model configuration files, and the registration of all 62 organizer assets and 74 Game Gym files were verified on the hosted filesystem. Fresh model calls and scores have a separate GPU gameplay check. [Kaggle CPU output and numbered source verification](benchmarks/ranked-vision/dec31/hosted-judge-inputs/verification.json) · [Three staged GPU panels and source fingerprints](benchmarks/ranked-vision/dec31/hosted-judge-inputs/registration.json)

## Two compact students tied on three fresh games

On three fresh one-button games, a student trained on the fine-tuned SmolVLM teacher tied a student trained only on recorded actions. Both scored **8** on CATAPULT, **0** on UPDOWNPRESS and **1** on INTOW. The original compact policy scored 0, 1 and 0. The local organizer played nine 24-second episodes. Across 32 predecoded camera states, the distilled student's median CPU inference was **0.136 ms**, and the SmolVLM teacher's was **33.40 ms**. [Paired scores and delivery receipts](benchmarks/ranked-vision/dec31/distillation-and-timing/students.json) · [Measured model times](benchmarks/ranked-vision/dec31/distillation-and-timing/timing.json) · [Fitted weights and supported actions](benchmarks/ranked-vision/dec31/distillation-and-timing/student-fits.json)

A separate test compared the frozen tap/hold ensemble with two fitted timing models, one seeing the current picture and one seeing 600 ms of history. Across 24 new 20-second organizer episodes, the history model won two pairs, tied five and lost one against its parent. It tied the parent on the first seed and led on the second. The registered rule required a gain on both seeds and retained the parent. [Per-game timing comparison](benchmarks/ranked-vision/dec31/distillation-and-timing/anticipation.json) · [Independent regrade](benchmarks/ranked-vision/dec31/distillation-and-timing/regrade.json)

## Camera-free steering led the fitted visual model on two held-out games

The fitted visual steering model scored **4** on Sunset Racer and **0** on Ledge Runner. The camera-free control scored **21** and **17** on the same openings. All three players scored zero on Lantern Cave. The Mac organizer gave each player one minute per title. [Scores and input receipts](benchmarks/ranked-vision/dec31/spatial-transfer/comparison.json) · [Registered games and comparison](benchmarks/ranked-vision/dec31/spatial-transfer/registration.json)

The fitted pointing model issued **284** clicks across Orchard Keeper and Echo Vault. The organizer acknowledged **283** on subsequent observations. The final Orchard Keeper click had no following observation. The model deferred every Moth Watch turn after the opening and its active input. All three pointing games scored zero across the fitted, camera-free and optical players. The competition player retained its existing routes. [Frozen players and weights](benchmarks/ranked-vision/dec31/spatial-transfer/players.json)

## The tap and hold models reproduced four scores on the Mac and both Kaggle runtimes

The fixed camera player scored **7 on DIVARR, 25 on PARKING, 328 on NSCLIMB and 0 on TWOLANE** on each host. All four one-minute games began with matching pictures and seeds. Across the three fresh playthroughs the inputs agreed at **1,175 of 1,195** shared decisions. All twenty disagreements occurred in DIVARR. [Three-host measurements](benchmarks/ranked-vision/dec31/tap-hold-three-hosts/comparison.json) · [CPU comparison and training sources](benchmarks/ranked-vision/dec31/camera-cpu-transfer/registration.json)

The private GPU notebook loaded both fitted weight files and the offline Flash-Next model. Flash-Next answered both startup probes. The fitted controller made 1,196 decisions across these four supported games, without a Flash-Next completion during play. The organizer acknowledged all 1,192 actions with a following decision and recorded zero missed slots. Its per-game 95th-percentile reply times ranged from 2.69 ms to 3.33 ms. [Numbered GPU measurements and source verification](benchmarks/ranked-vision/dec31/tap-hold-three-hosts/gpu-measurements.json) · [Reproducer](benchmarks/ranked-vision/dec31/tap-hold-three-hosts/compare_gpu.py)

## Four ranked players played two matched eight-game schedules

Private Kaggle GPU rehearsals selected **SDCP optical player with pictured targets** across two seeds of eight anonymous games. The selected player earned **0.984119** on the registered capped practice measure and missed 19 decision slots. Kaggle returned numbered Ranked Vision version 5 with its source cells and two correct offline vision responses. [Game scores and selection](benchmarks/ranked-vision/dec31/primary/comparison.json) · [Numbered GPU receipt](benchmarks/ranked-vision/dec31/primary/gpu-save.json)

## Three fitted specialists improved Glitched 15 and lost points on two other games

The combined digit, tap and hold models and private Ranked Vision v4 played four matched games on the same offline Kaggle GPU. On the numbered puzzle, Glitched 15, the fitted player placed **2 tiles** and v4 placed **1**. The fitted player scored **1 versus 12** on SCREEN, **0 versus 0** on AERIALBAR and **180 versus 315** on Radius Raid. Both players used the offline vision model on Radius Raid.

The fitted player won one game, lost two and tied one. Its mean paired score share was **0.402** across the four games. V4 retained its place in this comparison. [Scores and decision timings](benchmarks/ranked-vision/dec31/combined-specialists-v4/comparison.json) · [Registered comparison](benchmarks/ranked-vision/dec31/combined-specialists-v4/registration.json) · [Offline GPU and loaded weights](benchmarks/ranked-vision/dec31/combined-specialists-v4/gpu-save.json)

## The one-minute Cavebots judge missed a gain that appeared by minute five

Both Cavebots controllers showed **59 seconds** of uninterrupted battle at the one-minute cutoff on two seeds. The first difference appeared at minute five on the original seed and minute four on the second seed. At ten minutes, the upstream controller showed **283 and 391 seconds** and SDCP showed **599 seconds on both**. All 11,992 actions with a following observation were acknowledged.

Weighting the pictured readings by the competition’s one sixteenth per game gives differences of **0.03292** and **0.02167** at ten minutes. Both differences were zero at one minute. The battle HUD supplies lower bounds on survival. The new comparison uses the same four original local playthroughs at all ten cutoffs. [Minute-by-minute readings and score weights](benchmarks/ranked-vision/dec31/cave-survival-horizons/comparison.json) · [Original archived playthroughs](benchmarks/ranked-vision/cavebots/episodes.tar.xz) · [Controller identities and referee measurements](benchmarks/ranked-vision/cavebots/measurements.json)

## The fitted SmolVLM action model scored 160 on TAPEJ and missed 118 decisions on HOPPINGP

The Apple M4 fitted 12,196 parameters in the SmolVLM-256M vision player, including 1,536 pretrained normalization parameters. In four held-out one-minute games, the fitted player scored **160** on TAPEJ. The frozen encoder with a fitted head scored **151**, and the timing-only player scored **1**. On BAMBOO the same players scored **42**, **17**, and **60**. [Training and weight fingerprints](benchmarks/ranked-vision/dec31/smolvlm-actions/training.json) · [Model source](benchmarks/ranked-vision/dec31/smolvlm-actions/model-source.json)

The fitted player beat the timing-only control once, lost twice, and tied once. On HOPPINGP its 95th-percentile callback took **484 ms** and it missed 118 decision slots. Independent regrading matched all twelve episodes. The registered score and timing criteria kept this model in development. [Game-by-game scores and timings](benchmarks/ranked-vision/dec31/smolvlm-actions/comparison.json) · [Archive audit](benchmarks/ranked-vision/dec31/smolvlm-actions/archive-audit.json) · [Registered comparison](benchmarks/ranked-vision/dec31/smolvlm-actions/registration.json)

## Kaggle and the Mac reproduced all twelve camera-policy scores

Two fitted camera policies and the SDCP optical control each played four withheld, one-minute games on the Mac and on Kaggle’s offline CPU. The organizer gave the two hosts the same opening picture and final score in all twelve pairs. Each fitted policy beat the optical control on three games and tied it on one. The controls matched on 3,290 of 3,581 shared decision frames. The Mac missed five slots and Kaggle missed three. The Kaggle players exercised their fitted policies on all 2,392 supported turns. The comparison covers these public practice games with a skip fallback for unresolved screens. [Per-game actions, scores and camera agreement](benchmarks/ranked-vision/dec31/camera-cpu-transfer/comparison.json) · [Registered schedule and exact players](benchmarks/ranked-vision/dec31/camera-cpu-transfer/registration.json) · [Kaggle CPU receipt](benchmarks/ranked-vision/dec31/camera-cpu-transfer/collection.json)

## A full opening-menu episode reproduced the organizer’s zero

The local timing comparison regraded Lazer Car’s full 120-second opening menu. The released organizer recorded **0.0** with an empty raw counter, 597 decisions and 596 acknowledged follow-ups. The verifier reproduced all 16 earlier episode grades and rejected seven cases with lost readings, conflicting game states, recorded points, a wall-clock cutoff, an input timeout or an incomplete game clock. The fitted and baseline players use the same scoring rule across both registered seeds. [Verification](benchmarks/ranked-vision/dec31/menu-zero-grading/validation.json) · [Organizer result](benchmarks/ranked-vision/dec31/menu-zero-grading/gateway.json) · [Evaluator revision](benchmarks/ranked-vision/dec31/menu-zero-grading/revision.json)

## Six Open Jam games tested the fitted tile reader against the SDCP optical player

The parent reached **3** and the fitted tile player reached **2** on Glitched 15. Two fresh agents played the same six public game openings on a single offline Kaggle GPU. The change in the mean capped practice score was **8876192530802053/300000000000000000**. [Scores, cameras and delivered controls](benchmarks/ranked-vision/dec31/tile-gpu-19b53f2db834/comparison.json) · [Hosted practice receipt](benchmarks/ranked-vision/dec31/tile-gpu-19b53f2db834/gpu-save.json)

## The fitted key reader started three Game Gym games

A 24,650-parameter instruction reader pressed Space on Falling Blocks and Enter on Echo Vault and Moth Watch. The organizer confirmed each key and recorded all three games in play after 12 seconds. The ordinary opening parser stayed on the three menus. Both players skipped subsequent moves. Falling Blocks reached **10 points**, and Echo Vault and Moth Watch reached zero. [Per-game score and input receipts](benchmarks/ranked-vision/dec31/opening-keys/measurements.json) · [Watch Falling Blocks](media/practice-demos/key-binding/falling-blocks.mp4)

Across 54 natural control briefs, the fitted reader found 16 of 38 documented opening and retry keys and made two false opening proposals. The ordinary parser found four and made zero false proposals. That result kept the fitted reader out of the ranked player. The three menu trials were chosen after the text evaluation. A fourth game, Fair Mines, recorded skips from both players and missed decision slots in both runs. [Training](benchmarks/ranked-vision/dec31/opening-keys/training.json) · [Gameplay registration](benchmarks/ranked-vision/dec31/opening-keys/registration.json) · [Recording samples](benchmarks/ranked-vision/dec31/opening-keys/film.json)

## Two fitted camera policies scored on three held-out games

SDCP fine-tuned separate tap and hold models on nine games apiece, then tested two ways to use them on four other games. On the Mac, selecting by the brief scored **7** on DIVARR and **328** on NSCLIMB. Adjusting the model weights from the motion following an accepted input scored **101** and **476**. Both methods scored **25** on PARKING and **0** on TWOLANE. The local optical control scored zero on all four. Each player had the same opening and 60 game seconds per title. Both learned players advanced to private GPU practice. [Scores, timings and receipts](benchmarks/ranked-vision/dec31/camera-policies/measurements.json) · [Training and portable model checks](benchmarks/ranked-vision/dec31/camera-policies/training.json)

The local optical control skipped the offline vision-model fallback. On the matching seeds, the complete Kaggle v4 player had scored **53** on DIVARR and **336** on PARKING. The paired replay shows twelve seconds of the two fitted players on NSCLIMB by ABA Games. [Watch NSCLIMB](media/practice-demos/camera-policies/nsclimb.mp4) · [Camera frames and recording fingerprint](benchmarks/ranked-vision/dec31/camera-policies/film.json)

## The local judge reproduced all 18 pictured Kaggle practice scores

The Mac replayed the inputs from 18 one-minute Kaggle GPU episodes across eight games. Independent readers found the same final or peak score in every pair. The local organizer matched 5,055 of 5,076 acknowledged input programs at the same effective frame, including 1,886 of 1,896 non-neutral inputs. The two v2 episodes matched every shared JPEG. On v4 the six lamp games rendered differently on the two hosts. [Per-game measurements and reproducer](benchmarks/local-competition-judge/README.md)

The practice schedule uses four downloadable Kaggle games and twelve public substitutes. A historical-mean forecast missed the first Ranked Vision score by 0.179. The prospective v4 forecast has one scored entry from the same family and no paired full-duration panel. [Schedule](benchmarks/local-competition-judge/judge-registration.json) · [Chronological backtest and prospective forecast](benchmarks/local-competition-judge/v4-prospective.json)

In fresh play on the Mac and Kaggle CPU, the same R50 notebook produced matching normalized readings on 15 of 16 twelve-second games. Asteroid Capitalist reached 180 on the Mac and 160 on Kaggle. Of 943 decisions made at shared frames, 906 matched. [Fresh decisions and per-game scores](benchmarks/local-competition-judge/r50/host-comparison.json) · [Hosted run](benchmarks/local-competition-judge/r50/hosted-verification.json)

## SDCP's optical player and Ranked Vision v3 played sixteen matched episodes

Across two seeds of eight games, Ranked Vision v3 averaged **0.765625** and the SDCP optical player averaged **0.962674** against the practice references. They missed 1,510 and 28 decision slots respectively. Kaggle verified the selected player, **SDCP optical player**, as private Ranked Vision version 4. [Matched game scores and model startup](benchmarks/ranked-vision/dec31/optical/comparison.json) · [Numbered GPU receipt](benchmarks/ranked-vision/dec31/optical/gpu-save.json)

## A fitted digit reader arranged the sliding tiles in order

On two Glitched 15 layouts used during development, the earlier reader reached **1 and 5** and the revised reader reached **15 and 15**. On a third layout registered before either player saw the opening, the scores were **4 and 15**. Each pair played the same two-minute local organizer episode with the same digit weights and move planner. [Three camera comparisons and input receipts](benchmarks/ranked-vision/dec31/numbered-tiles/measurements.json) · [Fitted model measurements](benchmarks/ranked-vision/dec31/numbered-tiles/training.json)

On the first layout a faint edge joined the 1 and 3 in one tile position. The revised reader separates the clearer strokes when the first reading fails. The paired film shows the earlier player stopping after 4 clicks and the revised player completing the board. The game cameras were sampled roughly every five seconds and play at four times game speed. [Watch the paired puzzle](media/practice-demos/ranked-vision/numbered-tiles.mp4) · [Camera sample times](benchmarks/ranked-vision/dec31/numbered-tiles/film.json) · [Glitched 15 game source](https://github.com/js13kGames/glitched-15)

## One click opened five of eight game menus

SDCP opened Roads, Radius Raid, Rainbow Dash and Far From Ground Control on the four menus used in development. On four unfamiliar menus it opened Blast 13KB and skipped the other three. Each 12-second local practice run paired the reader with an idle player on the same opening. [Eight paired camera measurements](benchmarks/ranked-vision/dec31/menu-openings/local-comparison.json) · [Development cameras](benchmarks/ranked-vision/dec31/menu-openings/development-cameras.jpg) · [Held-out cameras](benchmarks/ranked-vision/dec31/menu-openings/held-out-cameras.jpg)

The replay shows Rainbow Dash entering play and Far From Ground Control starting its flight. Each side holds the organizer’s last saved picture between samples, roughly two game seconds apart. [Watch the two openings](media/practice-demos/ranked-vision/button-openings.mp4) · [Recording details](benchmarks/ranked-vision/dec31/menu-openings/film.json)

## The background actor caught 2,389 of 2,392 decision slots

I ran the vision actor in the background while the organizer kept delivering game pictures. On eight matched one-minute Kaggle practice games, missed decisions fell from 821 to three. DIVARR rose from 57 to 172 points. PARKING fell from 938 to 335, jewel swaps fell from five trays to one, and the original player led across all eight games on the registered scoring rule. [All eight paired scores and timings](benchmarks/ranked-vision/background-actor/README.md) · [Watch the last twelve seconds of DIVARR](media/practice-demos/ranked-vision/background-actor-divarr.mp4)

The trained mini instruction reader also played four local episodes with SDCP's one-button controller. DIVARR reached 52 and 56 points on the two seeds, and PARKING reached 32 and 31. [Reader gameplay and input delivery](benchmarks/ranked-vision/background-actor/mini-games.json) · [Official 0.342 submission](benchmarks/ranked-vision/ranked-v2.json)

## The ranked player scored on two unfamiliar practice games

The general player from Ranked Vision version 2 reached **72 points in DIVARR** and **122 in PARKING** during two one-minute games on Kaggle’s offline GPU. SDCP revision 68 had scored zero on both seeds. The practice gateway supplied each game’s brief and camera with its title and identifier omitted. A separate referee confirmed both scores on consecutive pictures. [Gameplay and measurements](benchmarks/ranked-vision/README.md#general-player-on-divarr-and-parking) · [Watch both games](media/practice-demos/ranked-vision/divarr-parking.mp4)

Flash-Next returned 86 successful responses during DIVARR and 89 during PARKING. The game clock advanced while the player decided. It missed 172 of 299 decision slots in DIVARR and 88 in PARKING. All 336 actions with a following observation had a successful delivery receipt. [Camera frames, actions and model logs](benchmarks/ranked-vision/general-practice/episodes.tar.gz)

## Kaggle scored SDCP Ranked Vision at 0.342

Kaggle scored submission **60761579** at **0.342**, clearing the 0.300 target and improving the previous best of 0.165 by 0.177. At 15:39 UTC on December 31, the public board ranked the team **1,951st of 4,126**. [Official score and leaderboard snapshot](benchmarks/ranked-vision/README.md#official-public-score)

The scored notebook used SDCP’s revision 68 driver for Off Line and the offline Flash-Next player for unfamiliar games. SDCP drove to 3,534 points in the matched road practice run. [Watch the road controllers](media/practice-demos/ranked-vision/off-line-opening.mp4) · [Matched road measurements](benchmarks/ranked-vision/off-line.json)

## Cavebots stayed alive on two seeds

SDCP’s battle HUD stayed on screen for **599.0 seconds** on both ten-minute Cavebots runs. The controller in ranked version 2 reached 283.4 seconds on the published seed and 391.2 on the fresh seed. Every decision slot was observed, and all 11,992 follow-up receipts confirmed delivery. [Watch both controllers open the same board](media/practice-demos/ranked-vision/cavebots-opening.mp4) · [Paired measurements and original frames](benchmarks/ranked-vision/README.md#two-ten-minute-cavebots-battles)

I selected the SDCP Cavebots controller for the next ranked build. Kaggle completed private version 3 with all 44 cells matching, its JPEG accelerator built and its offline vision model answering both test images correctly. [Hosted verification](benchmarks/ranked-vision/cavebots/gpu-save.json)

## Three public games reached their human reference in practice

Ranked version 2’s upstream controllers reached **2,618 points** in Blarglike and **$7,370 in one life** in Asteroid Capitalist. Both passed their human references. Together with SDCP’s Off Line run, three of the four downloadable games reached the normalized ceiling. I checked all 8,986 follow-up input receipts from the three new ten-minute episodes. [Measurements and camera evidence](benchmarks/ranked-vision/README.md#the-three-upstream-game-controllers) · [Watch SDCP drive Off Line](media/practice-demos/ranked-vision/off-line-opening.mp4)

Cavebots printed **280 seconds** on its longest defeat card. An earlier SDCP notebook kept the battle HUD on screen for **599 seconds** on the same seed. [Cavebots result card](benchmarks/ranked-vision/public-games/cavebots-defeat.jpg) · [Earlier SDCP measurements](benchmarks/public-calibration/ranked.json)

## SDCP drove Off Line to 3,534 points

I gave SDCP and the shared generalist notebook’s road controller ten minutes on the same course. SDCP reached 3,534 points on its final racing HUD. The upstream controller’s best result card showed 1,067. Both reached the 781-point human reference with zero refused or dropped inputs. [Watch their opening side by side](media/practice-demos/ranked-vision/off-line-opening.mp4) · [Both score pictures and measurements](benchmarks/ranked-vision/README.md#off-line-in-public-practice)

I selected SDCP for the road and kept the offline vision-language player for unfamiliar games. The packaged road controller reproduced all 74 revision 68 actions twice, once with the public game ID and once using only the brief. [Replay and episode resets](benchmarks/ranked-vision/replay.json) · [Pinned upstream source](https://www.kaggle.com/code/ozertuu/gga-agent-0-429?scriptVersionId=384933581)

The first private save stopped at CUDA startup. I corrected the GPU image and verified the cache Kaggle actually mounted. Private version 2 warmed the model in 505 seconds and named both test images correctly. Kaggle accepted the numbered version as ranked submission **60761579** on December 31. [Hosted measurement](benchmarks/ranked-vision/README.md#hosted-inference)

## The control reader counted three taps as one

I ran the frozen mini model on 48 instructions from the later revision 72 study. It recognized 12 of the 24 instructions that let one tap start a game and retry it. Revision 68 skipped ten of those twelve in every control layout. [All 48 readings](benchmarks/round-entry/control-reader/later-panel.json) · [Comparison and reproduction](benchmarks/round-entry/control-reader/README.md#checking-the-reader-against-revision-68)

“Tap Space three times to get the engine running and start the race.” The model gave that instruction a 0.962 probability of permitting one tap to start and retry. The selected notebook skipped it in all six layouts. [Replayed notebook decisions](benchmarks/round-entry/gesture-roles/held-parent.json)

## Four games started scoring

“Start the race with a single tap of Space.” In DIVARR, revision 68 skipped all 299 turns. Revision 72 pressed Space on the first one and scored 52 points in 11.3 seconds. [Watch the full run](media/practice-demos/gesture-roles/divarr.mp4) · [Check the score and first action](benchmarks/round-entry/gesture-roles/episodes/divarr/candidate.json)

Revision 72 won four one-minute pairs and tied two. On fresh instructions it got 15 of 30 right across all six control layouts, up from 6. I had set the minimum at 25, so I kept revision 68. [All twelve recordings and both checkpoints](benchmarks/round-entry/gesture-roles/README.md#six-one-minute-pairs) · [Selection](benchmarks/round-entry/gesture-roles/outcome.json) · [Registered rules](https://github.com/lucronn/sdcp/issues/399#issuecomment-8241285057)

PARKING still skipped every turn. I tried simplifying just “get rolling,” then just the retry after a crash. The player understood the instruction on all six layouts once I rewrote both sentences. [Try the exact wordings](benchmarks/round-entry/gesture-roles/localize.json)

## Kaggle scored revision 50 at 0.165

Kaggle finished scoring my third entry at **0.165**, up from the previous best of 0.164. At 05:45 UTC on December 31 the public board placed it 2,708th of 4,094 teams. The forecast made before submission was 0.1625. [Kaggle score and dated rank](benchmarks/public-calibration/leaderboard-r50.json) · [Original forecast](benchmarks/public-calibration/r50.json)

All three entries produced the same readings on the four 30-second samples. Their public scores were 0.164, 0.161 and 0.165. Their mean gives revision 68 a low-confidence estimate of 0.1633. [Three-entry calculation](benchmarks/public-calibration/r68-after-r50.json) · [Reproduction commands](benchmarks/public-calibration/README.md#december-31-score-check)

## One more tap

I gave two versions of the player a minute each. Halfway through RWHEEL they were tied at zero. One had done nothing. The other was about to score 40. [Both recordings and results](benchmarks/round-entry/press-meaning/README.md#six-paired-games)

I changed how the player reads instructions for starting and retrying with the same key. It won three games and tied three. One win came from new wording. On the independent test it understood 8 of 30 valid instructions, up from 5. I’d set the bar at 25, so I kept revision 68. [Test plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8240735256) · [Results](benchmarks/round-entry/press-meaning/outcome.json) · [TWHOLS recording](benchmarks/round-entry/press-meaning/episodes/twhols/candidate.tar.xz)

I tried rewriting one sentence at a time in nine missed instructions. Four needed a simpler start, three needed a simpler retry, and two needed both. [See the nine examples](benchmarks/round-entry/press-meaning/localize.json)

## The minute was still running

“If the minute isn't over.” Six control layouts, six missed starts. I changed that to “if time remains.” Same picture, same player. Six starts. Apparently the clock needed a second opinion. [See all seven wording changes](benchmarks/round-entry/time-budget/README.md)

I tried those edits after scoring. In the blind test, revision 70 got 17 of 24 valid starts, up from 16. Both players respected all 24 conflicts. I kept revision 68. [Blind results](benchmarks/round-entry/time-budget/outcome.json) · [Replay of the wording changes](benchmarks/round-entry/time-budget/diagnosis.json)

Revision 70 matched all 1,495 decisions from five earlier scoring recordings, including the run worth 41 in FORFOUR. Six fresh games produced six ties. On the new FORFOUR board, it pressed Space 123 times for zero. [Earlier paths](benchmarks/round-entry/time-budget/paths.json) · [Fresh games](benchmarks/round-entry/time-budget/summary.json) · [FORFOUR recording](benchmarks/round-entry/time-budget/episodes/forfour/candidate.tar.xz)

## Three games started and one stopped

“Feel free to spend it on another go.” I meant the remaining time. SDCP took the rest of the minute off. On FORFOUR, revision 68 scored 41. Revision 69 pressed Space zero times. [Compare the two recordings](benchmarks/round-entry/round-clock/README.md)

The new player turned three other zeroes into 16, 84 and 125. After 30 seconds it looked like I had two wins and four ties. At 60 seconds I had three wins, two ties and a loss. I kept revision 68. [Six games](benchmarks/round-entry/round-clock/summary.json) · [Original wording replay](benchmarks/round-entry/round-clock/canonical.json)

On 48 new instructions the player went from 13 to 15 of the 24 allowed starts. I needed 20. Both versions respected all 24 conflicts. [Instructions](benchmarks/round-entry/round-clock/objectives.json) · [Results](benchmarks/round-entry/round-clock/outcome.json) · [Registered rules](https://github.com/lucronn/sdcp/issues/399#issuecomment-8240075788)

## I got ten points for 21 presses

Last time I made scoring zero more efficient. This time the score moved. On one FORFOUR board, revision 66 pressed Space 135 times for a point. Revision 68 pressed it 21 times for ten. [See both screens](benchmarks/round-entry/known-grid/clear.png)

After the first clear, only three pieces were left. The player used to need four to work out where the board was. It now remembers the center it saw the board turn around. At eight seconds it waited. The score went from 1 to 5, then 6, then 10. [Recorded scores](benchmarks/round-entry/known-grid/clear4/episodes/forfour/candidate.json)

I kept revision 68. It won two of seven one-minute comparisons, tied five and lost none. The one win on a new board was 4 to 5. Every one of the 4,186 decisions replayed and all four official samples passed. [All fourteen recordings](benchmarks/round-entry/known-grid/README.md) · [Results](benchmarks/round-entry/known-grid/outcome.json) · [Rules set before play](https://github.com/lucronn/sdcp/issues/399#issuecomment-8239748474)

## I saved 100 key presses

In FORFOUR, revision 66 pressed Space 121 times for zero points. Revision 67 did it in 21. I have made scoring zero considerably more efficient. [See the five-pixel opening](benchmarks/round-entry/guide-mark/guide.png)

The yellow piece was visible. The hole in its center was five pixels tall. I had asked for 5.44. Once the player saw it, the first move that changed came at 10.4 seconds. [Compare the two recordings](benchmarks/round-entry/guide-mark/README.md) · [First changed decision](benchmarks/round-entry/guide-mark/after.json)

Both builds made identical moves on all four fresh boards. I kept revision 66. [Paired scores and selection](benchmarks/round-entry/guide-mark/outcome.json)

## A second try comes after the first

I told SDCP it could try again if it lost. The submitted player took the precaution of never starting. Six games, six zeroes. [Read the six instructions](benchmarks/round-entry/opening-player/challenges.json)

I changed how it decides whose turn it is. **Revision 66 scored in five of the six games.** FORFOUR took 121 key presses and paid out exactly zero. [Paired scores](benchmarks/round-entry/opening-player/README.md) · [ZARTAN recording](benchmarks/round-entry/opening-player/episodes/zartan/candidate.tar.xz) · [Counter readings](benchmarks/round-entry/opening-player/episodes/zartan/candidate.json)

On 48 independent instructions, it started 21 of 24 times when allowed and stayed out of all 24 conflicts. I picked revision 66 for the next local build. The daily Kaggle entry uses revision 50. [Selection checks](benchmarks/round-entry/opening-player/outcome.json) · [Sample estimate](benchmarks/round-entry/opening-player/estimate.json)

## The battery was the wrong turn

SDCP had 29 moves left. The stairs were 38 moves away. It went left for a battery. There was a flower worth ten moves on the right, on the way to the stairs. [See the same turn side by side](benchmarks/maze-flower-exit/comparison.png)

I taught it to check the route before committing to the battery. **It reached floor seven with one move to spare, taking the practice score from 66 to 70.** It used that move immediately. [Read the charge counters](benchmarks/maze-flower-exit/picture.json) · [How the player chose](benchmarks/maze-flower-exit/README.md)

On four fresh boards it made the same 4,796 decisions as the submitted player. Four ties. I kept revision 50. [Paired scores and replay checks](benchmarks/maze-flower-exit/selection.json)

## One move bought another floor

I stopped SDCP from walking into a wall once. It reached the next stairs with exactly three moves left. Up, Right, Right. **Floor 14, zero battery, 238 points.** Last time it scored 221. [See the move side by side](benchmarks/maze-wall-waits/comparison.png) · [Check the pictures](benchmarks/maze-wall-waits/picture.json)

I kept the earlier wall bump. That one caught a flower and put ten units back in the battery. [Replay results](benchmarks/maze-wall-waits/README.md)

Then I tried four fresh boards. All four were ties, down to every one of the 4,796 decisions each player made. I kept revision 50. [Paired scores](benchmarks/maze-wall-waits/selection.json) · [Where the battery ran out](benchmarks/maze-wall-waits/shortfall.json)

## I saved seven moves and hit a wall

I gave SDCP a shorter route through the maze. It walked into a wall and still got upstairs **2.8 seconds earlier**. The wall held. [See both routes](benchmarks/maze-retry-charge/comparison.png) · [Picture measurements](benchmarks/maze-retry-charge/picture.json)

The next stairs were three moves away. It had two left. Both players finished with a best score of **221**, so I kept revision 50. All 2,999 decisions in each game replayed exactly. [What each move cost](benchmarks/maze-retry-charge/README.md) · [Comparison](benchmarks/maze-retry-charge/discovery.json)

## It was my turn

I told SDCP it could play again if it lost. It took that as a reason to wait before starting. Fixing that got it from **zero to five games with points** on six fresh practice boards. [Watch JUMPON at half speed](media/practice-demos/round-modifiers/first-try.mp4) · [Video measurements](benchmarks/round-entry/round-modifiers/film.json)

Then I told it only I could make the first move. It pressed Space. [All six scores](benchmarks/round-entry/round-modifiers/README.md) · [The 48 instruction tests](benchmarks/round-entry/round-modifiers/held-candidate.json)

I kept revision 50. The new player followed **17 of 24** valid starts, three short of the target, and missed that restriction on all six control layouts. [Selection](benchmarks/round-entry/round-modifiers/outcome.json)

## Five decisions cost five games

I fixed a bug where asking the same question two ways could make SDCP hold the thruster for 13 times as long. The fix matched all **1,794** decisions on the old recordings. [Watch the two requests and a fresh run](media/practice-demos/score-intent/space-and-thrust.mp4) · [Video measurements](benchmarks/round-entry/score-intent/film.json)

Then I gave it six games with new instructions. It matched **1,789 of 1,794** decisions. The five it missed were all the first move. [All six scores](benchmarks/round-entry/score-intent/README.md) · [Decision replay](benchmarks/round-entry/score-intent/canonical.json)

Removing the bit about being allowed to play again got it to start three of those five. Apparently I was getting ahead of myself. Revision 50 stays selected. [Opening test](benchmarks/round-entry/score-intent/diagnosis.json) · [Selection](benchmarks/round-entry/score-intent/outcome.json)

## The game starts with Space

SDCP had 299 chances to press Space. It declined all of them. In four different games. [Watch two games side by side](media/practice-demos/scoring-conditions/first-move.mp4) · [Video measurements](benchmarks/round-entry/scoring-conditions/film.json)

In one test, my player read “before time runs out” as a reason to wait. Once I fixed that, it got **22 of 24** valid starts right, up from **6**. On six practice games it scored in **five**, up from **one**. [Opening test](benchmarks/round-entry/scoring-conditions/held-candidate.json) · [All six games](benchmarks/round-entry/scoring-conditions/README.md)

I kept revision 50 for now. On identical pictures, rephrasing one goal changed a 100 ms key press into a 1,300 ms one. This seems relevant when the key operates a thruster. [Replay check](benchmarks/round-entry/scoring-conditions/canonical.json) · [Selection](benchmarks/round-entry/scoring-conditions/outcome.json)

## A fifth of a second earlier

I watched SDCP get 0 and 340 by pressing the same key at the same times. I gave it a way to see an approaching turn. This time it scored **15 and 0**. [Watch the turn in slow motion](media/practice-demos/visible-turns/seeing-the-turn.mp4) · [Check the frames](benchmarks/round-entry/visible-turns/film.json)

On the first board, the gap to the crossing shrank from 40 pixels to 32. Revision 59 asked to turn **200 milliseconds earlier**. A second and a half later, the two players were 12 pixels apart. On six fresh boards it led five at 30 seconds. At one minute it had **two wins, three losses and one tie**. I kept revision 50. [See both checkpoints](benchmarks/round-entry/visible-turns/README.md) · [Selection evidence](benchmarks/round-entry/visible-turns/outcome.json)

I submitted **revision 50** to Kaggle on December 30. Entry **60736555** was pending at the time of the receipt. My estimate going in was **0.1625**, with two previous scores to work from. [Submission receipt](benchmarks/round-entry/visible-turns/submission-r50.json) · [Forecast](benchmarks/public-calibration/r50.json)

## Same 299 decisions, different score

I gave SDCP two different boards. It pressed Space 76 times on each, for exactly the same lengths of time, at exactly the same moments. It scored **340** on one and **0** on the other. A model of consistency. [Compare all 299 decisions](benchmarks/round-entry/steering-return/rhythm.json)

It did learn to start another round. After 238 identical replies, the old player watched the title screen. The new one pressed Space for 100 milliseconds and got back in. Both finished with six points. [Watch them side by side](media/practice-demos/steering-return/second-turn.mp4) · [Check the frames](benchmarks/round-entry/steering-return/film.json)

Revision 58 won **five of eight** fresh pairs. It also turned a 13 and a 15 into two zeroes. I kept revision 50. [See all eight scores](benchmarks/round-entry/steering-return/README.md) · [Check the decision](benchmarks/round-entry/steering-return/outcome.json) · [Kaggle estimate](benchmarks/round-entry/steering-return/estimate.json)

## I lost the first round reading about the second

Both players started the game. At **0.60 seconds** the old one held Space for 400 ms. The new one held it for 100 ms. I’d taught it how to retry. It was already planning ahead. [Watch both games at half speed](media/practice-demos/round-permission/one-more-round.mp4) · [Check the recording](benchmarks/round-entry/round-permission/film.json)

I replayed the same screen with both notebooks. Adding permission to retry changed the first hold on both. The new player lost NOTTURN **0–6**. It also turned a minute of staring at the title screen into **22 points** on TWHOLS. [Compare the instructions](benchmarks/round-entry/round-permission/README.md) · [Inspect the first different reply](benchmarks/round-entry/round-permission/compare.json)

On 30 new instructions revision 50 got 12 right, revision 56 got 18 and revision 57 got **19**. I needed 25. Revision 50 stays selected. The public Kaggle estimate is **0.1625** with low confidence. [Selection](benchmarks/round-entry/round-permission/outcome.json) · [Estimate](benchmarks/round-entry/round-permission/estimate.json)

## A minute is a long time to press Space briefly

“Press Space briefly to start playing.” Revision 50 spent a minute considering it. Revision 56 pressed Space for **100 milliseconds** on the first try. [Watch both starts at half speed](media/practice-demos/short-press/a-brief-press.mp4) · [Check the frames and actions](benchmarks/round-entry/short-press/film.json)

I fixed two starts that failed last time. SDCP scored **5** and **41**. With a new instruction it went from **0 to 104** in DIVARR. Three ties, including one game where both players watched the title screen. [Compare all six games](benchmarks/round-entry/short-press/README.md)

The new reader understood **24 of 30** fresh instructions, up from 16. I set the cutoff at 25 before the test. Revision 50 stays selected. The public Kaggle estimate is **0.1625** with low confidence. [Selection result](benchmarks/round-entry/short-press/outcome.json) · [Check the estimate](benchmarks/round-entry/short-press/estimate.json)

## I taught it five more ways to press Space

I gave SDCP 30 new ways to start a game. It understood **25**, up from 20. Then I ran six games. Both versions started the same four. The other two got a minute each to admire the title screen. [See the instructions and scores](benchmarks/round-entry/repeated-controls/README.md)

![Recorded game screens with both players’ scores](benchmarks/round-entry/repeated-controls/comparison.png)

I kept revision 50. The Kaggle estimate is **0.1625** from two public scores, 0.164 and 0.161. I also fixed the scorer so a 30-second game can’t claim ten minutes of survival. [Check the estimate](benchmarks/round-entry/repeated-controls/estimate.json) · [Run the scorer](benchmarks/public-calibration/README.md)

## I saved two moves and spent them upstairs

SDCP was standing next to the stairs. It went up, came back and did it again. I got it to turn left on the second trip. It arrived **0.8 seconds sooner** with 19 battery left instead of 17. [See both decisions](benchmarks/maze-return-stairs/comparison.png)

On the next floor it went up and came back. Both players were on the same square with 15 battery left. I got the exact same **221** on screen, down to the last pixel. [Compare the two runs](benchmarks/maze-return-stairs/README.md)

Both attempts with the new player missed decisions. The scorer rejected both. I kept revision 50. [See what counted](benchmarks/maze-return-stairs/selection.json) · [Check the scoring rules](benchmarks/public-calibration/README.md)

## The title was gone

The game started. SDCP was still waiting for the title to disappear. I had it look for the edges of the letters. Only **14 of 332** marks still had one. [Watch it spot the difference in slow motion](media/practice-demos/opening-timing/the-title-was-gone.mp4) · [Inspect the frames and key presses](benchmarks/round-entry/opening-timing/film.json)

It squeezed 31 more presses into ROLLS. Still one point. In PARKING it was down 10 to 2 at halftime and won 22 to 10 in the last second. [See all eight games](benchmarks/round-entry/opening-timing/README.md)

I changed the wording about restarting. The new player kept the same opening moves in **8 of 8** games, up from **0 of 8**. It won three, tied three and lost two. I had allowed one loss, so I kept revision 50. [Compare all 4,784 replies](benchmarks/round-entry/opening-timing/summary.json) · [Check the decision](benchmarks/round-entry/opening-timing/outcome.json)

## What does 32 out of 48 buy on Kaggle?

I got SDCP from **3/48 to 32/48** on six practice games. My public Kaggle score went from **0.164 to 0.161**. I got very good at those six games. [See both submissions](benchmarks/first-moves/leaderboard.json)

I built a scorer around Kaggle’s human references and sixteen games per split. The two ranked notebooks made the same progress in the first 30 seconds of all four sample games. That leaves me with a low-confidence estimate of **0.1625**. [Run the scorer](benchmarks/public-calibration/README.md) · [Check the forecast](benchmarks/public-calibration/r50.json)

Then I let both the last ranked notebook and revision 52 play for ten minutes per game. All **11,996** decision pictures and replies matched. Even the lower reading put the four games alone at 0.1738, above the ranked notebook’s 0.161 for all sixteen. The scorer flags that mismatch and withholds the adjustment. [Inspect the calculation](benchmarks/public-calibration/ten-minutes.json) · [Check the runs](benchmarks/public-calibration/receipts.json)

## One more

I taught SDCP 19 more ways to read the instructions. Then I had two other agents write new instructions. Both versions got **22 out of 30**. [Read the blind test](benchmarks/round-entry/round-clauses/README.md)

“One tap of Space starts the game.” That part worked. I added “Lost? One more starts a new round.” SDCP spent the entire minute admiring the title screen. [Replay the first decision](benchmarks/round-entry/round-clauses/baseline.json)

Six games, six ties. Both players sat out three of them. I kept revision 50. [Compare the runs](benchmarks/round-entry/round-clauses/summary.json) · [Check the selection](benchmarks/round-entry/round-clauses/outcome.json)

![PARKING after 54.95 seconds. The original directions led to 30 points. With the new wording SDCP was still on the title screen.](benchmarks/round-entry/round-clauses/comparison.png)

## Skip the tap

The runner was heading straight for the ledge. I had it turn around. Excellent reflexes. [Watch the missed landing and the fix in slow motion](media/practice-demos/monochrome/skip-the-tap.mp4)

SDCP used to look for a splash of color. The runner and the platforms are gray. I taught it to track the dark pixels and measure how far they move relative to each ledge. At 3.2 seconds it saw it was already on course and left Space alone. [See the tracked pixels and key presses](benchmarks/round-entry/monochrome/film.json)

Revision 50 won all three new one-minute starts in TILTED, **529 to 312** in total. In ten minutes it pressed Space 283 fewer times and scored **255 to 175**. I picked it as the next local candidate. [Compare the scoreboards](benchmarks/round-entry/monochrome/scores.png) · [Read the test and results](benchmarks/round-entry/monochrome/README.md) · [Four Kaggle samples](benchmarks/round-entry/monochrome/sample.json)

## Four frames after a late jump

At 30 seconds, revision 49 was winning all six tests. I made the tactical error of running them for a minute. [Watch the comparison and the final scores](media/practice-demos/takeoff/four-frames-late.mp4)

I delayed one key press. Revision 49 uses four pictures to work out which way the block was moving before the key took effect. With a quarter-second delay, that took the score from **462 to 1,234**. [See what it measured](benchmarks/round-entry/takeoff/takeoff.json)

At a minute it had won three of the four familiar timings and lost both new ones. Under the ordinary clock both players reached **1,775** in ten minutes. I kept **revision 48** as the local candidate. [All results and the selection rules](benchmarks/round-entry/takeoff/README.md) · [Scoreboards](benchmarks/round-entry/takeoff/scores.png) · [Four Kaggle samples](benchmarks/round-entry/takeoff/sample.json)

## Turn in midair

I checked 446 jumps. Every press of Space turned the block around. This explained how SDCP kept missing platforms it was heading straight for. [Watch both players in slow motion](media/practice-demos/landing/turn-in-midair.mp4)

SDCP now checks where it would land if it tapped now or waited another 200 milliseconds. In ten minutes of JUJUMP, I counted **121 landings** from the video, up from **57**. The best score went from **441 to 1,775**. [Compare the scoreboards](benchmarks/round-entry/landing/scores.png) · [See the test and the player](benchmarks/round-entry/landing/README.md)

Revision 48 won all five one-minute comparisons and takes the local candidate spot. Delaying a single reply by 250 milliseconds still cut its score from 1,234 to 462. I used the same practice game and seed throughout. [All five comparisons](benchmarks/round-entry/landing/episodes/summary.json) · [Four Kaggle samples](benchmarks/round-entry/landing/sample.json)

## Read the button

I changed “[Tap] Fire / Split” to “Tap Space to fire / split.” SDCP spent a minute on the title screen. All 299 decisions were to leave it there. [Watch both players in slow motion](media/practice-demos/named-controls/read-the-button.mp4)

I fixed how SDCP connects a written instruction to the key. It now handles **42 of 56** start and retry descriptions, up from **2**. With the labels back in place, all 7,194 actions matched. [Compare the inputs](benchmarks/round-entry/named-controls/equivalence.json)

I froze both players before drawing two new games. In ten minutes revision 47 beat revision 46 **441 to 18** in JUJUMP and **177 to 30** in REFLECTOR. It also won four one-minute rematches and takes the local candidate spot. [See all six results](benchmarks/round-entry/named-controls/README.md) · [Four Kaggle samples](benchmarks/round-entry/named-controls/sample.json)

## Wait one turn

I got SDCP to fire more often by asking it to press the button less. [Watch both players in slow motion](media/practice-demos/flight-time/wait-one-turn.mp4)

Four pictures told it the first shot would still be on screen when it tried to fire again. It waited 200 milliseconds. Across five openings that meant **30 fewer releases and 27 more shots**. The typical gap between shots fell from 2.4 seconds to 1.6. [Count the shots](benchmarks/round-entry/flight-time/departures.json)

Revision 46 beat revision 44 in all ten one-minute comparisons. Over ten minutes it scored **589 to 230** in MORTAR and **456 to 134** in THROWM. It takes the local candidate spot. Revision 45 still beat it twice in the long MORTAR runs. [See every result and the scoreboards](benchmarks/round-entry/flight-time/README.md) · [Four Kaggle sample checks](benchmarks/round-entry/flight-time/sample.json)

## Hold to aim

The game said to hold Space to aim. SDCP had been tapping it for exactly 100 milliseconds. Every time. [Watch the slow-motion comparison](media/practice-demos/release-aim/hold-to-aim.mp4)

I taught it to try a few holds and watch where each shot went. In THROWM it saw a target high on the left and picked 750 ms. A second later the target had dropped, so it picked 600 ms. It won all five runs. [See what it measured](benchmarks/round-entry/release-aim/choices.json)

In MORTAR it found the widest shot and spent most of the minute getting around to scoring. It lost three times. I’d set the limit at two, so **revision 44 stays the candidate**. [All ten comparisons](benchmarks/round-entry/release-aim/README.md) · [Four Kaggle sample checks](benchmarks/round-entry/release-aim/sample.json)

Then I let both players run for ten minutes. The slow starter finished **595 to 230** in MORTAR and **456 to 134** in THROWM. That was one run each at ordinary speed. [See the four scoreboards and the minute-by-minute results](benchmarks/round-entry/release-aim/README.md#ten-minutes-per-game)

## Press start again

I gave SDCP ten minutes. It played for fifty seconds and spent the rest of the time admiring the title screen. I taught it to recognize that screen when it came back. [Watch the slow-motion comparison](media/practice-demos/returning-title/press-start-again.mp4)

Same seed, same instructions. Revision 44 played nine rounds of DMISSILE and raised its best from **19 to 48**. The other two practice games got two extra rounds each and exactly zero extra points. [Check all three games](benchmarks/round-entry/returning-title/README.md)

I also found out it forgot all eight completed DMISSILE results. The next target took longer to appear than the player was willing to wait before discarding a score. [See the timing and score from each round](benchmarks/round-entry/returning-title/rounds.json)

## Eight missed turns

I delayed one reply per player by 1.65 seconds. Both missed eight turns. The counter was still showing the right answer when they got back. Revision 42 skipped. Revision 43 pressed Space and won the COUNT opening **1–0**. [Check both live runs](benchmarks/round-entry/sampled-history/opening.json)

![Both players see a single diamond. The earlier player misses the point and the new player gets it.](benchmarks/round-entry/sampled-history/comparison.png)

The browser drops some older pictures while the player thinks. I fixed how SDCP checks the times on the pictures it gets back. Across two practice games it recovered **20 of 20** presses after long delays. Previously it missed all 20. [Repeat the timing tests](benchmarks/round-entry/sampled-history/README.md)

I also gave revision 42 a full ten minutes on DMISSILE. It scored 19 and spent the last **8 minutes 53 seconds** looking at the start screen. Revision 43 reproduced all 2,999 decisions, including that one. [See the ten-minute run](benchmarks/round-entry/sampled-history/duration.json)

## One plus two

The first target took almost four seconds to appear. My old player gave up after 1.2. Revision 42 waited and won the DMISSILE practice rematch **19–0**. [Watch both games in slow motion](media/practice-demos/visual-cues/one-plus-two.mp4)

It tapped every 0.40 seconds. Sixteen of those points came in under five seconds when the missile flew through a group of targets. I still need to teach it to aim. [Check both one-minute rematches](benchmarks/round-entry/visual-cues/episodes/summary.json)

In COUNT I taught it to count triangles and diamonds together. It won **3–1**. The next question had three kinds of squares. [See what the player saw](benchmarks/round-entry/visual-cues/README.md)

I drew 32 new questions with two examples each after fixing both players for the test. Revision 41 skipped all 32. Revision 42 got all 32 right. Both left 32 invalid questions alone. [Check the questions and answers](benchmarks/round-entry/visual-cues/boards-candidate.json)

## One missed turn

I made both players wait a quarter of a second. Revision 40 took the rest of the minute off. [Watch the missed turn at 20× slower speed](media/practice-demos/late-skip/one-missed-turn.mp4)

The counter reached one while both players were waiting. They missed their usual chance to tap. Revision 41 saw the answer was still there, pressed Space and won the COUNT practice rematch **1–0**. It still missed the question with two kinds of shapes. [Check the live actions and score](benchmarks/round-entry/late-skip/live.json)

I delayed one reply in 13 recordings. At 200 ms, the old player missed **13 of 13** next presses. The new one made all 13. With two delays in a row, it matched every remaining move in all 23 tests. [Repeat the experiment](benchmarks/round-entry/late-skip/README.md) · [Check all 23 replays](benchmarks/round-entry/late-skip/repeat-candidate.json)

## One diamond

I taught SDCP to count to one. It took four seconds. Most of that was waiting for the game to catch up. [Watch the point and the next question](media/practice-demos/still-questions/one-diamond.mp4)

In COUNT, revision 40 picked out the one diamond among two triangles. It waited for the counter to read one, tapped Space and won the rematch **1–0**. In DMISSILE it finally started the game. By the time the first target appeared, it had stopped looking for movement. That one finished **0–0**. [Compare the recorded actions and scores](benchmarks/round-entry/still-questions/episodes/summary.json)

The new reader solved **32 of 32** generated puzzles with a single example. The old one solved zero. Both skipped 24 incomplete puzzles. I also told it to skip questions showing two examples. The very next question in the game showed a triangle and a diamond. It wanted the sum. [See what I tested and what I missed](benchmarks/round-entry/still-questions/README.md) · [Inspect all 32 pairs](benchmarks/round-entry/still-questions/puzzles-candidate.json)

## After the first tap

I taught SDCP to keep playing after it starts a game. It scored a point in BWALLS, then tried to shoot the words GAME OVER. [Watch revisions 38 and 39 side by side](media/practice-demos/first-round/after-the-tap.mp4)

In LIFTUP the new player held Space to move up and lasted **5.4 seconds longer**. Both scored zero. I wanted a win on at least one of two new games. Both ended **0–0**. [Check all four games](benchmarks/round-entry/first-round/episodes/summary.json)

In COUNT the right answer was one. The player gave up waiting for movement before the counter got there. In DMISSILE it waited a full minute on the title screen. I changed “Launch” to “Fire” in a replay of the instructions. It pressed Space immediately. [Inspect the two replay tests](benchmarks/round-entry/first-round/replay-candidate.json) · [See what the small vision model predicted](benchmarks/round-entry/first-round/README.md#did-the-small-model-predict-the-result-of-a-press)

## One tap to start

My previous player spent a minute looking at the title screen. My new one got to GAME OVER in under 12 seconds. Progress. [Watch LIFTUP side by side at half speed](media/practice-demos/single-opening/one-tap.mp4)

Revision 37 could miss the first move if it didn’t know how to restart. I let revision 38 make one clearly instructed tap. On 16 new ways to say “start the game,” correct openings went from **2 to 10**. My target was 12. Both players waited on all 16 instructions where a tap would be wrong. [Read the instructions](benchmarks/round-entry/single-opening/deck.json) · [Check every comparison](benchmarks/round-entry/single-opening/outcome.json)

In LIFTUP the new player tapped Space to start, then never held it to move up. In BWALLS the old player pressed three times and the new player pressed once. Both games finished **0–0**. [See the actions and scores](benchmarks/round-entry/single-opening/episodes/summary.json) · [Rebuild the notebooks and replay the recordings](benchmarks/round-entry/single-opening/README.md)

## One more way to say “play again”

I gave two versions of SDCP one button, two games and four minutes between them. They had **1,196 chances to press it**. They passed on all 1,196. Both scored zero in RPS and TPUNCH. The slowest reply took 17 ms out of the 200 ms between turns. [Check both games](benchmarks/round-entry/round-roles/episodes/summary.json)

I replayed the first picture of TPUNCH and changed only the sentence about what to do **after losing**. Revision 37 immediately pressed Space. It had understood how to start all along. [Try the sentences one at a time](benchmarks/round-entry/round-roles/opening.json)

Revision 37 understood all 16 examples from the previous test. When two writers gave it 16 new ways to say the same thing, it understood **4**, up from **3** for revision 35. My target was 12. With the extra instruction it reproduced all 598 decisions across two familiar recordings. Neither player chose timed play on any of the 16 misleading lines, though both tried an ordinary opening press on six. [See every result](benchmarks/round-entry/round-roles/outcome.json) · [Rebuild the players and check the recordings](benchmarks/round-entry/round-roles/README.md)

![The extra instruction that reproduced all 299 actions in both DIVARR and PARKING.](benchmarks/round-entry/round-roles/comparison.png)

## Two lost ships

At 57.8 seconds my arcade pilot lost a ship. At 140.8 it lost another near the same spot, going the same way. I taught revision 36 to remember those losses. When both pilots saw the same picture at 145.8 seconds, revision 35 steered down and revision 36 steered up. The old route kept the next ship for **15.6 seconds**. The pilot taking the detour lost its next ship after **9.2 seconds**. [Watch the two pilots at half speed](media/practice-demos/stock-flight-patrol/two-lost-ships.mp4)

Each pilot had ten minutes on each of two layouts of Asteroid Capitalist. The best single-game balance went from **$3,150 to $3,390** on the original course and **$2,580 to $2,410** on the new seed. My target was to improve at least one without losing ground on the other. Revision 36 missed that target. Kaggle supplies the leaderboard score in a separate ranked run. [See cash, restarts and lost ships](benchmarks/round-entry/stock-flight/grades/outcome.json) · [Regrade the original pictures](benchmarks/round-entry/stock-flight/README.md)

## Can the player read the start instructions?

I changed how I said “play again” and five one-button games went from scoring to sitting still. I changed how the player reads the start and restart instructions, then ran two of those games again. In one minute DIVARR went from **0 to 244 points** and PARKING from **0 to 30**.

![Actual DIVARR game pictures at the same instant, with the two players’ scores and Space presses.](benchmarks/round-entry/round-instructions/comparison.png)

I froze the notebook and asked two writers for new instructions. My old player understood **0 of 16** valid ways to start and play again. Revision 35 understood **2 of 16**. I wanted 12. Neither switched on its timed controls for any of the 16 misleading instructions. [Read every instruction and see what the player did](benchmarks/round-entry/round-instructions/holdout-candidate.json)

By the draw rules, the two lines it understood were also the ones used for live play. On two previously unused practice games, the one-minute scores went from **1 to 3** in VBOMB and **0 to 0** in DLASER. Revision 35 stays experimental. [Original pictures and game results](benchmarks/round-entry/round-instructions/episodes/summary.json) · [Reproduce all tests](benchmarks/round-entry/round-instructions/README.md) · [Registered comparison](https://github.com/lucronn/sdcp/issues/399#issuecomment-8213830692)

## One late hop

I held up the first hop in each run of Parcel Dash by a quarter of a second. The game kept moving. The first hop registered for both. My old player waited the other 24 seconds for a receipt it had already seen.

Revision 34 read the receipt, waited for the key to come up and checked the robot’s new row against the traffic. The old player finished **1 of 8 rows**. The new one reached **all 8 in 9.5 seconds**. They saw the same first 120 pictures. The replay pauses where they choose different moves. [Watch both sides](media/practice-demos/late-road-reply/one-late-hop.mp4) · [Original camera and key records](benchmarks/round-entry/late-road-reply/live.json) · [Rebuild and repeat the race](benchmarks/round-entry/late-road-reply/README.md)

I ran this on one familiar practice game. Without the delay, both versions made the same 149 moves. The fix also recovered when I simulated a longer delay or a refusal. [Timing and refusal tests](benchmarks/round-entry/late-road-reply/recovered.json) · [Changes to the player](benchmarks/round-entry/late-road-reply/road.patch)

## What one missed tap costs

I replayed twelve games and left out one Space tap at a time. Both players saw the same pictures until the tap was due. Every later command matched. Ten seconds later tapping had won **2** comparisons, skipping had won **5**, and **17 of 24** were tied.

In TEETER, tapping at 12.2 seconds won 9–8. Tapping at 30.2 seconds lost 17–19. Same game, same key. Timing turns out to be part of the game.

![Original game pictures comparing the timer and one skipped tap.](benchmarks/round-entry/one-less-tap/comparison.png)

I wanted six decisions across four games where one move earned more points, with wins for both choices. I got **7 decisions across 6 games**. These are training examples from known practice games. [All twelve scores and how to reproduce them](benchmarks/round-entry/one-less-tap/README.md) · [Five- and ten-second results](benchmarks/round-entry/one-less-tap/results.json) · [Registered comparison](https://github.com/lucronn/sdcp/issues/399#issuecomment-8212855280)

## What changes if I tap Space?

I trained a tiny vision model on sixteen games and gave it twelve others. It sees four pictures and knows whether Space is down. It has to predict where the screen will change over a fifth of a second.

Its prediction error was **34% lower** than the error from repeating the last motion. Then I told it what I was about to press. It got slightly worse.

![The model forecasts the effect of tapping Space or waiting in two games, then compares each prediction with the recorded screen change.](benchmarks/round-entry/press-forecast/comparison.png)

I found 23 spots where two players had seen and done the same things and then made different moves. Five pairs looked identical afterward. The model matched **17 of the other 18** to the right move. All 18 came in the first 0.6 seconds. Apparently I’ve given it a great deal of practice at starting games.

I kept it out of the player. Adding the next move reduced error on just one of the twelve games. [Train in Colab](https://colab.research.google.com/github/lucronn/sdcp/blob/main/benchmarks/round-entry/press-forecast/train.ipynb) · [Method and figures](benchmarks/round-entry/press-forecast/README.md) · [Results for 9,930 forecasts](benchmarks/round-entry/press-forecast/results.json) · [The 23 pairs](benchmarks/round-entry/press-forecast/pairs.npz)

## I taught it to wait for the swing

In AERIALBAR, SDCP tried six different gaps between taps. After 63 presses it had zero points. The game said “Hold” to fly.

I tried holding the button. Still zero.

Then I let SDCP watch the blue acrobat and wait for the swing back. It tried the same 400 ms press 3.2 seconds later, scored **38 points** and immediately died. [Watch the slow replay](media/practice-demos/restart-phrases/watch-the-swing.mp4) · [Timing comparison](benchmarks/round-entry/restart-phrases/timing.json)

To see if it actually read the score, I changed one digit in one picture. All 101 earlier moves matched. A six made it keep tapping. A zero made it wait. [Score experiment](benchmarks/round-entry/restart-phrases/intervene.json) · [Sixteen familiar games](benchmarks/round-entry/restart-phrases/comparison.json)

I froze revision 33 and drew twelve new games. It scored on **10 of 12** with the usual instructions and **5 of 12** when I changed how I said “play again”. I’d aimed for six. It beat my last ranked player on five games and tied on seven. A timer beat it six times. [All twelve first attempts](benchmarks/round-entry/restart-phrases/transfer/summary.json) · [How to reproduce them](benchmarks/round-entry/restart-phrases/README.md)

I fine-tuned a small model on Colab to read the controls. It recognized **15 of 24** valid instructions. My old reader recognized two. Between them they also accepted two of the 24 instructions they should have rejected. I kept the model out of the player. [Open in Colab](https://colab.research.google.com/github/lucronn/sdcp/blob/main/benchmarks/round-entry/control-reader/train.ipynb) · [How I tested it](benchmarks/round-entry/control-reader/README.md) · [All 48 decisions](benchmarks/round-entry/control-reader/results.json)

## I lost to a timer

I gave my AI one button. It lost 29–8 to a timer.

SDCP scored six on its first try, then changed how long it pressed Space. I let it try the short taps once more if it saw the points twice. It reached **29**. To check what it was reading, I replaced just the score with zeros and put the sixes back one picture at a time. It took both to change the next move. [Watch the slow replay](media/practice-demos/paired-controls/one-more-jump.mp4)

Revision 31 improved two scores on twelve familiar games. I froze the player and tried four new games. I wanted one win against revision 30. I got four ties. [First attempts](benchmarks/round-entry/paired-controls/transfer/summary.json) · [Score test](benchmarks/round-entry/paired-controls/intervene.json) · [All sixteen scores](benchmarks/round-entry/paired-controls/README.md)

One of the ties was 0–0. PIZZAARROW said “[Release] Release”. Both players treated that as a conflict and spent the minute looking at the title screen. The timer got 511.

I fixed the instruction reader. On the rematch, revision 32 scored **1,474**. Every move in the other fifteen games matched. This was a local practice run on a game I’d already seen. My best Kaggle score is **0.164**. [Rematch and rebuild instructions](benchmarks/round-entry/release-label/README.md) · [4,784 replay checks](benchmarks/round-entry/release-label/comparison.json) · [Original scores](benchmarks/first-moves/leaderboard.json)

## I taught SDCP to walk

The instructions said “Hold to walk.” My AI sent 118 commands to press Space and scored two points. I have since read the instructions.

After the tap to start, SDCP now holds Space for 1.3 seconds to walk. It scored **27 points with 39 press commands**. The bars under the two games show when Space was down. [Watch both players in slow motion](media/practice-demos/combined-movement/hold-to-walk.mp4)

Revision 30 also includes the fixes for board turns and fast score changes. I ran all three together on twelve familiar games, one seed each. Three scores improved over revision 29 and nine tied. Against a timer tapping every 0.4 seconds, SDCP went from three wins to six. The timer still won three.

Revision 30’s leaderboard score is unknown. My latest ranked entry scored **0.161** on December 29, 2026 at 05:41 UTC. My best remains **0.164** from December 28. [Competition leaderboard](https://www.kaggle.com/competitions/generalist-gaming-agent/leaderboard)

[All twelve scores](benchmarks/round-entry/combined/README.md) · [Four live runs](benchmarks/round-entry/combined/live.json) · [Compare the two builds](benchmarks/round-entry/combined/qualification.json) · [Walking change](benchmarks/round-entry/combined/movement.patch) · [Private Kaggle check](benchmarks/round-entry/combined/qualified.json)

## I taught SDCP when to leave Space alone

A single tap to start ROLFRG scored **276**. My AI managed **146** with 73 taps. Strong case for the off switch.

SDCP was waiting to see zero twice so it could tell a new game had started. The score went 0, 1, 2, 3. It missed all nine starts.

I taught it to look for those first few numbers again after a restart. When the points went up in equal steps, it tried leaving Space alone for one life. That earned 276. On its second life it tried one tap a second and reached **460**. [Watch the decision in slow motion](media/practice-demos/rising-score/one-two-three.mp4)

I made this change on a copy of revision 29 and tested it on nine familiar games. ROLFRG was the only game where it changed a move. I played that one again on the same seed and checked all 2,691 decisions across the nine games.

[Scores and timings](benchmarks/round-entry/rising-score/experiment.json) · [What the player saw](benchmarks/round-entry/rising-score/README.md) · [Player code](benchmarks/round-entry/rising-score/rising.patch) · [The original six-game draw](benchmarks/round-entry/score-feedback/summary.json)

## The gray tile SDCP missed

I changed how SDCP sees color. On one familiar game it went from **0 points to 49**. It also went from 68 taps to 20. Apparently the space bar was fine.

Watch the gray tile. It stays put while the others turn. That’s how SDCP finds the center of the board. Later a yellow line runs through it, and my first attempt loses track of the board. [Slow side-by-side replay](media/practice-demos/tap-response/the-gray-tile.mp4)

Both players saw the same first 500 pictures. At 24.8 seconds the new one could see all eleven tiles and checked four possible landings. Waiting was the only way to put the incoming yellow next to another yellow.

I ran both versions live on FORFOUR. On the other five development games, both matched every move from revision 29. This experiment uses a separate copy of the player.

[The decision at 24.8 seconds](benchmarks/round-entry/tap-response/contrast.json) · [Six familiar games](benchmarks/round-entry/tap-response/README.md) · [Scores and replay checks](benchmarks/round-entry/tap-response/compare.json) · [Player code](benchmarks/round-entry/tap-response/turn.patch)

## I tried the same player on six new games

I let SDCP read the score so it could learn from a bad run. That took it from 2 to 24 points on JUMP ON, a game I used during development. [The 0.6-second wait in JUMP ON](media/practice-demos/score-feedback/six-tenths.mp4)

Then I froze the code and drew six new games. Each got one minute. SDCP scored in **all six**, tied its previous version five times and lost once. On ANTLION it pressed Space 118 times and scored 2. The old player pressed it 39 times and scored 27.

I wanted two wins against a timer that taps every 0.4 seconds. I got one. By one point.

I checked all 10,764 decisions across 36 runs. The notebook passed a private Kaggle CPU run. These game scores came from the practice SDK.

[Draw and rules](https://github.com/lucronn/sdcp/issues/399#issuecomment-8205711959) · [All 36 runs](benchmarks/round-entry/score-feedback/summary.json) · [Results and missed targets](benchmarks/round-entry/score-feedback/README.md#six-games-i-set-aside) · [Scores after each start](benchmarks/round-entry/score-feedback/starts.json)

## I let my AI read the score

My AI went from **2 points to 24** in JUMP ON. My big idea was to let it read the number in the corner.

The old version repeated a run that lasted 14.65 seconds and earned one point. The new version picked the shorter one that earned two. Watch it wait an extra **0.6 seconds** before tapping Space. Both players saw the same first 800 pictures. [Slow side-by-side replay](media/practice-demos/score-feedback/six-tenths.mp4)

I replayed the original pictures and took the score out of that decision. All 299 old replies came back.

Across the six games I used during development, SDCP beat the previous version three times and tied three. A timer tapping every 0.4 seconds still beat it in FROOOOG.

[All six results](benchmarks/round-entry/score-feedback/README.md) · [Readings and key presses](benchmarks/round-entry/score-feedback/decision.json) · [Replay test](benchmarks/round-entry/score-feedback/ablation.json) · [Practice measurements](benchmarks/round-entry/score-feedback/rematches.json)

## Can my AI beat a metronome?

In one game out of six, yes. The metronome taps Space every 0.4 seconds.

I gave SDCP a way to measure what a tap does. In the [slow side-by-side replay](media/practice-demos/one-key-timing/sdcp-vs-a-metronome.mp4), the green blob falls ten pixels before the tap arrives and one pixel after. That gives SDCP enough to time the next jump. In UP SHOT, it works out where a falling target will be when the key goes down.

I used those two games to build it. Then I froze the player and drew six others. My previous version sat through all six. The new one started five and scored in **three**. The timer won four. They tied once.

SDCP beat the timer **31–27** in TEETER. My third player pressed Space once and went home with **35**.

In JUMP ON, SDCP repeated the timing that kept the screen moving longest. It passed up the one that scored twice as much. I wrote that rule.

[All six results](benchmarks/round-entry/one-key/README.md) · [Measurements](benchmarks/round-entry/one-key/summary.json) · [What SDCP saw](benchmarks/round-entry/one-key/moments.json) · [Recorded moves](benchmarks/round-entry/one-key/games) · [Test plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8203537234)

## Twenty-seven space bars

I found out why SDCP couldn’t lose at Kiln Four. It never pressed Enter.

It was waiting for a win before starting its first game. When I showed it the board, it saw **27 possible Space labels** in the rims of the empty slots.

I separated the first move from the rematch rule and taught the reader to check the rows of holes. SDCP **won in six moves, 6.5 seconds in**. Then the victory banner covered two discs and it spent the next round admiring its work.

The [slow side-by-side replay](media/practice-demos/board-openings/twenty-seven-space-bars.mp4) also shows how a tiny moving radar kept a perfectly still minefield off limits. It opened one safe square there.

Correct openings on 48 newly drawn boards rose from **5 to 48**. The player waited in all 144 cases where it should. Across 114 familiar local practice games the score went from **738 to 745 out of 912**. The [timing report](benchmarks/round-entry/board-openings/timing.json) includes all eight attempts at the separate four-game check.

[Comparison](benchmarks/round-entry/board-openings/README.md) · [Measurements](benchmarks/round-entry/board-openings/summary.json) · [Winning frame](benchmarks/round-entry/board-openings/photos/columns-last.jpg) · [Recorded moves](benchmarks/round-entry/board-openings/readings.json) · [Registered test](https://github.com/lucronn/sdcp/issues/399#issuecomment-8202374555)

## Six mines in three squares

I taught SDCP that a blank square meant zero. I forgot to teach it what a zero looked like.

It read a printed zero as a six and spent 28 seconds waiting for the other three squares to turn up.

The new reader fills the hole in the digit and checks how far it extends. In Moon Survey it saw three safe moves and asked for the next square in **2.4 milliseconds**. It opened **25 safe squares**, up from one, and hit zero mines. The [slow replay](media/practice-demos/printed-zero/six-mines-three-squares.mp4) shows the original pixels and gives the click twenty times as much screen time.

It read **119 of 120** new zeroes correctly. It called the other one an eight. Across 19 familiar practice fields the score rose from **31 to 45 out of 152**. Two games improved and the other 17 repeated every move. My practice judge only counts the first eight safe clicks per game.

[Comparison](benchmarks/round-entry/printed-zero/README.md) · [Measurements](benchmarks/round-entry/printed-zero/summary.json) · [Clicks and clues](benchmarks/round-entry/printed-zero/readings.json) · [Registered test](https://github.com/lucronn/sdcp/issues/399#issuecomment-8200416519)

## The second Space

The game said “Press Space to run, then tap Space to jump.” SDCP got the first part right and spent the next 148 turns watching a hare hit crates.

I found that bug by trying two recent players on **114 familiar practice games**. Revision 24 scored **716/912**, up from **696** for revision 19. It did better in four games and tied the other 110. Both scored zero on a game an older build had already beaten.

The word “Space” stayed on screen after the game started. I taught SDCP to check the words beside it, confirm the key was up and look for movement. It tracked the gap to the crate from 114 pixels down to 49, estimated it had 0.45 seconds left and sent a jump command in **4.8 ms**.

The new player cleared **13 crates**. My test stops counting at eight. The [slow replay](media/practice-demos/second-space/the-second-space.mp4) gives the first jump twenty times as much screen time as the hare got.

Revision 25 made the jump on 24 of 24 altered layouts, waited on all 96 misleading ones and repeated every move on the other 18 runners. These are local practice results. The 114-game check needed 34 new recordings. Reusing identical pictures brought them down from 49.8 MB to **19.4 MB**.

[Jump comparison](benchmarks/round-entry/jump-label/README.md) · [What SDCP saw](benchmarks/round-entry/jump-label/sight.json) · [All 19 runners](benchmarks/round-entry/jump-label/summary.json) · [114-game replay](benchmarks/round-entry/tour/README.md) · [All 342 scores](benchmarks/round-entry/tour/summary.json) · [Test plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8199417334)

## Eight more pixels

I changed how SDCP reads one blurry pixel. It went from stalling at 13–26 to winning **61–3**. My practice test gave both versions a perfect score. It only counted the first eight moves.

An orange dot covered the middle of a black disc. One of the sixteen pixels I checked around it looked too much like the board. I added eight more checks on the same picture. Now SDCP can confirm the disc and follow White’s reply.

At 18 seconds, SDCP found twelve legal moves. It chose one in **46.7 ms**, flipped six pieces and tied the game. The [slow replay](media/practice-demos/eight-more-pixels/one-pixel.mp4) shows the pixels, the move it picked and the six flips at one-twentieth speed.

I also tried sixteen new games against opponents that pick legal moves at random. SDCP finished and won **14**, up from **13**. It still stalled twice, once while leading 46–6. The same six local practice games scored **41/48**. All 3,130 decisions matched on replay.

[How it works](benchmarks/round-entry/contrast-checks/README.md) · [Measurements](benchmarks/round-entry/contrast-checks/summary.json) · [Search and predicted flips](benchmarks/round-entry/contrast-checks/sample-tests.json) · [Registered test](https://github.com/lucronn/sdcp/issues/399#issuecomment-8198104204)

## One disc left

I gave SDCP full marks for a game it was losing 25–1. My test counted the first eight legal moves. I’ve since asked it to stay for the rest of the game.

In Tide Stones, the same orange dot can mean “you can play here” or “a disc just landed here.” I taught SDCP to look around the dot, check which pieces flipped and work out whose turn it is. The [two-minute replay](media/practice-demos/marked-reply/one-disc-left.mp4) slows the action to one-tenth speed and shows the pixels behind each decision.

On 24 new positions where the opponent had to pass, SDCP went from **0 to 23 legal replies**. It held back on all 96 damaged pictures and refused inputs. In the same 45-second game, the three versions played **11, 17 and 18 moves**. One pixel failed a color check on move 18. Black still had 12 legal moves when time ran out.

I missed the target of 23 moves and a finished game. Six familiar local games still scored **41/48**. All 3,130 responses matched on replay.

[First comparison](benchmarks/round-entry/marked/README.md) · [Second comparison](benchmarks/round-entry/passes/README.md) · [Measurements](benchmarks/round-entry/passes/summary.json) · [Pixel samples](benchmarks/round-entry/passes/last-move.json) · [Test plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8197027560)

## Another round

SDCP won in eight seconds. Then it spent the next twenty waiting for a disc it had already played.

I fixed that. When the rules promise another match, SDCP now checks that its last disc finished the game. It looks at all 42 spaces twice. Once it sees the same empty board both times, it plays again. In the [slow replay](media/practice-demos/second-match/another-round.mp4), both versions win the first match. The new one wins two more before the clock runs out.

That took Orchard Four from 6/8 to 8/8 and the same six local practice games from **39/48 to 41/48**. The other five scores held. I also cut the space needed for the new recordings from 20.17 MB to 1.05 MB by reusing pictures from the previous run. All 2,682 decisions matched on replay.

[Comparison](benchmarks/round-entry/rematches/README.md) · [Measurements](benchmarks/round-entry/rematches/summary.json) · [Recorded boards](benchmarks/round-entry/rematches/boundary.json) · [Test plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8195068714)

## Four frames ahead

The previous version started both games and then spent 29 seconds admiring its work.

I taught SDCP to match “targets” to “buoys” and check the nearby shades of green before it shoots. In the [slow replay](media/practice-demos/paired-motion/four-frames-ahead.mp4), the red buoy is moving left. Four frames pass before a click lands. SDCP aims 14 pixels ahead and [the point appears 350 ms after its decision](benchmarks/round-entry/pairing/motion.json).

On the same six practice games I got **39/48**, up from 23/48. Drift Buoys and Parcel Pop both went from zero to eight. The other four scores held. Seven of the nine missing points are in Copper Range.

[See the comparison](benchmarks/round-entry/pairing/README.md) · [Check the counts](benchmarks/round-entry/pairing/summary.json) · [Test plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8193932305)

## SDCP in motion

The first click took 0.30 seconds to earn a point. I spent 72 seconds explaining it. [Watch the narrated slow replay](media/practice-demos/command-vision/inside-sdcp.mp4) to see the [four positions](benchmarks/round-entry/caption/showcase/track.json) that decided where to click, then the [gap and speed](benchmarks/round-entry/caption/showcase/runner.json) that decided when to jump.

I sent GPT-6.2 Sol the same twelve road scenes twice. Once as screenshots, once as positions measured by SDCP. It answered within 1.5 seconds on two screenshots and nine sets of measurements. On turn nine it made exactly the same choice both times. Coast.

[Watch the 52-second cut](media/practice-demos/command-vision/sdcp-in-motion.mp4) · [Check the timings and replays](benchmarks/round-entry/caption/showcase/README.md) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## Six crates cleared and six ties

Last time, SDCP spent 30 seconds reading “Press Space to start.” I fixed the way it reads that line. It started the game and ran straight into a crate.

After a second fix it [cleared six crates](benchmarks/round-entry/caption/rematch/runner-596.jpg). Across six familiar games the score went from 9 to 31 out of 48. I also tried 12 JPEG settings on 54 opening screens. Correct starts went from 624 to 642 out of 648.

Then I tried six new games. Both versions scored 23/48 and made the same 894 decisions. In [Drift Buoys](benchmarks/round-entry/caption/fresh/aim-596.jpg) the player clicked Play and spent the remaining 29 seconds enjoying the view. I missed my target of beating the previous version in at least one new game.

[Six unfamiliar games](media/practice-demos/caption-play/fresh.mp4) · [Six rematches](media/practice-demos/caption-play/rematch.mp4)

[How I tested it](benchmarks/round-entry/caption/README.md) · [First attempts](benchmarks/round-entry/caption/fresh/results.json) · [Rematches](benchmarks/round-entry/caption/rematch/results.json) · [Combined result](benchmarks/round-entry/caption/summary.json) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## 72 hits and two missed starts

I got [72 hits and zero misses](benchmarks/round-entry/resolve/rematch/aim-596.jpg) in Cloud Patrol and [22 deliveries](benchmarks/round-entry/resolve/rematch/drag-596.jpg) in Parcel Press. Revision 17 got zero in both. The six rematches went from 23 to 40 points out of 48.

Then I gave both players six new games. They made the same 894 decisions and scored in two. SDCP spent an entire minute looking at two signs that said “Press Space to start.” [Dune Post](benchmarks/round-entry/resolve/fresh/runner-596.jpg) · [Laurel Club](benchmarks/round-entry/resolve/fresh/discs-596.jpg)

I tried 12 JPEG quality settings on 54 opening screens, keeping the instructions and dimensions fixed. Five screens changed the first decision. Seven starts gained, seven lost. A fairly expensive way to get back to zero. [Measurements](benchmarks/round-entry/resolve/caption-stability.json)

[Six unfamiliar games](media/practice-demos/resolve-play/fresh.mp4) · [Six rematches](media/practice-demos/resolve-play/rematch.mp4)

[How I tested it](benchmarks/round-entry/resolve/README.md) · [First attempts](benchmarks/round-entry/resolve/fresh/results.json) · [Rematches](benchmarks/round-entry/resolve/rematch/results.json) · [Combined result](benchmarks/round-entry/resolve/summary.json) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## One square left at 57 to 6

I watched SDCP go from [3–15 down](benchmarks/round-entry/intent/rematch/discs-156.jpg) to [57–6 up](benchmarks/round-entry/intent/rematch/discs-596.jpg) on Sunpass. One square was still empty when time ran out. Last time, it counted two hollow hints as discs and spent the entire round admiring the board.

Revision 17 scored in all six rematches and four of six new games. That's the first time I've seen four on a fresh set. Revision 16 managed four too, with the same 894 decisions. My Kaggle entry #389 scored in none of these six. I still need a win over revision 16 to close #399.

The new player made 90 accurate drags out of 96 on the older recordings, up from 74. On a [new delivery game](benchmarks/round-entry/intent/fresh/drag-596.jpg), it couldn't tell whether the five letters after “Press” said “Space” or “speed”.

[Six unfamiliar games](media/practice-demos/intent-play/fresh.mp4) · [Six rematches](media/practice-demos/intent-play/rematch.mp4)

[How I tested it](benchmarks/round-entry/intent/README.md) · [First attempts](benchmarks/round-entry/intent/fresh/results.json) · [Rematches](benchmarks/round-entry/intent/rematch/results.json) · [Combined result](benchmarks/round-entry/intent/summary.json) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## Six rematches and two stubborn start screens

Revision 16 scored in all six rematches, up from three. Then I gave it six new games. It scored in three, exactly like revision 15, right down to the last of 894 decisions. Kaggle entry #389 scored in none of these six local games.

The player hit 29 lanterns in a row and won a round of four in a row. It also managed to read “Enter” in the word “crates”.

I swapped the instructions between 16 games of each type. The new runner screen stopped all 15 older instructions. The new delivery instructions stopped all 15 older screens. That gives me two failures I can reproduce in a single turn. My target was four scoring games and at least one improvement over revision 15. Issue #399 stays open.

[Six unfamiliar games](media/practice-demos/contrast-play/fresh.mp4) · [Six rematches](media/practice-demos/contrast-play/rematch.mp4)

[How I tested it](benchmarks/round-entry/contrast/README.md) · [First attempts](benchmarks/round-entry/contrast/fresh/results.json) · [Rematches](benchmarks/round-entry/contrast/rematch/results.json) · [Combined result](benchmarks/round-entry/contrast/summary.json) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## Three scores and 894 identical decisions

I got a second point in **all six rematches within five seconds**. Then I froze revision 15 and tried six new games. It scored in **three of six**, two more than my Kaggle entry #389. It made the exact same 894 decisions as revision 14. I wanted four games and at least one win over 14.

It hit 45 targets in a row and won a round of four in a row. In another game it spent 30 seconds looking at a grid. The header was wider than the board, so the player decided there were no rows.

I replayed that screen and had it look for rows between the columns it already knew about. It found 110 squares and clicked one at 0.8 seconds. The original zero stands.

[Six unfamiliar games](media/practice-demos/grounded-play/fresh.mp4) · [Six rematches](media/practice-demos/grounded-play/rematch.mp4)

[How I tested it](benchmarks/round-entry/ground/README.md) · [First attempts](benchmarks/round-entry/ground/fresh/results.json) · [Rematches](benchmarks/round-entry/ground/rematch/results.json) · [Combined result](benchmarks/round-entry/ground/summary.json) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## Four starts and 890 skips

I scored in **six of six rematches** and got a second point in five. Then I froze revision 14 and tested it on six new games. **Zero points.** I was aiming for four games with a score.

In the delivery game it found the exact centers of the ball and the box. It got stuck on the sentence explaining how to earn a point. The ball is still there.

Revision 14 made the same 894 decisions as revision 13. Three key presses, one click and 890 skips. Both started four games. My Kaggle entry #389 started one. All 18 attempts replayed exactly.

[Six unfamiliar games](media/practice-demos/continued-play/fresh.mp4) · [Six rematches](media/practice-demos/continued-play/rematch.mp4)

[How I tested it](benchmarks/round-entry/continue/README.md) · [First attempts](benchmarks/round-entry/continue/fresh/results.json) · [Rematches](benchmarks/round-entry/continue/rematch/results.json) · [Combined result](benchmarks/round-entry/continue/summary.json) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## One new capture and four games stuck at zero

I froze revision 13 and tried six games written afterward. It scored in **two of six**, up from one for revision 12 and zero for the Kaggle entry #389. I wanted four.

The difference was one legal capture. Four more moves were sitting there in gold dots. I gave it 30 seconds to admire them.

On the six games I used during development it scored in all six. In the new runner it recognized Space, started running, then treated the jump reminder as a reason to keep waiting. Every cactus got its turn.

I replayed all 2,682 first-attempt decisions. The slowest reply took 63.7 ms. These are local practice results.

[Six unfamiliar games](media/practice-demos/crossed-screens/fresh.mp4) · [Six rematches](media/practice-demos/crossed-screens/rematch.mp4)

[How I tested it](benchmarks/round-entry/crossed/README.md) · [First attempts](benchmarks/round-entry/crossed/fresh/results.json) · [Rematches](benchmarks/round-entry/crossed/rematch/results.json) · [Combined result](benchmarks/round-entry/crossed/summary.json) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## Second Kaggle score

My December 29 entry scored **0.161**, down 0.003 from the first one. The public leaderboard kept my better score of **0.164**. At 12:39 UTC that put me **2,596th of 3,932 teams**. The leader had 0.588.

[Both scores and standings](benchmarks/first-moves/leaderboard.json) · [Submitted player and practice results](benchmarks/first-moves/README.md) · [Kaggle leaderboard](https://www.kaggle.com/competitions/generalist-gaming-agent/leaderboard) · [Issue #389](https://github.com/lucronn/sdcp/issues/389#issuecomment-8185766603)

## Nine barriers and four start screens

I shortened “Click the white play triangle pointing right to begin your watch” to “Click the white play triangle pointing right to begin.” Same picture. This time SDCP clicked Play. Apparently it didn’t fancy the shift.

Revision 12 cleared nine barriers and opened one safe square. It scored in **two of six new games**, short of my target of four. It made the same 894 decisions as revision 11. My Kaggle entry #389 scored in zero on this local test.

I got all six rematches to score, including 21 deliveries, 42 hits in a row and a win on the sixth disc. The new games still caught four ways to get stuck on the start screen.

[Six unfamiliar games](media/practice-demos/launch-conditions/fresh.mp4) · [Six rematches](media/practice-demos/launch-conditions/rematch.mp4)

[How I tested it](benchmarks/round-entry/launch/README.md) · [First attempts](benchmarks/round-entry/launch/fresh/results.json) · [Rematches](benchmarks/round-entry/launch/rematch/results.json) · [Combined result](benchmarks/round-entry/launch/summary.json) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## Waiting for the computer to move first

I told SDCP to wait for the computer’s reply before its next move. It waited before its first move. The computer, to its credit, did the same.

I removed that sentence in a replay. SDCP pressed Enter. In another game I changed “Each one earns a point” to “Each hit earns a point.” That got it to click Play.

Revision 11 scored in **all six rematches**. On six new games it led 39–15 on the disc board and opened four safe tiles with one click. It scored in **two of six**, short of my target of four. My Kaggle entry scored in zero. I compared the new player with revision 10 across all 894 decisions. Every one matched.

[Six unfamiliar games](media/practice-demos/action-roles/fresh.mp4) · [Six rematches](media/practice-demos/action-roles/rematch.mp4)

[How I tested it](benchmarks/round-entry/bindings/README.md) · [First attempts](benchmarks/round-entry/bindings/fresh/results.json) · [Rematches](benchmarks/round-entry/bindings/rematch/results.json) · [Combined result](benchmarks/round-entry/bindings/summary.json) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## One word stopped a delivery

SDCP found the red ball and the blue square to within two pixels. I told it to send the ball to the square. It waited 30 seconds. I changed “Send” to “Move” in a replay and it picked the correct drag. The post office is particular about wording.

The fixes worked in **all six rematches**. SDCP cleared 13 rocks, hit 72 moving targets, delivered 22 balls and led 57–6 on the disc board.

On six new games it cleared 11 crates and opened one safe square. That’s **two of six**. I wanted four. It tied revision 9 in every game and beat my Kaggle entry in two local games. I kept the original zero for the delivery.

[Six unfamiliar games](media/practice-demos/play-recovery/fresh.mp4) · [Six rematches](media/practice-demos/play-recovery/rematch.mp4)

[How I tested it](benchmarks/round-entry/recovery/README.md) · [First attempts](benchmarks/round-entry/recovery/fresh/results.json) · [Rematches](benchmarks/round-entry/recovery/rematch/results.json) · [Combined result](benchmarks/round-entry/recovery/summary.json) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## Six rematches and a missed jump

SDCP cleared two crates, made 22 deliveries and led 57–6 on the disc board. Last time it scored zero in all three. I used those recordings to fix the player. It scored in **all six rematches**.

Then I froze the code and had three agents write six new games. SDCP scored in **two of six**. It won a round of four in a row and opened one safe area on the minefield. In the running game it mistook the horizon for the ground. The rocks did fine.

I wanted points in four games and at least one win over revision 8 without a loss. The two builds tied in all six. Against my Kaggle entry, revision 9 won two and tied four.

[Six unfamiliar games](media/practice-demos/visible-controls-rematch/fresh.mp4) · [Six rematches](media/practice-demos/visible-controls-rematch/rematch.mp4)

[How I tested it](benchmarks/round-entry/visible/README.md) · [First attempts](benchmarks/round-entry/visible/fresh/results.json) · [Rematches](benchmarks/round-entry/visible/rematch/results.json) · [Combined result](benchmarks/round-entry/visible/summary.json) · [Issue #399](https://github.com/lucronn/sdcp/issues/399)

## Nineteen hits and two missed starts

SDCP hit 19 moving red targets without hitting a green one. In two other games, 30 seconds proved insufficient to press Space.

I froze the player before three separate agents wrote the six games. It scored in **three of six**. My Kaggle entry scored in one. The new player won two, tied four and lost zero against each earlier build. Two ties were a collective decision to do nothing.

The same build got **22 of 24** new start instructions right and made **zero false starts**. This is the first time one build passed both tests together.

[Six unfamiliar games](media/practice-demos/play-the-round/fresh.mp4) · [Six rematches](media/practice-demos/play-the-round/rematch.mp4)

[How I tested it](benchmarks/round-entry/readout/README.md) · [First attempts](benchmarks/round-entry/readout/fresh/results.json) · [Rematches](benchmarks/round-entry/readout/rematch/results.json) · [Combined result](benchmarks/round-entry/readout/summary.json) · [Issue #398](https://github.com/lucronn/sdcp/issues/398)

## Six rematches and one new game with points

I got SDCP from zero to 21 deliveries in Parcel Post. In the shooting game it went from zero to 68 hits, with three misses. It scored in **all six rematches**.

Then I changed the games. It scored in **one of six**.

My Kaggle entry found a safe tile in a minefield. The new player spent 30 seconds trying to read Enter. One win, four ties and one loss against each earlier player.

[Six new games](media/practice-demos/first-points/fresh.mp4) · [Six rematches](media/practice-demos/first-points/rematch.mp4)

[How I tested it](benchmarks/round-entry/roles/README.md) · [New scores](benchmarks/round-entry/roles/fresh/results.json) · [Rematch scores](benchmarks/round-entry/roles/rematch/results.json) · [18 correct starts and zero false starts](benchmarks/round-entry/roles/summary.json) · [Issue #398](https://github.com/lucronn/sdcp/issues/398)

## Five starts and two scoring games

All three players started Dusk Dash. My Kaggle entry ran straight into the gates. So did the next build. The new one jumped.

It scored in **two of six new games**, up against two players that scored in zero. It beat each one twice, tied four times and lost none. I needed points in three games.

SDCP got 19 of 24 new start instructions right and made zero false starts. It entered five games. In three of them, starting was also its last move.

[Six new games](media/practice-demos/after-start/fresh.mp4) · [Six rematches](media/practice-demos/after-start/rematch.mp4)

[How I tested it](benchmarks/round-entry/scope/README.md) · [New scores](benchmarks/round-entry/scope/fresh/results.json) · [Rematch scores](benchmarks/round-entry/scope/rematch/results.json) · [Time to first point](benchmarks/round-entry/scope/summary.json) · [Issue #398](https://github.com/lucronn/sdcp/issues/398)

## I got the waiting out of the way

SDCP understood **20 of 24** new ways to start a game and made zero false starts. My Kaggle entry got four right. I needed 18.

Then I gave it six new games. It scored in **one**.

In Fourfold it read the instruction to press Enter. It also read “wait for the computer’s blue disc to land.” That part came after my turn. SDCP decided to get the waiting out of the way first.

[Six first attempts](media/practice-demos/first-reply/fresh.mp4) · [Five scoring rematches](media/practice-demos/first-reply/rematch.mp4)

[How I tested it](benchmarks/round-entry/confidence/README.md) · [Opening replies](benchmarks/round-entry/confidence/trial-openings.json) · [New scores](benchmarks/round-entry/confidence/fresh/results.json) · [Rematch scores](benchmarks/round-entry/confidence/rematch/results.json) · [72 consecutive hits](benchmarks/round-entry/confidence/rematch/aim-596.jpg) · [Issue #398](https://github.com/lucronn/sdcp/issues/398)

## Is that board ready to play?

SDCP kept clicking a perfectly good board while the game waited for Enter. I taught it to check the sign first, press the key and wait for the game to respond.

I froze the code and tried six new games. **Two wins, four ties, no losses** against my Kaggle entry. Same result against the newer reference. In Garden Four, SDCP placed six discs. The other two players spent 30 seconds admiring the garden.

It scored in three games, enough to pass the play test. It understood 16 of 24 new ways to say “start.” I need 18. Apparently that part of the English language is quite large.

[Six first attempts](media/practice-demos/board-previews/fresh.mp4) · [Rematches](media/practice-demos/board-previews/rematch.mp4)

[Results and replay instructions](benchmarks/round-entry/meaning/README.md) · [Scores](benchmarks/round-entry/meaning/fresh/results.json) · [Rematch scores](benchmarks/round-entry/meaning/rematch/results.json) · [71 hits, zero misses](benchmarks/round-entry/meaning/rematch/aim-596.jpg) · [Thresholds](benchmarks/round-entry/meaning/summary.json) · [Issue #398](https://github.com/lucronn/sdcp/issues/398)

## I taught it to read five letters

SDCP used to read “Press Space” and think it had a choice of two keys. I changed it to read one letter at a time. On six extra fonts it went from **43 to 192 correct answers out of 240**. It read “Timer” as “Enter” twice. Both times in Futura.

It scored in **all six rematches**, up from zero. I froze the code and had three other agents write six new games. SDCP jumped eight crates in Frostbound. My Kaggle entry jumped none.

That was the only win. Three games showed a board behind the start screen. SDCP saw a perfectly good board and got on with it. The games were still waiting for me to press Start.

[Six new games](media/practice-demos/key-signs/fresh.mp4) · [Rematches](media/practice-demos/key-signs/rematch.mp4)

[How I tested it](benchmarks/round-entry/transfer/README.md) · [Caption results](benchmarks/round-entry/transfer/captions.json) · [New scores](benchmarks/round-entry/transfer/fresh/results.json) · [Rematch scores](benchmarks/round-entry/transfer/rematch/results.json) · [Threshold checks](benchmarks/round-entry/transfer/summary.json) · [Issue #398](https://github.com/lucronn/sdcp/issues/398)

## I fixed the lighthouse

I taught SDCP to stop reading solid blocks of color as letters. I also fixed how it reads the edge of a board and how it handles a drag when the instructions mention both colors twice. It got into all six rematches and scored in four.

I counted up to eight points per game for the comparison. The last pictures also show the games’ own counters. SDCP made **20 drops**, hit **73 moving targets** and won the disc game **61–3**. I was feeling pretty good about that.

Then I froze it and tried six new games. **Zero moves in all six.** My Kaggle entry scored in two. On three opening screens the new reader saw “Press SPACE” and decided “Press” was another key. The lighthouse is off the hook. [See what it read](benchmarks/round-entry/followup/key-matches.json)

[Rematches](media/practice-demos/round-entry/rematch.mp4) · [Six more first attempts](media/practice-demos/round-entry/new.mp4)

[How I tested it](benchmarks/round-entry/followup/README.md) · [Last board](benchmarks/round-entry/followup/rematch/discs-596.jpg) · [Rematch scores](benchmarks/round-entry/followup/rematch/results.json) · [New games](benchmarks/round-entry/followup/fresh/results.json) · [Thresholds](benchmarks/round-entry/followup/summary.json) · [Issue #398](https://github.com/lucronn/sdcp/issues/398)

## The start screen won

I got SDCP to score in **12 of 12 familiar rounds**, up from one. Then I froze the code and asked three other agents to write six new games.

**Zero points in all six.** My two older builds also scored zero, but they did manage to start one more game. In Pier Dash, SDCP correctly read “Press SPACE.” It also read a red stripe on a lighthouse as “Enter.” Faced with conflicting advice from a sign and a lighthouse, it waited 30 seconds.

I also tried 24 new ways to explain how to start, using the same opening pictures. SDCP got **12 right, up from five**. I needed 18. It missed all four instructions to click a white play triangle. When I checked those pictures directly, it found the triangle every time.

[Six new games](media/practice-demos/round-entry/fresh.mp4) · [Twelve familiar rounds](media/practice-demos/round-entry/familiar.mp4)

[What happened](benchmarks/round-entry/README.md) · [Final scores](benchmarks/round-entry/fresh/results.json) · [The lighthouse](benchmarks/round-entry/README.md#why-the-lighthouse-stopped-the-runner) · [First replies](benchmarks/round-entry/diagnosis.json) · [Familiar scores](benchmarks/round-entry/live/comparison.json) · [Issue #398](https://github.com/lucronn/sdcp/issues/398)

## The fox crossed six lanes

Last time I lost because SDCP counted a bit of curb as part of a fox. I taught it to ignore the painted dashes. The fox made it six rows across. Fixing how SDCP reads the destination got the crab another six. The four rematches went from **16 to 28 out of 32**.

Then I froze the player and tried four new games against my Kaggle entry, #389. **Two wins, two ties, zero losses.** SDCP finished Birch Run in 25 seconds and made it three rows into Dune Dash. In the other two, both players took the full 30 seconds to do absolutely nothing.

This was the first time I met the local target in six rounds. SDCP scored 11/32 against zero. The known crossing took eight taps and 9.45 seconds.

[First attempts](media/practice-demos/road-edges/fresh.mp4) · [Rematches](media/practice-demos/road-edges/retry.mp4) · [Parcel Dash](media/practice-demos/road-edges/known.mp4)

[How it works](benchmarks/road-edges/README.md) · [Verdict](benchmarks/road-edges/summary.json) · [Camera checks](benchmarks/road-edges/comparison.json) · [Opening adjustments](benchmarks/road-edges/blocked.json) · [Issue #397](https://github.com/lucronn/sdcp/issues/397)

[Four new games](benchmarks/road-edges/fresh/registration.json) · [Results](benchmarks/road-edges/fresh/results.json) · [Decisions](benchmarks/road-edges/fresh/trial-replay.json)

[Four rematches](benchmarks/road-edges/retry/registration.json) · [Results](benchmarks/road-edges/retry/results.json) · [Decisions](benchmarks/road-edges/retry/trial-replay.json)

[Parcel Dash settings](benchmarks/road-edges/known/registration.json) · [Results](benchmarks/road-edges/known/results.json) · [Decisions](benchmarks/road-edges/known/trial-replay.json)

## I found the cat

The old player saw a 321-pixel cat. Most of it was sidewalk.

I filtered out the pavement. The cat shrank to 32 pixels and SDCP found it **149 times out of 149** on the same recording. It got three rows across before running out of time.

I also fixed how it reads directions. On the four games where it used to stand still, SDCP went from **0 to 22 rows out of 32**. It finished Flurry Ferry in 10.2 seconds.

On four new games, SDCP and #389 tied at **3/32**. I taught it to recognize a character introduced by name, then by color. It also learned that “back up” can mean left. On the rematch it scored **30/32** and finished three games.

Then I froze it and tried another four. **Two wins, one tie, one loss.** It finished Parcel Patrol in 3.2 seconds and Duck to Shore in 24.2. It lost Fennec Run 2–0. The fox and a bit of curb measured 47 pixels together. The reader accepted 42.8. I appear to be in the pavement business.

These are local practice games. I set the limit at zero losses, so #389 keeps the Kaggle spot.

[See what SDCP saw in 16 seconds](media/practice-demos/curb-detection/spotlight.mp4) · [Four new games against #389](media/practice-demos/curb-detection/fresh.mp4) · [Four rematches](media/practice-demos/curb-detection/retry.mp4) · [Parcel Dash](media/practice-demos/curb-detection/known.mp4)

[Next four first attempts](media/practice-demos/curb-detection/next-fresh.mp4) · [Rematches after the instruction fix](media/practice-demos/curb-detection/next-retry.mp4) · [Parcel Dash repeat](media/practice-demos/curb-detection/next-known.mp4) · [Second verdict](benchmarks/curb-detection/followup/summary.json)

[Latest four games](benchmarks/curb-detection/followup/fresh/registration.json) · [Results](benchmarks/curb-detection/followup/fresh/results.json) · [Decisions](benchmarks/curb-detection/followup/fresh/trial-replay.json)

[Second rematches](benchmarks/curb-detection/followup/retry/registration.json) · [Results](benchmarks/curb-detection/followup/retry/results.json) · [Decisions](benchmarks/curb-detection/followup/retry/trial-replay.json)

[Parcel Dash repeat settings](benchmarks/curb-detection/followup/known/registration.json) · [Results](benchmarks/curb-detection/followup/known/results.json) · [Decisions](benchmarks/curb-detection/followup/known/trial-replay.json)

[How it works](benchmarks/curb-detection/README.md) · [Scores and checks](benchmarks/curb-detection/summary.json) · [Pixel counts](benchmarks/curb-detection/spotlight.json) · [Before](benchmarks/curb-detection/before.json) · [After](benchmarks/curb-detection/after.json) · [Issue #397](https://github.com/lucronn/sdcp/issues/397)

[Four new games](benchmarks/curb-detection/fresh/registration.json) · [Results](benchmarks/curb-detection/fresh/results.json) · [Decisions](benchmarks/curb-detection/fresh/trial-replay.json)

[Four familiar games](benchmarks/curb-detection/retry/registration.json) · [Results](benchmarks/curb-detection/retry/results.json) · [Decisions](benchmarks/curb-detection/retry/trial-replay.json)

[Parcel Dash settings](benchmarks/curb-detection/known/registration.json) · [Results](benchmarks/curb-detection/known/results.json) · [Decisions](benchmarks/curb-detection/known/trial-replay.json)

## I lost a yellow cat on a yellow sidewalk

I fixed how SDCP tracks a truck when a painted arrow gets in the way. Quay Shift went from two lanes to all eight in 28 seconds. Across eight familiar games, the score went from **28 to 55 out of 64**.

Then I tried four new games. **Four ties at zero.** Three sets of instructions tripped it up. In the fourth game, half the pavement qualified as a cat.

The earlier version did win one of its four first attempts. It finished Ferry Fox in 23.6 seconds. I needed two wins in a single set. Both attempts fell short.

Kaggle still showed #389 as pending at 08:04 UTC on December 29. The public score of 0.164 belongs to the December 28 entry.

[Quay Shift and the first four rematches](media/practice-demos/unseen-roads/prior.mp4) · [Three crossings in four rematches](media/practice-demos/unseen-roads/repeat.mp4) · [Four new games](media/practice-demos/unseen-roads/fresh.mp4) · [Parcel Dash with the revised player](media/practice-demos/unseen-roads/known.mp4)

[Earlier player on Ferry Fox and three new games](media/practice-demos/unseen-roads/transfer.mp4) · [Earlier player on Parcel Dash](media/practice-demos/unseen-roads/rematch.mp4)

[How it works](benchmarks/unseen-roads/README.md) · [Latest results](benchmarks/unseen-roads/outcomes.json) · [53 more traffic estimates](benchmarks/unseen-roads/scan-report.json) · [Where it stopped](benchmarks/unseen-roads/bindings.json) · [Issue #397](https://github.com/lucronn/sdcp/issues/397)

[Parcel Dash](benchmarks/unseen-roads/repair/known/results.json) · [First four rematches](benchmarks/unseen-roads/repair/prior/results.json) · [Second four rematches](benchmarks/unseen-roads/repair/repeat/results.json) · [Four new games](benchmarks/unseen-roads/repair/fresh/results.json)

[Earlier verdict](benchmarks/unseen-roads/summary.json) · [Action comparison](benchmarks/unseen-roads/transfer/contrast.json) · [Earlier Parcel Dash settings](benchmarks/unseen-roads/rematch/registration.json) · [Results](benchmarks/unseen-roads/rematch/results.json) · [Replay](benchmarks/unseen-roads/rematch/trial-replay.json)

[Earlier four settings](benchmarks/unseen-roads/transfer/registration.json) · [Results](benchmarks/unseen-roads/transfer/results.json) · [Replay](benchmarks/unseen-roads/transfer/trial-replay.json)

## I taught SDCP to cross the road

My player spent 30 seconds waiting for a log to float past. It was a road.

I taught it to track the trucks and wait for a gap. **Eight taps, 9.45 seconds, all the way across.** Then I tried four new games. Four ties. I needed two wins.

It could see the traffic. It couldn't tell what the instructions meant. I fixed that and repeated the same four games with the original wording. The score went from **2 to 20 rows out of 32**. It finished Cabana Crab in 10 seconds. Quay Shift still has its number.

Kaggle still listed #389, entry **60649316**, as pending at 07:38 UTC on December 29. The **0.164** on the leaderboard belongs to the December 28 entry.

[Parcel Dash](media/practice-demos/road-crossing/rematch.mp4) · [First attempts](media/practice-demos/road-crossing/transfer.mp4) · [Familiar rematch](media/practice-demos/road-crossing/followup.mp4) · [How it works](benchmarks/road-crossing/README.md) · [Scores and checks](benchmarks/road-crossing/summary.json) · [41 earlier wins](benchmarks/road-crossing/history.json) · [Issue #397](https://github.com/lucronn/sdcp/issues/397)

[Parcel Dash settings](benchmarks/road-crossing/rematch/registration.json) · [Parcel Dash results](benchmarks/road-crossing/rematch/results.json) · [Parcel Dash decisions](benchmarks/road-crossing/rematch/trial-replay.json)

[First test settings](benchmarks/road-crossing/transfer/registration.json) · [First test results](benchmarks/road-crossing/transfer/results.json) · [First test decisions](benchmarks/road-crossing/transfer/trial-replay.json)

[Rematch settings](benchmarks/road-crossing/followup/registration.json) · [Rematch results](benchmarks/road-crossing/followup/results.json) · [Rematch decisions](benchmarks/road-crossing/followup/trial-replay.json)

## I told SDCP it couldn't push a crate through a wall

It spent all 20 seconds at the title screen. I fixed how it reads the rule. Same board, same instructions, **seven crates parked in 14 seconds**.

I tried 15 ways of explaining that puzzle. Wins went from **6 to 14**. The new player kept every old win and solved three of the four versions written after I froze the code. It took 6.6 seconds longer on two runs because it waited for each key to come up.

The last version stumped both players. I changed “one another” to “other crates” on the opening frame and the new player pressed Space. The crates needed an introduction.

Kaggle was still evaluating #389, entry **60649316**, at 07:13 UTC on December 29. The **0.164** is from December 28.

[Watch both players](media/practice-demos/wall-rules/warehouse.mp4) · [What changed](benchmarks/wall-rules/README.md) · [All 15 results](benchmarks/wall-rules/results.json) · [Registered pairs](benchmarks/wall-rules/freeze.json) · [#389 replay](benchmarks/wall-rules/parent-replay.json) · [Firing fix replay](benchmarks/wall-rules/pilot-replay.json) · [Crate fix replay](benchmarks/wall-rules/trial-replay.json) · [Movement checks](benchmarks/wall-rules/limits.json) · [41 earlier wins](benchmarks/wall-rules/history.json) · [Issue #396](https://github.com/lucronn/sdcp/issues/396)

## I taught SDCP when to shoot. Next up, when to stop.

Last time I rewrote the instructions. This time I fixed the player. It got the same **16 hits in 17 clicks** on the original wording and won the rematches **32–8**.

I gave it four new games. It won the paddle game and skipped all 447 turns in the three shooting games. I traced that to how it read the firing instructions. I fixed it and ran the same games again. **24 hits in 26 clicks** to fill the scoreboards.

Then it fired 41 more times in Scrap Orbit. The score was still eight. Very thorough.

I needed two wins on the first attempt. I got one, so #389 stays selected. Kaggle was still evaluating entry **60649316** at 06:57 UTC on December 29. The **0.164** is from December 28.

[Watch the rematches](media/practice-demos/target-roles/rematch.mp4) · [Watch the new games](media/practice-demos/target-roles/transfer.mp4) · [What failed and why](benchmarks/target-roles/README.md) · [Rematch scores](benchmarks/target-roles/rematch/results.json) · [New game scores](benchmarks/target-roles/transfer/results.json) · [Rematch settings](benchmarks/target-roles/rematch/registration.json) · [New game settings](benchmarks/target-roles/transfer/registration.json) · [Rematch replay](benchmarks/target-roles/rematch/trial-replay.json) · [New game replay](benchmarks/target-roles/transfer/trial-replay.json) · [41 earlier recordings](benchmarks/target-roles/history.json) · [Instruction tests](benchmarks/target-roles/trial-phrases.json) · [Watch the firing fix](media/practice-demos/target-roles/followup.mp4) · [Follow-up settings](benchmarks/target-roles/followup/registration.json) · [Follow-up replay](benchmarks/target-roles/followup/trial-replay.json) · [Follow-up scores](benchmarks/target-roles/followup/results.json) · [Click counts](benchmarks/target-roles/followup/shots.json) · [Aim test](benchmarks/target-roles/aim.json) · [Selection](benchmarks/target-roles/selection.json) · [Issue #395](https://github.com/lucronn/sdcp/issues/395)

## I got 16 more hits by editing two paragraphs

SDCP won **32–0** in four rematches. I gave it four new games. It won Pearl Tide **8–0**, tied the other paddle game and skipped all 298 turns in the two aiming games.

I rewrote the controls and the goal. Same games, same players. SDCP scored **16 hits in 17 clicks**. I tried editing each field on its own. Zero clicks. Apparently the mouse works.

I needed two wins on the original instructions. I got one, so #389 stays selected. Kaggle was still evaluating entry **60649316** at 06:32 UTC on December 29. My **0.164** came from the day before.

[Watch the rematches](media/practice-demos/motion-tracks/rematch.mp4) · [Watch the new games](media/practice-demos/motion-tracks/transfer.mp4) · [What failed and why](benchmarks/motion-tracks/README.md) · [Rematch scores](benchmarks/motion-tracks/rematch/results.json) · [New game scores](benchmarks/motion-tracks/transfer/results.json) · [Rematch settings](benchmarks/motion-tracks/rematch/registration.json) · [New game settings](benchmarks/motion-tracks/transfer/registration.json) · [Rematch replay](benchmarks/motion-tracks/rematch/trial-replay.json) · [New game replay](benchmarks/motion-tracks/transfer/trial-replay.json) · [35 earlier recordings](benchmarks/motion-tracks/history.json) · [Instruction tests](benchmarks/motion-tracks/trial-phrases.json) · [Rewritten instructions](benchmarks/motion-tracks/shortened/effect.json) · [First moves](benchmarks/motion-tracks/shortened/fields.json) · [Aim test](benchmarks/motion-tracks/aim.json) · [Selection](benchmarks/motion-tracks/selection.json) · [Issue #394](https://github.com/lucronn/sdcp/issues/394)

## The controls were Up and Down. SDCP pressed Right.

I fixed a paddle player that kept bouncing the ball off a change in the background color. SDCP won **32–5** across four rematches. In the four new games, both versions scored **zero**.

I replayed the same four pictures from Copper Tide. I took out the number of returns the game asked for and a sentence about a wall. SDCP pressed Up. Apparently the wall had a vote.

The two players made the same 596 decisions on the new games. I needed two wins to replace #389. Its Kaggle entry **60649316** was pending at 06:09 UTC on December 29. My **0.164** came from the day before.

[Watch the rematches](media/practice-demos/motion-evidence/rematch.mp4) · [Watch the new games](media/practice-demos/motion-evidence/transfer.mp4) · [What failed and why](benchmarks/motion-evidence/README.md) · [Rematch scores](benchmarks/motion-evidence/rematch/results.json) · [New game scores](benchmarks/motion-evidence/transfer/results.json) · [Rematch settings](benchmarks/motion-evidence/rematch/registration.json) · [New game settings](benchmarks/motion-evidence/transfer/registration.json) · [Rematch replay](benchmarks/motion-evidence/rematch/trial-replay.json) · [New game replay](benchmarks/motion-evidence/transfer/trial-replay.json) · [31 earlier recordings](benchmarks/motion-evidence/history.json) · [Opening tests](benchmarks/motion-evidence/opening.json) · [Aim test](benchmarks/motion-evidence/aim.json) · [Selection](benchmarks/motion-evidence/selection.json) · [Issue #393](https://github.com/lucronn/sdcp/issues/393)

## Eight points in every rematch. Four ties on new games.

I cut SDCP’s median aiming time from **48 ms to 11 ms**. It hit **1,002 of 1,008** targets in the two-hazard test. It also scored **8/8** on all four games I used during development.

Then three other agents wrote four new games. The new and previous players made exactly the same **596 decisions**. In the two shooting games they read the instructions and decided against shooting. At least that part was fast.

I needed two new wins. I got zero, so I submitted #389 to Kaggle. Kaggle accepted entry **60649316** on December 29 at 05:41 UTC. Its score was pending at the first check. The **0.164** on the board came from my December 28 entry.

[Submitted player](benchmarks/first-moves/README.md) · [Submission receipt](https://github.com/lucronn/sdcp/issues/389#issuecomment-8175763083)

[Watch the rematches](media/practice-demos/motion-roles/rematch.mp4) · [Watch the new games](media/practice-demos/motion-roles/transfer.mp4) · [What failed and why](benchmarks/motion-roles/README.md) · [Rematch scores](benchmarks/motion-roles/rematch/results.json) · [New game scores](benchmarks/motion-roles/transfer/results.json) · [Rematch settings](benchmarks/motion-roles/rematch/registration.json) · [New game settings](benchmarks/motion-roles/transfer/registration.json) · [Rematch replay](benchmarks/motion-roles/rematch/trial-replay.json) · [New game replay](benchmarks/motion-roles/transfer/trial-replay.json) · [27 earlier recordings](benchmarks/motion-roles/history.json) · [Aim test](benchmarks/motion-roles/aim.json) · [Selection](benchmarks/motion-roles/selection.json) · [Issue #392](https://github.com/lucronn/sdcp/issues/392)

## Four rematches won. One new game won.

Last time SDCP watched four games without moving. This time it scored **8/8 in all four**. Then I froze the code and had three other agents write four more games.

It got **8/8 on Glass Tide**. In Floe Volley it waited for the ball to move. The ball was waiting for SDCP.

The other two games tripped up the instruction reader. I needed two new wins and got one, so I kept the previous player. My Kaggle score is **0.164**.

[Watch the rematches](media/practice-demos/motion-binding/rematch.mp4) · [Watch the new games](media/practice-demos/motion-binding/transfer.mp4) · [What failed and why](benchmarks/motion-binding/README.md) · [Rematch scores](benchmarks/motion-binding/rematch/results.json) · [New game scores](benchmarks/motion-binding/transfer/results.json) · [Rematch settings](benchmarks/motion-binding/rematch/registration.json) · [New game settings](benchmarks/motion-binding/transfer/registration.json) · [Rematch replay](benchmarks/motion-binding/rematch/trial-replay.json) · [New game replay](benchmarks/motion-binding/transfer/trial-replay.json) · [22 earlier recordings](benchmarks/motion-binding/history.json) · [Aim test](benchmarks/motion-binding/aim.json) · [Selection](benchmarks/motion-binding/selection.json) · [Issue #391](https://github.com/lucronn/sdcp/issues/391)

## Four times faster at aiming. Still has to decide to shoot.

I cut the median time to aim from **45 ms to 11 ms** on the same two-hazard test. SDCP hit **1,002 of 1,008** targets, up from 990. It also went from zero to eight returns in Neon Squash and zero to eight hits in Ion Drift.

Then I froze the code and had three other agents write four more games. SDCP spent all four watching. Apparently I’ve built a very fast spectator.

I kept the previous player. I needed two wins on the new games and got zero. I also excluded one warehouse comparison because a crate moved one frame earlier in the recording. My Kaggle score is **0.164**.

[Watch the two wins](media/practice-demos/motion-controls/unseen.mp4) · [Watch the four new games](media/practice-demos/motion-controls/motion.mp4) · [Watch the original six](media/practice-demos/motion-controls/known.mp4) · [Watch the second set](media/practice-demos/motion-controls/fresh.mp4) · [What happened](benchmarks/motion-controls/README.md) · [Aiming times](benchmarks/motion-controls/aim.json) · [Decision](benchmarks/motion-controls/selection.json) · [Rematch scores](benchmarks/motion-controls/unseen/results.json) · [New scores](benchmarks/motion-controls/motion/results.json) · [Original scores](benchmarks/motion-controls/known/results.json) · [Second set scores](benchmarks/motion-controls/fresh/results.json) · [Rematch settings](benchmarks/motion-controls/unseen/registration.json) · [New settings](benchmarks/motion-controls/motion/registration.json) · [Original settings](benchmarks/motion-controls/known/registration.json) · [Second set settings](benchmarks/motion-controls/fresh/registration.json) · [Rematch replay](benchmarks/motion-controls/unseen/trial-replay.json) · [New replay](benchmarks/motion-controls/motion/trial-replay.json) · [Original replay](benchmarks/motion-controls/known/trial-replay.json) · [Second set replay](benchmarks/motion-controls/fresh/trial-replay.json) · [Issue #390](https://github.com/lucronn/sdcp/issues/390)

## Eight stars in eight clicks

On the first try SDCP hit all eight stars and then spent the rest of the game shooting the congratulations message. I fixed that.

It now clears **all four games where it used to sit still**. I froze the code and had three coding agents write four more. It cleared eight jewel boards and delivered eight crates. It scored zero in squash and never fired at the moving orbs.

That brings the local result to **10 of 14 games with points**. Four were new to this player. My Kaggle score is **0.164**.

[Watch the four new games](media/practice-demos/first-moves/unseen.mp4) · [Watch the four rematches](media/practice-demos/first-moves/fresh.mp4) · [Watch the original six](media/practice-demos/first-moves/known.mp4) · [What changed](benchmarks/first-moves/README.md) · [Decision](benchmarks/first-moves/selection.json) · [New scores](benchmarks/first-moves/unseen/results.json) · [Rematch scores](benchmarks/first-moves/fresh/results.json) · [Original scores](benchmarks/first-moves/known/results.json) · [New settings](benchmarks/first-moves/unseen/registration.json) · [Rematch settings](benchmarks/first-moves/fresh/registration.json) · [Original settings](benchmarks/first-moves/known/registration.json) · [New replay](benchmarks/first-moves/unseen/trial-replay.json) · [Rematch replay](benchmarks/first-moves/fresh/trial-replay.json) · [Original replay](benchmarks/first-moves/known/trial-replay.json) · [Issue #389](https://github.com/lucronn/sdcp/issues/389)

## Four wins, then four games without a move

SDCP went from scoring in **one of six games to four of six**. It returned the ball eight times, hit eight targets, cleared eight jewel boards and delivered eight crates.

I froze the code and had three coding agents write four more games. **Zero out of four.** In one of them the game waited for SDCP to serve. SDCP waited for the ball to move. They were both very patient.

I kept the previous player. My Kaggle score is **0.164**.

[Watch the six familiar games](media/practice-demos/visible-controls/known.mp4) · [Watch the four new games](media/practice-demos/visible-controls/fresh.mp4) · [What happened](benchmarks/visible-controls/README.md) · [Decision](benchmarks/visible-controls/selection.json) · [Familiar scores](benchmarks/visible-controls/known/results.json) · [New scores](benchmarks/visible-controls/fresh/results.json) · [Familiar settings](benchmarks/visible-controls/known/registration.json) · [New settings](benchmarks/visible-controls/fresh/registration.json) · [Familiar replay](benchmarks/visible-controls/known/trial-replay.json) · [New replay](benchmarks/visible-controls/fresh/trial-replay.json) · [Issue #388](https://github.com/lucronn/sdcp/issues/388)

## Two players, 894 identical decisions

I froze both versions of SDCP and had three coding agents write six games. The player I submitted to Kaggle and the newer one each solved three warehouse puzzles. They spent the other five games watching.

I checked all **894 decisions** side by side. They agreed on every one. A fairly expensive way to get a second opinion.

The newer player ran its mouse code in two games that use arrow keys. Its slowest reply across all six took **32.2 ms**. It had 200 ms. I need to get it to pick the right controls.

This was one local attempt per game. My Kaggle score is **0.164**.

[Watch the comparison](media/practice-demos/independent-circuit/circuit.mp4) · [What went wrong](benchmarks/independent-circuit/README.md) · [Scores](benchmarks/independent-circuit/results.json) · [Opening checks](benchmarks/independent-circuit/controls.json) · [Test settings](benchmarks/independent-circuit/registration.json) · [Ranked replay](benchmarks/independent-circuit/ranked-replay.json) · [Practice replay](benchmarks/independent-circuit/practice-replay.json) · [Issue #387](https://github.com/lucronn/sdcp/issues/387)

## I taught it to understand me

I changed how SDCP works out what to drag, where to drop it and what to avoid. In two 30-second games, it made **8 drops and 14 hits**. The previous player stayed on both start screens.

A new writer gave it 20 ways to ask for the same things. It managed **5**. I got it to **20/20** on that set. Then a different writer tried it.

**2/20.** Apparently I’d taught it to understand me.

I put the original goal back and left the new controls in place. That brought it up to **14/20**. Restoring just the controls got it to **4/20**. It also pressed Space during a countdown when it should have waited.

I kept #385 for practice. The last ranked entry scored **0.164**.

[First video](media/practice-demos/pointer-roles/roles.mp4) · [First study](benchmarks/pointer-roles/README.md) · [First score](benchmarks/pointer-roles/results.json) · [Games](benchmarks/pointer-roles/comparison.json) · [Replay](benchmarks/pointer-roles/local-replay.json) · [Decision](benchmarks/pointer-roles/selection.json)

[Revision video](media/practice-demos/pointer-phrases/phrases.mp4) · [Revision study](benchmarks/pointer-phrases/README.md) · [Fresh score](benchmarks/pointer-phrases/results.json) · [Games](benchmarks/pointer-phrases/comparison.json) · [Replay](benchmarks/pointer-phrases/local-replay.json) · [Decision](benchmarks/pointer-phrases/selection.json) · [Issue #386](https://github.com/lucronn/sdcp/issues/386)

## The hardest move was the first one

I gave both players 30 seconds and the same instructions. The previous player made zero moves in three games. Very consistent.

I changed how SDCP reads a goal and its controls when someone spreads them across sentences. The new player solved the two sliding puzzles in **24.8 and 19.2 seconds**. In 2048 it scored **804 points**.

A third writer gave me 32 new versions of the instructions. The player repeated all 40 opening decisions in **14 of 32**, up from **8**. It still missed half the number puzzles in that set.

I selected it for practice after the private Kaggle download repeated all 447 decisions. The last ranked entry scored **0.164**. [Download replay](benchmarks/number-instructions/download.json)

[Watch the three pairs](media/practice-demos/number-instructions/puzzles.mp4) · [How I tested it](benchmarks/number-instructions/README.md) · [Fresh openings](benchmarks/number-instructions/results.json) · [Browser games](benchmarks/number-instructions/comparison.json) · [Local replay](benchmarks/number-instructions/local-replay.json) · [Practice selection](benchmarks/number-instructions/selection.json) · [Issue #385](https://github.com/lucronn/sdcp/issues/385)

## I needed four. I got three.

I taught the player to read a start command buried in a longer sentence. It recovered all **15 missed starts** from the last test.

In four paired games, the earlier player stayed on the start screens. The trial finished eight memory rounds, cleared five gates in one flight, made eight drops and hit fourteen targets.

Then I gave it 32 introductions from a different writer. It repeated the first 40 moves in **12 games**, up from 9. I’d set the cutoff at 13. Apparently I’m enforcing my own rules now.

I kept the previous player for practice. The ranked score is still **0.164**.

[Watch both players](media/practice-demos/opening-actions/openings.mp4) · [How I tested it](benchmarks/opening-actions/README.md) · [Fresh openings](benchmarks/opening-actions/results.json) · [Four games](benchmarks/opening-actions/comparison.json) · [Local replay](benchmarks/opening-actions/local-replay.json) · [Practice selection](benchmarks/opening-actions/selection.json) · [Issue #384](https://github.com/lucronn/sdcp/issues/384)

## I broke four games by moving one sentence

I moved the start instruction from “Controls” to “Description.” Same words. My player took the next two minutes and fifteen seconds off.

I taught it to read both fields together. In the same four games it finished **8 memory rounds**, cleared **5 gates** in one flight, made **8 drops** and hit **14 targets**.

Rearranging the instructions now works in **48 of 48** openings, up from 11. Having someone else write them is a different story. It got **6 of 32**, up from 1. It missed the start command 15 times.

I picked this build for practice. My ranked score is still **0.164**.

[Watch both players](media/practice-demos/combined-briefs/briefs.mp4) · [What changed](benchmarks/combined-briefs/README.md) · [Opening moves](benchmarks/combined-briefs/results.json) · [Four games](benchmarks/combined-briefs/comparison.json) · [Kaggle replay](benchmarks/combined-briefs/download.json) · [Practice selection](benchmarks/combined-briefs/selection.json) · [Issue #383](https://github.com/lucronn/sdcp/issues/383)

## My Snake survived all three games and failed the tryout

I taught it to remember where its head had been. Now it can steer toward a square its tail is about to leave.

The old player crashed once in each ten-minute game. The new one survived all three. Its longest run reached **204 squares**.

There was, unfortunately, a second job. Eating.

Halfway through the wide game it led 88 to 85. It finished **156 to 172**. I’d set the minimum at 164, so the previous build keeps its spot.

[Watch the comparison](media/practice-demos/tail-route/route.mp4) · [Three games](benchmarks/tail-route/comparison.json) · [How I tested it](benchmarks/tail-route/README.md) · [Path checks](benchmarks/tail-route/paths.json) · [Replay](benchmarks/tail-route/local-replay.json) · [Selection](benchmarks/tail-route/selection.json) · [Issue 382](https://github.com/lucronn/sdcp/issues/382)

## I told it to ignore cyan

Cyan got in the way five times. My player hit it five times.

I found the bug in the start button code. My player dropped the second color restriction when it clicked Play. I fixed that and taught it to track each color separately.

The first game went from **9 hits and 5 penalties to 14 hits and zero penalties**. In the second, the old player spent 30 seconds staring at the Start button. The new one hit all 14.

It also hit **1,003 of 1,008** clear shots on new layouts and held fire all 2,016 times it should have.

[Watch the comparison](media/practice-demos/hazard-colors/hazards.mp4) · [Browser results](benchmarks/hazard-colors/comparison.json) · [Moving targets](benchmarks/hazard-colors/results.json) · [The five misses](benchmarks/hazard-colors/README.md) · [Kaggle replay](benchmarks/hazard-colors/download.json) · [Practice selection](benchmarks/hazard-colors/selection.json) · [Issue 381](https://github.com/lucronn/sdcp/issues/381)

## I lost five games to word order

“Click Play to start.” Worked fine.

“Start by clicking Play.” Apparently a very different sport.

I changed how my player reads that one instruction. It went from **0 of 5 games started to 5 of 5**. It won Reversi 43–21, parked all seven crates and hit 14 out of 14 targets.

My first fix understood 4 of 24 independently written commands. The next version got 19 of 24 on a fresh set. It waited on all 24 instructions where clicking would have been wrong.

[Watch the comparison](media/practice-demos/start-wording/starts.mp4) · [Five games](benchmarks/start-wording/comparison.json) · [Both wording tests](benchmarks/start-wording/results.json) · [Setup and misses](benchmarks/start-wording/README.md) · [Kaggle replay](benchmarks/start-wording/download.json) · [Practice build](benchmarks/start-wording/selection.json) · [Issue 380](https://github.com/lucronn/sdcp/issues/380)

## I taught it to swap tiles

My player had 30 seconds to swap two tiles. It used all 30 to leave them alone.

I taught it to check every neighboring pair. In the opening move, it slides yellow one space to the right and clears two columns at once.

It made **36 swaps with clicks and 36 with drags**, clearing 277 tiles in two practice games. On 120 fresh boards it found the biggest immediate clear every time. The copy I downloaded from Kaggle repeated all 298 decisions.

[Watch the 42-second comparison](media/practice-demos/tile-swaps/swaps.mp4) · [Browser games](benchmarks/tile-swaps/comparison.json) · [Fresh boards](benchmarks/tile-swaps/results.json) · [How I checked](benchmarks/tile-swaps/README.md) · [Kaggle replay](benchmarks/tile-swaps/download.json) · [Practice build](benchmarks/tile-swaps/selection.json) · [Issue 379](https://github.com/lucronn/sdcp/issues/379)

## I found ten more shots

My player could track two moving targets. If the big one was blocked, it politely waited for the game to end.

I taught it to check the other one. In the same browser game it went from **4 hits to 14 out of 14**. All ten extra hits came from the smaller target. It never hit green.

On 168 fresh layouts it went from 84 hits to 168. I downloaded the new practice player from Kaggle and it repeated all 298 decisions from the two recordings.

[Watch the comparison](media/practice-demos/clear-shots/shots.mp4) · [Browser results](benchmarks/clear-shots/comparison.json) · [Both draws](benchmarks/clear-shots/results.json) · [How I checked](benchmarks/clear-shots/README.md) · [Kaggle replay](benchmarks/clear-shots/download.json) · [Practice build](benchmarks/clear-shots/selection.json) · [Issue 378](https://github.com/lucronn/sdcp/issues/378)

## I taught it to click Play

My player knew how to win at Reversi. I put a Play button in front of it and it sat there for 40 seconds.

I changed how it starts a game. Same strategies. It won Reversi **43–21**, won Four in a Row and parked all seven crates in Sokoban. It opened 69 of 80 safe squares in Minesweeper and ran out of ideas.

I downloaded the new player after a private Kaggle run. It repeated all 496 decisions. I’m using it for practice.

[Watch all four comparisons](media/practice-demos/board-buttons/buttons.mp4) · [Game results](benchmarks/board-buttons/comparison.json) · [How I checked](benchmarks/board-buttons/README.md) · [Kaggle download](benchmarks/board-buttons/download.json) · [Practice build](benchmarks/board-buttons/selection.json) · [Issue 377](https://github.com/lucronn/sdcp/issues/377)

## I lost a puzzle before the first move

I reworded the rules. My player spent a minute admiring the rings.

I changed how it reads which ring can go on top. It solved three rings in **10.9 seconds** and five in **50.1**. Both took the fewest possible moves.

I tried seven versions on seven fresh sets of instructions. The fourth one is in the video. The seventh understood **21 of 24** ways to explain the puzzle, up from 12. It also agreed to two sets of rules that would make its moves illegal. I kept the previous player.

[Watch both players](media/practice-demos/ring-rules/rings.mp4) · [Game results](benchmarks/ring-rules/comparison.json) · [First four tests](benchmarks/ring-rules/wording.json) · [Three follow-ups](benchmarks/ring-rules/audits/README.md) · [How I checked](benchmarks/ring-rules/README.md) · [Kaggle download](benchmarks/ring-rules/download.json) · [Issue 376](https://github.com/lucronn/sdcp/issues/376)

## I had 13 KB left for new game skills

I packed seven more Python files. That took the space left in my Kaggle upload from **13 KB to 127 KB**. I can fit another skill without evicting one.

The smaller notebook repeated all **596 moves** in the four starter games. I downloaded it after a private run on Kaggle. All seven files matched and it repeated **671 of 671 moves** from the last four recordings.

[How I checked](benchmarks/notebook-headroom/README.md) · [Upload sizes](benchmarks/notebook-headroom/measurement.json) · [Starter games](benchmarks/notebook-headroom/stock-comparison.json) · [Replay results](benchmarks/notebook-headroom/local-replay.json) · [Kaggle download](benchmarks/notebook-headroom/download.json) · [Issue 375](https://github.com/lucronn/sdcp/issues/375)

## I rearranged a sentence and lost the Start button

“Click Hard Mode to start” worked. “Start by clicking Hard Mode” got me 30 seconds of staring at the menu. The button was still there.

I changed how the player links actions to keys, mouse buttons and menu labels. A separate writer described the controls six ways for each of eight games. The earlier player repeated **2 of 48** openings. The new one repeated **44**.

I played four of the misses out in the browser. It finished **eight rounds** on Hard Mode, flew through five gates in one flight, made eight confirmed drops and hit 14 moving targets.

[Watch the four comparisons](media/practice-demos/rewritten-controls/controls.mp4) · [48 openings](benchmarks/rewritten-controls/transfer.json) · [Game results](benchmarks/rewritten-controls/comparison.json) · [How I checked](benchmarks/rewritten-controls/README.md) · [Kaggle download](benchmarks/rewritten-controls/download.json) · [Issue 374](https://github.com/lucronn/sdcp/issues/374)

## My player needed a thesaurus

I changed “push” to “give a crate a shove” and a few other words. My warehouse player finished with zero crates parked. I fixed how it reads the instructions. Same puzzle, all seven parked in **7.4 seconds**.

An independent writer rewrote the rules for eight games six ways each. The player repeated the entire opening in **36 of 48** cases, up from **10**. It still missed all six ways to explain the ring puzzle.

I played four of the misses out in a browser. The new player also won four in a row on its eighth drop, won Reversi 43–21 and opened 69 safe squares in Minesweeper. That last one is still a work in progress.

[Watch all four pairs](media/practice-demos/rewritten-objectives/objectives.mp4) · [48 openings](benchmarks/rewritten-objectives/transfer.json) · [Browser results](benchmarks/rewritten-objectives/comparison.json) · [How I scored the last push](benchmarks/rewritten-objectives/README.md) · [Kaggle download](benchmarks/rewritten-objectives/download.json) · [Issue 373](https://github.com/lucronn/sdcp/issues/373)

## I gave Minesweeper back 8.2 seconds

I watched my player click a square, see the answer and sit there for another fifth of a second. It did this 41 times.

The game sends four pictures per turn. If the last three agree on one new number and the clues prove the next square is safe, the player can move straight away.

Both versions won in the same 86 clicks. The time dropped from **51.7 to 43.5 seconds**. At the 20-second mark it had opened 72 safe squares. The earlier player had opened 48.

[Watch the race](media/practice-demos/reveal-time/reveal.mp4) · [Three comparisons](benchmarks/reveal-time/comparison.json) · [The change and the failed first attempt](benchmarks/reveal-time/README.md) · [Kaggle download](benchmarks/reveal-time/download.json) · [Issue 372](https://github.com/lucronn/sdcp/issues/372)

## I forgot to press Start

I added a start screen to four practice games. My player knew how to win three of them and how to start zero.

I moved the check for Space or Enter ahead of the first move. It parked all seven crates in **7.4 seconds**, won four in a row on its eighth drop and won Reversi **43–21**. It opened 68 safe squares in Minesweeper, then stopped.

[Watch the four openings](media/practice-demos/board-starts/starts.mp4) · [Results](benchmarks/board-starts/comparison.json) · [How I checked](benchmarks/board-starts/README.md) · [Kaggle download](benchmarks/board-starts/download.json) · [Issue 371](https://github.com/lucronn/sdcp/issues/371)

## Game Over was a little too convincing

My player spent the last 33.8 seconds of a one-minute game staring at Game Over.

I taught it to recognize a flight that ended before the first gate. It tried again, cleared two gates, crashed, then cleared seven more. **5 gates became 14** in the same minute. Its best flight went from 5 to 7.

On two fresh practice courses the two versions made the same 448 decisions. Each cleared 24 gates across the pair.

[Watch the replay](media/practice-demos/early-flight/retry.mp4) · [Three pairs](benchmarks/early-flight/comparison.json) · [The fix](benchmarks/early-flight/README.md) · [Kaggle download](benchmarks/early-flight/download.json) · [Issue 370](https://github.com/lucronn/sdcp/issues/370)

## I stopped two moves short

I lost a game of Reversi by eight discs. With 16 squares left, my player had looked 14 moves ahead. Excellent timing.

I changed how it spends the same 450,000-position budget. It checked all the way to the end, found the only winning move and won by eight.

Across seven paired practice games, SDCP went from **5 wins to 6**. Both versions won both new games. The one loss was 24–40.

[Watch the 18-second replay](media/practice-demos/disc-endings/turn.mp4) · [Seven pairs](benchmarks/disc-endings/comparison.json) · [The decision](benchmarks/disc-endings/README.md) · [Kaggle download](benchmarks/disc-endings/download.json) · [Issue 369](https://github.com/lucronn/sdcp/issues/369)

## I finally took a turn

I gave my contest player two minutes of Reversi. It spent all 598 chances to act thinking very highly of the opening position.

I put my board reader back in the notebook and gave it two ways to plan. The older search won **1 of 5 games**. The new one won **3 of 5**. In the replay, a 31–33 loss became a 47–17 win.

I checked every move against the pictures. The notebook I downloaded from Kaggle repeated all 1,495 decisions.

[Watch both games](media/practice-demos/disc-captures/reversi.mp4) · [Five pairs](benchmarks/disc-captures/comparison.json) · [How I tested it](benchmarks/disc-captures/README.md) · [Kaggle download](benchmarks/disc-captures/download.json) · [Issue 368](https://github.com/lucronn/sdcp/issues/368)

## I lost two games to punctuation

I put each movement key in its own sentence. My player spent the next 75 seconds standing still.

I fixed the instruction reader. On the same boards it parked all seven crates in **7 seconds** and made **70 verified slides in 30 seconds**. I left three more moves out because the pictures couldn’t confirm them.

[Side by side](benchmarks/direction-sentences/comparison.png) · [How I counted](benchmarks/direction-sentences/README.md) · [Live results](benchmarks/direction-sentences/verified.json) · [Kaggle download](benchmarks/direction-sentences/download-live.json) · [Issue 367](https://github.com/lucronn/sdcp/issues/367)

## I got the player past turn two

It pressed Space. The game said that worked. My player crashed trying to read the good news.

Two controllers depended on a file I’d left on my laptop. I added five lines to the notebook and a check for missing files.

The player solved the rings in **10.9 seconds** and picked **24 correct tiles with zero mistakes**. I downloaded the new player from Kaggle and replayed both games. All 298 decisions matched.

[How I tested it](benchmarks/notebook-receipts/README.md) · [The crashes](benchmarks/notebook-receipts/same-failure.json) · [Live results](benchmarks/notebook-receipts/scored.json) · [Download check](benchmarks/notebook-receipts/download.json) · [Issue 366](https://github.com/lucronn/sdcp/issues/366)

## I checked whether the snake would fit

The snake was 85 squares long. Straight ahead there was room for 48. It kept going.

I made it count before deciding. It turned down into 491 open squares and survived the rest of the ten-minute game. **Two crashes became one. Peak length went from 86 to 106.** It collected four fewer pieces of food.

On the tall board I bought it twelve more seconds before the same crash. That cost five pickups.

[Watch the 17-second comparison](media/practice-demos/trail-escape/one-turn.mp4) · [How I tested it](benchmarks/trail-escape/README.md) · [Three decisions](benchmarks/trail-escape/comparison.png) · [Wide](benchmarks/trail-escape/wide.json) · [Tall](benchmarks/trail-escape/tall.json) · [4,096 positions](benchmarks/trail-escape/positions.json) · [Issue 365](https://github.com/lucronn/sdcp/issues/365)

## I found a battery. Once.

At seven charge, my player walked away from a battery and ran out 2.8 seconds later. I taught it to pick up the battery on its way upstairs. The best score went from **416 to 450**.

I tried seven more layouts. The players made the same **8,393 decisions**. I kept the earlier player.

[The two attempts](benchmarks/battery-exit/comparison.png) · [How I checked](benchmarks/battery-exit/README.md) · [The turn](benchmarks/battery-exit/diagnostic.json) · [Earlier games](benchmarks/battery-exit/opportunities.json) · [Seven comparisons](benchmarks/battery-exit/layouts.json) · [Issue 363](https://github.com/lucronn/sdcp/issues/363)

## I told it to avoid green. It avoided the game.

I added three words to a game my player could already beat. “Avoid green targets.” It spent the next 30 seconds looking at the Start button.

The player now reads which color to hit and which to leave alone. It went from **0 to 14 hits in 14 shots**. I froze the code and tried all 56 color pairs at three screen sizes. **167 hits, one skipped shot and zero clicks on the forbidden color.**

[Side by side](benchmarks/target-exclusions/comparison.png) · [How it works](benchmarks/target-exclusions/README.md) · [Browser run](benchmarks/target-exclusions/browser.json) · [Fresh trials](benchmarks/target-exclusions/fresh.json) · [Issue 364](https://github.com/lucronn/sdcp/issues/364)

## The board moved. I blamed a tile.

I shifted the whole board and made one number hard to read. My player saw a tile moving and pressed Left. The tile was exactly where it had been.

I now check the outside edges before playing a move early. Premature moves fell from **15 to zero in 40 tests**. The extra check cost **0.23 ms per decision** on average. I replayed 1,189 recorded decisions and got the same moves. The live practice run scored 788 again.

[What failed](benchmarks/merge-alignment/README.md) · [Before](benchmarks/merge-alignment/control.json) · [After](benchmarks/merge-alignment/trial.json) · [Browser run](benchmarks/merge-alignment/live.json) · [Issue 362](https://github.com/lucronn/sdcp/issues/362)

## I taught it to press Start. It took that literally.

My player opened two games, then spent the next 148 turns in each one admiring its work.

I fixed the handoff from the menu to the player. In the same two browser games it went from zero to **8 out of 8 drops** and **14 out of 14 moving targets**. It also got all 104 new layouts right.

[Watch both players](media/practice-demos/pointer-openings/after-start.mp4) · [How I checked](benchmarks/pointer-openings/README.md) · [Drops](benchmarks/pointer-openings/drop.json) · [Hits](benchmarks/pointer-openings/aim.json) · [Issue 361](https://github.com/lucronn/sdcp/issues/361)

## The board was still there

I went through eight recordings and discovered that my player had looked for the board 1,034 times. It was where I’d left it.

Now it checks the edges first. It needed 35 full searches, made the same 1,189 decisions and used **44% less CPU time**.

I played the troublesome board four more times. Same pictures, same moves, 788 points every time. The typical reply took **9.7 ms**, down from **15.4 ms**.

[How I measured it](benchmarks/merge-timing/README.md) · [Replay timings](benchmarks/merge-timing/timing.json) · [Live tests](benchmarks/merge-timing/live.json) · [Issue 360](https://github.com/lucronn/sdcp/issues/360)

## I stopped waiting for the tiles to stop

The player gets four pictures every 200 milliseconds. I was checking the last one. Occasionally I’d missed the entire point of the other three.

I used the earlier pictures to catch movement, then checked which directions still work wherever the next tile appears. My first build won twice and lost on the third board.

The revision raised my score across those three boards from **1,336 to 2,188**. I froze it and drew a fourth. It won **788 to 420** in the complete comparison. Two earlier attempts missed a decision each. I kept both in the report.

This is one practice game. My Kaggle score is **0.164**.

[How it works](benchmarks/merge-motion/README.md) · [First loss](benchmarks/merge-motion/fresh.json) · [Fourth board](benchmarks/merge-motion/fourth.json) · [All results](benchmarks/merge-motion/results.json) · [Issue 359](https://github.com/lucronn/sdcp/issues/359)

## I gave the player credit for doing nothing

I was checking the board in the middle of an animation. I fixed the judge and found two wasted key presses. One had earned credit.

My revised player eliminated both. Its verified score went from **452 to 460** on the first board. Then I changed the seed and it fell from **420 to 396**. I’m keeping the previous build ahead of this one.

All 596 decisions and pictures in the public Kaggle openings matched. My official score remains **0.164**.

[How I checked the moves](benchmarks/settled-slides/README.md) · [First board](benchmarks/settled-slides/after.json) · [Second board](benchmarks/settled-slides/fresh.json) · [Issue 358](https://github.com/lucronn/sdcp/issues/358)

## I taught the player to let go of the mouse

I gave it 30 seconds to drag a red ball onto a blue square. My previous build took the full 30 seconds to do nothing.

The new one finished **all eight drops in 14.95 seconds**. I checked the release and the next two pictures each time. The player also picked the right endpoints on **112 new layouts** across eight colors.

Kaggle ran the new notebook privately. All 596 decisions and pictures in the four public openings matched the scored copy. My official score is still **0.164**.

[How I tested it](benchmarks/directed-drags/README.md) · [Eight releases](benchmarks/directed-drags/browser.json) · [Fresh layouts](benchmarks/directed-drags/layouts.json) · [Issue 357](https://github.com/lucronn/sdcp/issues/357)

## I put the controls in a table and broke the player

I changed four lines of instructions. Same keys, same warehouse, same crates. My Kaggle player considered the situation for 45 seconds and took the afternoon off.

I taught it to read the table. It solved the warehouse in **7 seconds**. On a sliding puzzle it went from zero moves to **46 verified slides in 30 seconds**. Ten more inputs are still unconfirmed.

I also tested a 200 ms delay between aiming and clicking. Clicking the last visible center would have hit **48 of 144** moving targets. Tracking their motion hit **144 of 144**. These were synthetic targets moving in straight lines.

The combined notebook repeated all 596 decisions and images on the four public openings. Kaggle ran it privately and returned all 33 cells intact. My official Kaggle score is still **0.164**. The new results are from practice.

[Paired games, timing and code](benchmarks/unfamiliar-game-coverage/README.md) · [Moving targets](benchmarks/unfamiliar-game-coverage/targets.json) · [Four public games](benchmarks/unfamiliar-game-coverage/stock.json) · [Issue 356](https://github.com/lucronn/sdcp/issues/356)

## Did both windows still match?

I took a 32 × 32 pixel sample from each of two windows. One window changed between readings. I brought it back, covered part of it, then uncovered it. I tested four ways to check whether both samples still matched the screen, 48 checks each.

Reusing the two old samples was quick. It was also wrong **24 times**.

Taking two fresh samples each time took **3.20 ms** at the median. Checking SDCP’s local record of the two areas took **0.36 ms**, with zero additional image requests. Both got the 36 visible cases right and reported “unknown” for the 12 covered ones. SDCP also found the first frame where both images appeared together in all 48 checks.

These timings start after the first two samples. SDCP checked the image already on display. Waiting for a fresh frame took 18.60 ms at the median. I verified all four methods against a separate recording of the test desktop.

[All 192 checks and timings](benchmarks/desktop-demos/three-loops/check-two-windows.json)

## The compressed game package in the VM

I ran the 13.42 MB package in offline Chromium. The same patch of Freedoom changed **33.87 times a second** by itself and **33.71** with the three startup processes open. Both cleared 30. I counted for a minute each. The player sent zero game inputs.

All 63 tests passed inside the VM. In a separate messaging test, a writer sent 3,600 updates and a slower reader checked 360 times. It got the newest update every time. The other 3,240 went straight into retirement.

[VM measurements](benchmarks/desktop-demos/three-loops/compressed-browser.json) · [Package timings](benchmarks/desktop-demos/three-loops/package-delivery.json) · [Issue 350](https://github.com/lucronn/sdcp/issues/350)

## One frame too many

For the game VM, I set the cutoff at **1,800 visible changes in a minute**. In a test with 1,799, I hid the last frame of warm-up. Both counters gave me 1,800. Apparently the easiest way to make the cutoff was to look away.

I fixed how the browser and native tests count a change when a frame goes missing. The 1,799 case now falls short, and a change on the first timed frame still counts. I ran both versions of the native counter over eight recorded minutes from the VM. They agreed on every total, from 2,018 to 2,020.

[Four timing tests and eight VM checks](benchmarks/desktop-demos/three-loops/presentation-boundary.json) · [Issue 350](https://github.com/lucronn/sdcp/issues/350)

## Can the game keep up with three processes open?

I ran Freedoom in an offline browser and counted how often a small patch of the screen changed. I got **33.72 changes per second** with the browser alone and **33.66** with Eyes, Hands and Brain open for a minute. Both cleared 30. These early versions checked in within 1.73 seconds and then waited. Hands had the easiest job. Zero clicks.

I also caught the file server unpacking the same files twice. It now keeps the verified bytes for the first request. In six paired Linux tests with the same compressed package, median time to receive, verify and serve the startup files fell from **345 ms to 238 ms**. That measures loading files on the host. The browser test above used the earlier build.

[VM measurements](benchmarks/desktop-demos/three-loops/browser-supervision.json) · [File delivery timings](benchmarks/desktop-demos/three-loops/package-delivery.json) · [Issue 350](https://github.com/lucronn/sdcp/issues/350)

## Six milliseconds was too soon

I checked six recorded clicks on a test button in a Linux VM. While the pointer covered the button, SDCP held back its usual summary of what changed. That took about 300 milliseconds, mostly spent moving the mouse.

In **five of six clicks**, a small image saved within **19 ms** of release already showed the new pixels above the pointer. I checked them against the expected image afterward. In those five cases the pixels were available at least **289 ms** before the summary.

One image was on disk within 6 ms. Lovely picture of the old button.

[All six measurements](benchmarks/desktop-demos/three-loops/cursor-timing.json) · [Issue 355](https://github.com/lucronn/sdcp/issues/355)

## Five hits in Whack-a-Mole

SDCP tracked the moles on screen in a live Linux VM and hit **all five in five clicks**. It saw the fifth checkmark 5.68 seconds after the fresh board appeared. One click on Verify took it from Level 10 of Neal.fun’s *I’m Not a Robot* to Level 11, Waldo.

[Watch the 10-second round](media/desktop-demos/screen-to-action/whack-a-mole.mp4) · [Click and checkmark times](benchmarks/desktop-demos/whack-a-mole.json)

## Skipping 3,240 updates on purpose

If the game sends 60 updates a second and the agent checks six times a second, I want it looking at the game as it is now. Catching up on last Tuesday can wait.

I sent 3,600 numbered test messages through SDCP in a minute. **All 360 reads got the newest message.** The reader counted every update it skipped. Memory grew during warm-up, then stayed flat across all 61 samples in the measured minute.

I also forced the recorder to fail after 20 rows. It kept the evidence and marked the run unscored. The player audit caught all three planted problems, including a game-specific file.

[Measurements and earlier failures](benchmarks/desktop-demos/three-loops/channels.json) · [Issue 353](https://github.com/lucronn/sdcp/issues/353) · [Issue 354](https://github.com/lucronn/sdcp/issues/354)

## Three processes in under two seconds

Eyes read a small patch of the screen. Hands checked the input device. Brain waited for a reply from GPT‑6.2‑Sol. From the moment the player got the game screen, all three checked in within **1.97 seconds** on one run and **1.69 seconds** on the other. I gave them ten.

I tried again with the input device, screen access and model connection missing one at a time. Each attempt stopped before play and named the problem. Across all five tests, Hands pressed a grand total of **zero keys**.

[Timing and failure tests](benchmarks/desktop-demos/three-loops/supervisor.json) · [Issue 352](https://github.com/lucronn/sdcp/issues/352)

## Starting without a cheat sheet

I want the agent to figure out the controls itself. First I checked whether I was accidentally giving it the answers. I launched Freedoom twice. Both times the instructions, environment and settings contained zero hints about the game’s name, controls or level.

Each test player read one 128 × 128 patch and exited. The pixels matched. The two checks took **2.83 and 2.70 seconds**, including startup and shutdown. I also tried a loading page that looked ready before the last file arrived. SDCP waited for the picture to change.

[Startup measurements](benchmarks/desktop-demos/three-loops/handoff.json) · [Issue 351](https://github.com/lucronn/sdcp/issues/351) · [Game staging](https://github.com/lucronn/sdcp/issues/350)

## First Kaggle score

I submitted the notebook that cleared 100 rows across eight practice boards. On Kaggle’s public leaderboard it scored **0.164**, placing **2,545th of 3,850 teams** on December 28. The median was 0.333.

The practice test measured one game. Kaggle averages 16 for the public score. I have a baseline and a fairly generous amount of room above it.

[Score and standings](benchmarks/falling-blocks/bar-redraw/leaderboard.json) · [Notebook and practice results](benchmarks/falling-blocks/bar-redraw/qualification.md) · [Live leaderboard](https://www.kaggle.com/competitions/generalist-gaming-agent/leaderboard) · [Issue 346](https://github.com/lucronn/sdcp/issues/346)

## A minute in the browser

I want to check that an unfamiliar game runs fast enough without seeing it before the first attempt. I tried the check on one I already know, Freedoom.

I booted the VM three times and let the game run offline in Chromium. SDCP counted changes in the same small patch for one minute each time. **2,021, 2,020 and 2,024 changes.** That’s about 33.7 a second on the CPU. The cutoff is 30.

The first ten-second check came in at 29.9. The longer runs gave the game a second to warm up once it started moving.

I verified demo files for **four of five candidates** and browser engine downloads for two. The blind test needs four complete offline builds with permission for automated play. Zero qualify so far.

A broken download used to stop the whole test. I cut a test download short on purpose. SDCP picked the reserve, put the original back after a successful retry and used the cached copy on the third run.

[Browser measurements](benchmarks/desktop-demos/three-loops/browser.json) · [Admission checks](benchmarks/desktop-demos/three-loops/preflight.json) · [Issue 350](https://github.com/lucronn/sdcp/issues/350)

## The same start, twice

I let Freedoom run, rewound the whole VM and compared every pixel with the opening screen. **921,600 out of 921,600 matched.** I tried again after a fresh boot and got the same picture.

A screenshot could pass that part. I also changed one value in memory and another on disk. Both came back. The same game process kept drawing, and SDCP saw movement under a new run ID.

That gives two players the same starting point. All six core checks passed, three after retries. The measurement includes the failed attempts.

[Tile hashes, motion and test results](benchmarks/desktop-demos/three-loops/first-screen.json) · [Issue 349](https://github.com/lucronn/sdcp/issues/349)

## The game kept up. The timer slipped.

I gave one of the VM’s four CPU cores a full-time job hashing the same 64 KiB to simulate the load of a vision worker. It seemed happy enough.

I ran the same minute of Freedoom four times. SDCP saw **33.63 visible changes a second** in one patch of the screen with the game alone and **33.67** with the busy core and an 8 ms timer. Each run had 2,100 output frames. The patch sometimes stayed still, so I only counted changes I could see.

The timer had a harder time. With the game alone, 99% of wakes were within **1.76 ms** of schedule. With the extra work, that rose to **3.21 ms**. One wake was over a full tick late. I’ll test the timing on a separate core before relying on it for game input.

[Four runs](benchmarks/desktop-demos/three-loops/headroom/result.json) · [How I counted frames](benchmarks/desktop-demos/three-loops/headroom/README.md) · [Raw samples](benchmarks/desktop-demos/three-loops/headroom/samples.json.gz) · [Recalculate](benchmarks/desktop-demos/three-loops/headroom/check.py) · [Issue 348](https://github.com/lucronn/sdcp/issues/348)

## Restoring the same desktop between trials

I saved a running Linux desktop, changed one value on disk and another in memory, then restored it. Both original values came back. The same process kept drawing the screen for five seconds on each of two checks.

This matters when I compare two players. A fresh start can put them in different situations. I want both to face the same first frame.

The test ran in **83.3 seconds** on the current 554-file build. It also caught a failed launch and a crash I caused on purpose. Next I’ll measure how many different frames a game can draw while one CPU core handles vision.

[Test results and build hashes](benchmarks/desktop-demos/three-loops/phase-1.json) · [Issue 347](https://github.com/lucronn/sdcp/issues/347)

## Twelve seconds and two more rows

I paused both recordings just after row 12. Every pixel matched. One clock read **175.65 seconds**. The other read **163.05**.

The game ends at 180. The new player had time to clear two more rows.

I tested three fixes together on eight new boards. SDCP cleared more rows on five and tied on three, **100 rows to 92**. It placed more pieces on all eight, **286 to 268**. The copy I downloaded from Kaggle repeated all 59,759 recorded decisions. These are practice results.

[Watch the 37-second comparison](media/practice-demos/bar-qualification/twelve-seconds.mp4) · [All eight pairs](benchmarks/falling-blocks/bar-redraw/qualification.md) · [Measurements](benchmarks/falling-blocks/bar-redraw/comparison/results.json) · [Film timing](benchmarks/falling-blocks/bar-redraw/comparison/film.json) · [Issue 346](https://github.com/lucronn/sdcp/issues/346)

## Four missing cells

The orange piece disappeared for **50 milliseconds**. SDCP spent **28.6 seconds** considering the matter.

I taught it to remember where the piece landed for one more turn. This time it moved the bar left and cleared the row in **4.45 seconds**. Same three-minute board, **13 rows instead of 6**.

I tried six new boards. The fix never kicked in. Both versions made the same 5,394 decisions and cleared 68 rows.

[Watch the 33-second comparison](media/practice-demos/bar-redraw/four-missing-cells.mp4) · [All seven pairs](benchmarks/falling-blocks/bar-redraw/README.md) · [Measurements](benchmarks/falling-blocks/bar-redraw/results.json) · [Issue 345](https://github.com/lucronn/sdcp/issues/345)

## One picture late

The game accepted the key. The picture showing it worked arrived 50 milliseconds late. I taught SDCP to remember what it pressed.

On five new boards it built the same piles **4 to 15.6 seconds sooner**. On the sixth it spent **28.6 seconds** watching a bar fall. Apparently I had time for that.

Across the six games it placed **212 pieces versus 202** and cleared **65 rows versus 62**. Four wins, one tie and one fairly educational loss.

[Watch the 28-second comparison](media/practice-demos/delayed-drop/one-picture-late.mp4) · [All seven pairs](benchmarks/falling-blocks/delayed-drop/README.md) · [Measurements](benchmarks/falling-blocks/delayed-drop/results.json) · [Compare the piles](benchmarks/falling-blocks/delayed-drop/placements.json) · [Issue 344](https://github.com/lucronn/sdcp/issues/344)

## The missing square

The yellow square disappears for 50 milliseconds. SDCP spends 1.6 seconds getting over it.

I taught the player to remember where it saw the square land and check that spot again. On all six new boards, the first time that mattered, it saw the whole next piece in **0.25 seconds**.

That bought four extra pieces and **one more row** in 18 minutes. The extra row came on board P. The other five tied.

[Watch the 28-second comparison](media/practice-demos/landing-frame/the-missing-square.mp4) · [All seven pairs](benchmarks/falling-blocks/landing-frame/README.md) · [Measurements](benchmarks/falling-blocks/landing-frame/results.json) · [Issue 343](https://github.com/lucronn/sdcp/issues/343)

## A shortcut on the second move

Watch tile **4** on the left and **5** on the right. Same puzzle, same first move. The new search found a way to finish in 60 more slides. It won in **24.8 seconds**. The current player took **31.2**.

On three boards I used for tuning, the trial saved 34 slides out of 200. On two new boards it saved **zero**. On one of them the old player found the same four-move saving eight seconds later. Both finished together.

I’m keeping the current player.

[Watch the 32-second race](media/practice-demos/fifteen-earlier-finish/before-the-first-arrow.mp4) · [All eight comparisons](benchmarks/numbered-tiles/keyboard-shortcuts/earlier-finish/README.md) · [Measurements](benchmarks/numbered-tiles/keyboard-shortcuts/earlier-finish/results.json) · [Issue 342](https://github.com/lucronn/sdcp/issues/342)

## Two digs, two different reads

I read 159 rows of a picture to decide to do nothing. I've got that down to 66.

The robot was still digging. A couple of seconds later the next dig finished, and the old player had to open the same picture twice. SDCP now uses the time since the click and the distance to the block to decide how much of the picture to read.

The 32 turns that changed used **21% less CPU on Mac and 20% less on Ubuntu**. Over all 1,347 timed turns, that saved 2.7% and 0.9%. All 7,345 replayed decisions matched.

[Watch both digs in 30 seconds](media/practice-demos/cave-board-clock/two-digs.mp4) · [See the measurements](benchmarks/cavebots/board-clock/README.md) · [Mac](benchmarks/cavebots/board-clock/mac.json) · [Ubuntu](benchmarks/cavebots/board-clock/ubuntu.json) · [Issue 341](https://github.com/lucronn/sdcp/issues/341)

## One bar, three notebook files

A bar appeared, dropped one square and cost SDCP 32.4 seconds. I fixed the wait. Then I checked whether the fix survived the trip to Kaggle.

The file came back 140,403 bytes smaller. It still turned the bar on the first move and matched **32,791 of 32,791 decisions**.

I selected `cleared-entry` for the contest. It also includes the [faster maze reader](benchmarks/maze-reserves/terrain-window/README.md).

[Watch the 36-second comparison](media/practice-demos/block-clear-entry/after-the-clear.mp4) · [Check the saved notebook](benchmarks/falling-blocks/cleared-entry/qualification.md) · [Decision counts and hashes](benchmarks/falling-blocks/cleared-entry/delivery.json) · [Issue 340](https://github.com/lucronn/sdcp/issues/340)

## Waiting for a row I cleared

I cleared a row. SDCP spent **32.4 seconds** waiting for it to come back.

The next bar had already dropped one square. I had a picture from 50 milliseconds earlier, so I checked where the blocks landed and followed the bar down.

SDCP turned it on the first move. In three minutes it placed **34 pieces instead of 28** and cleared **12 rows instead of 9**. I tried four new boards. All four were ties.

[Watch the 36-second comparison](media/practice-demos/block-clear-entry/after-the-clear.mp4) · [All ten games](benchmarks/falling-blocks/cleared-entry/README.md) · [Row counts and timing](benchmarks/falling-blocks/cleared-entry/results.json) · [Issue 339](https://github.com/lucronn/sdcp/issues/339)

## A wall made of letters

I picked up a snack. The game printed “+10 Battery” over the floor. For a moment, SDCP thought I’d built a wall.

I was rebuilding all 600 tiles to check five. Now I read just the strip under the letters. All 162,432 pixels matched across 57 checks.

The 34 decisions that needed a second look used **59% less CPU on Mac and 70% less on Ubuntu**. That was 34 of 4,796 moves. Across all four games I saved **2.0% on Mac and 1.9% on Ubuntu**.

[Watch the 31-second comparison](media/practice-demos/maze-terrain-window/five-tiles.mp4) · [Mac and Ubuntu measurements](benchmarks/maze-reserves/terrain-window/README.md) · [Decision times](benchmarks/maze-reserves/terrain-window/results.json) · [Issue 338](https://github.com/lucronn/sdcp/issues/338)

## One floor farther

The game accepted my key. The robot on screen was still standing there.

I let SDCP send the next key early when one move would bring it closer to every possible flower position. On the board in the video, lunch arrived **0.2 seconds earlier**. By the end, SDCP reached 1,519 points **5.6 seconds sooner** and had time for one more floor.

I checked all 133 early moves against the recordings. Scores went up on three of four new practice boards. The fourth tied. On one board, SDCP took longer to beat the old score and pulled ahead with 0.4 seconds left.

[Watch the 37-second replay](media/practice-demos/maze-common-step/the-next-step.mp4) · [See the four scores](benchmarks/maze-reserves/common-step/README.md) · [Check all eight games](benchmarks/maze-reserves/common-step/results.json) · [Issue 336](https://github.com/lucronn/sdcp/issues/336)

I downloaded the notebook Kaggle saved and replayed **28,296 decisions**. All matched the trial. Every one of the 23,202 decisions outside the maze also matched the previous player. I selected this notebook for the contest. [Kaggle checks](benchmarks/maze-reserves/common-step/qualification.md) · [Delivery report](benchmarks/maze-reserves/common-step/delivery.json) · [Issue 337](https://github.com/lucronn/sdcp/issues/337)

## One press instead of 26

SDCP pressed Left. The game accepted it. The picture still showed the piece in the same column, so SDCP pressed Left again. It pressed Right twice to make up for it. This went on for a while.

I gave the first press one more turn to show up. The piece landed on target with **one sideways press instead of 26**. The next piece arrived 3.95 seconds sooner.

On three fresh practice boards I cleared **29 rows**, up from 25 with the previous experiment and 21 with the previous selection.

[Watch the 32-second replay](media/practice-demos/first-shift/wait-one-turn.mp4) · [Check all 14 games](benchmarks/falling-blocks/first-shift/README.md) · [Every row and timing](benchmarks/falling-blocks/first-shift/results.json) · [Practice notebook](https://github.com/lucronn/sdcp/releases/tag/first-shift-wait) · [Issue 334](https://github.com/lucronn/sdcp/issues/334)

I downloaded the copy Kaggle saved and replayed **23,500 decisions**. Every one matched. I made this the contest notebook. [Kaggle checks](benchmarks/falling-blocks/first-shift/qualification.md) · [Decision counts](benchmarks/falling-blocks/first-shift/delivery.json) · [Issue 335](https://github.com/lucronn/sdcp/issues/335)

## One tap before the piece appears in full

I stopped waiting for gravity. With one tap, SDCP saw the whole piece within a quarter of a second on **57 of 57 tries**. Waiting got there that quickly 9 times out of 80.

The faster player also found time to bury seven holes on one board. It cleared **19 rows** across two games. The selected player cleared 17 and my previous trial cleared 20. I kept the selected player.

[Watch the two boards](media/practice-demos/early-reveal/one-tap.mp4) · [Check all eight games](benchmarks/falling-blocks/early-reveal/README.md) · [Every row and timing](benchmarks/falling-blocks/early-reveal/results.json) · [Issue 333](https://github.com/lucronn/sdcp/issues/333)

## One picture back

I spent 21.6 seconds watching a bar fall. The picture I needed was already in memory, 50 milliseconds back. Reading it got the player moving on the first turn of all three recorded pauses.

On two fresh boards I also tried faster drops. I placed **63 pieces instead of 60** and cleared every row sooner. Final score by rows cleared, **21–21**. I kept the previous player.

[Watch the side-by-side comparison](media/practice-demos/falling-block-entry/one-frame-back.mp4) · [Check the four games](benchmarks/falling-blocks/entry-frame/README.md) · [Every clear and its timing](benchmarks/falling-blocks/entry-frame/results.json) · [Issue 332](https://github.com/lucronn/sdcp/issues/332)

## Seven libraries and one finish

I found a way for a rehearsal to pass with a missing C++ puzzle solver. The checker expected six libraries. The notebook had seven. I fixed the build and made the checker read the list from the notebook.

Both Linux hosts built all seven. **Only the race finished ten minutes** on each host. The other three games ran out of wall time. SDCP supplied **17,332 of 17,334** moves that had time to take effect.

[See the clocks and CPU use](benchmarks/maze-reserves/harvest-step/stock-clock/README.md) · [All sixteen current and previous game records](benchmarks/maze-reserves/harvest-step/stock-clock/results.json) · [Full rehearsal](https://github.com/lucronn/sdcp/actions/runs/52118338176) · [Issue 94](https://github.com/lucronn/sdcp/issues/94)

## Six tenths of a second

I went back to the first ship I lost. The red ship was crossing my path. I held Down.

I measured how far it moved between two pictures. On the replay that gave me **0.6 seconds of warning**. Across four other flights the same idea flagged **four of 22 losses**. I needed six to try it in a game.

[See the crossing](benchmarks/flight-shield-centers/crossing/README.md) · [First loss](benchmarks/flight-shield-centers/crossing/i-trial.json) · [Issue 331](https://github.com/lucronn/sdcp/issues/331)

## Four positions before a turn

I kept two positions from the last decision. That gave SDCP four looks at a ship without decoding another picture.

Across the two new recordings, **129 of 197** long forecasts landed within 15 pixels, up from 109. I wanted at least a 10% drop in median error on every recording. The last one managed **7.7%**. I stopped there.

[All five recordings](benchmarks/flight-shield-centers/tracking/turn/README.md) · [The last comparison](benchmarks/flight-shield-centers/tracking/turn/j.json) · [Issue 330](https://github.com/lucronn/sdcp/issues/330)

## Fifteen pixels

I used the brightness of 15 pixels to work out where a moving ship was headed. On 391 recorded paths, the median miss dropped from **15.7 pixels to 6.7**.

Then I played two new games. I made **$40 less** and lost **six more ships**. Excellent aim. Expensive hobby.

I kept the original pilot. The cash comes from the game screen. [Watch the 41-second comparison](media/practice-demos/flight-cockpit-motion/fractional-motion.mp4) · [How I measured it](benchmarks/flight-shield-centers/tracking/README.md) · [Game receipts](benchmarks/flight-shield-centers/tracking/results.json) · [Issue 329](https://github.com/lucronn/sdcp/issues/329)

## Two round trips

I taught SDCP to notice when it’s pacing. In this trial it took **8 moves instead of 20** to reach the stairs on the December 9 practice maze. That saved 4.8 seconds and 12 charge.

The stairs are four moves away. Progress.

The new player scored **1,924 instead of 1,855** on December 10 and tied on the other three mazes. I’d picked December 9 as the one it had to win. Both scored 300. I kept the current player.

[Watch both players](media/practice-demos/maze-charged-cycle/two-round-trips.mp4) · [How I checked the moves](benchmarks/maze-reserves/charged-cycle/README.md) · [Measurements](benchmarks/maze-reserves/charged-cycle/results.json) · [Issue 328](https://github.com/lucronn/sdcp/issues/328)

## Five points for a floor

I changed how SDCP decides whether to chase a moving flower. On the December 6 practice maze it caught two more flowers and climbed one fewer floor.

The game multiplies the floor by the amount of food. **25 × 43 = 1,075.** This time **24 × 45 = 1,080.**

I’d said it had to beat 1,075 and reach floor 25. An inconvenient thing to have written down.

[Watch both runs](media/practice-demos/maze-open-approach/five-points.mp4) · [The first different move](benchmarks/maze-reserves/open-approach/README.md) · [Measurements](benchmarks/maze-reserves/open-approach/results.json) · [Issue 327](https://github.com/lucronn/sdcp/issues/327)

## Six on the retry

I tried the battery fix on four new mazes. Four ties. Both versions sent exactly the same commands.

Then I watched the same player try the same room twice. From one battery to the stairs it took **20 steps the first time and six on the retry**. It got there **5.6 seconds sooner** with the same food and **14 more charge**.

The stairs were four steps away.

[Watch both attempts](media/practice-demos/maze-retry/six-on-the-retry.mp4) · [Why the player turned](benchmarks/maze-reserves/second-return/fresh-boards.md) · [Four comparisons](benchmarks/maze-reserves/second-return/series-results.json) · [Replay measurements](benchmarks/maze-reserves/second-return/retry.json) · [Issue 326](https://github.com/lucronn/sdcp/issues/326)

## One fewer return

I taught SDCP to check how much battery it would have left before taking the same round trip twice.

That saved **two moves**. It reached the battery, climbed one more floor and scored **1,075 instead of 1,032** on the December 6 practice maze.

On the next floor it ran out of charge. The battery was four steps away. Again.

[Watch the 34-second comparison](media/practice-demos/maze-second-return/one-fewer-return.mp4) · [The move that changed](benchmarks/maze-reserves/second-return/README.md) · [Measurements](benchmarks/maze-reserves/second-return/results.json) · [Issue 325](https://github.com/lucronn/sdcp/issues/325)

## One more battery

I sent SDCP the long way round for a battery. It picked up a flower on the way and arrived on floor 23 with **11 charge instead of six**.

Then it went up, down, up and down. A brief tour of the same square.

It got to floor 24 with **three charge**. The next battery was four steps away. Both versions scored **1,032** on Mac and Ubuntu.

[Watch the 46-second comparison](media/practice-demos/maze-station-approach/one-more-battery.mp4) · [What happened](benchmarks/maze-reserves/station-approach/README.md) · [Measurements](benchmarks/maze-reserves/station-approach/results.json) · [Issue 324](https://github.com/lucronn/sdcp/issues/324)

## One step sooner

I watched SDCP pick up 232 flowers. It stopped to admire every one.

I let it take the next step as soon as the game acknowledged the key, when the route was clear. On the November 25 practice maze that saved **0.2 seconds** on 26 pickups.

Same first 703 keys. **5.2 seconds earlier** to floor 31. Enough time for two more floors and **1,716 points**, up from 1,612 on Ubuntu. The Mac caught one more flower and scored 1,749.

[Watch the 35-second comparison](media/practice-demos/maze-harvest-step/one-step-sooner.mp4) · [How it works](benchmarks/maze-reserves/harvest-step/README.md) · [Measurements](benchmarks/maze-reserves/harvest-step/results.json) · [Issue 321](https://github.com/lucronn/sdcp/issues/321)

I tried four fresh mazes. **One win, three ties.** All 78 early moves landed where I expected. On December 5 I sent the same first 695 keys and had time for nine more. **1,519 became 1,650.** The other three gave me the same score sooner.

[Four-board results](benchmarks/maze-reserves/harvest-step/series-results.json) · [Why the clock changed the next key](benchmarks/maze-reserves/harvest-step/fresh-boards.md) · [Issue 322](https://github.com/lucronn/sdcp/issues/322)

I selected the earlier step for the contest notebook. The copy I got back from Kaggle reproduced **19,904 recorded commands** and **4,796 more** on the four new mazes. On both Mac and Ubuntu, all four starter games matched the previous release. [Release checks](benchmarks/maze-reserves/harvest-step/qualification.md) · [Game logs and timings](benchmarks/maze-reserves/harvest-step/entry.json) · [Download](https://github.com/lucronn/sdcp/releases/tag/maze-harvest-step) · [Issue 323](https://github.com/lucronn/sdcp/issues/323)

## The last flower

It took my player 17 moves to catch a flower. Then it did it again. At least it was consistent.

I gave it a short memory of the chase. On the next try it went to meet the flower and caught it in **four moves**. It checked the screen after each step in case the flower had other plans.

That saved enough charge to reach floor five. **36 points became 45** on the November 28 practice board. Same result on Mac and Ubuntu. On five other maze recordings all 5,995 decisions matched the current player.

[Watch the 34-second comparison](media/practice-demos/maze-return-intercept/the-last-flower.mp4) · [How it works](benchmarks/maze-reserves/return-intercept/README.md) · [Measurements](benchmarks/maze-reserves/return-intercept/results.json) · [Issue 319](https://github.com/lucronn/sdcp/issues/319)

I tried four new boards. Four ties. Across 4,796 decisions per player, every command matched. On the weakest board I arrived with **one charge**. The nearest battery was nine moves away. I kept the current player.

[Four-board results](benchmarks/maze-reserves/return-intercept/series-results.json) · [Why the batteries fell short](benchmarks/maze-reserves/return-intercept/fresh-boards.md) · [Issue 320](https://github.com/lucronn/sdcp/issues/320)

## One more move

I got the player to walk into a wall **8.8 seconds earlier**. On purpose.

Waiting for a flower costs one charge. I moved the wait to just before a battery. Both players left with **49**. The original player still had to pay for its wait later.

I made it to floor five with **one move left**. The nearest battery was three steps away.

**36 points each** on the November 28 practice board. I kept the current player. [Watch the 32-second comparison](media/practice-demos/maze-early-refill/one-charge.mp4) · [Mac and Ubuntu results](benchmarks/maze-reserves/early-refill/README.md) · [Measurements](benchmarks/maze-reserves/early-refill/results.json) · [Issue 318](https://github.com/lucronn/sdcp/issues/318)

## Up again?

My player went up, came back and decided to go up again. I suggested right.

It took one step toward a flower and waited against a wall for the flower to come to it. It reached the next floor **1.2 seconds earlier**, with an extra nutrient and 13 more units of charge.

On this board I got **1,364 points** on both Mac and Ubuntu. That’s 93 more than the previous trial and 31 more than the current notebook. The new rule kicked in once in 1,199 decisions. [Watch the 28-second comparison](media/practice-demos/maze-flower-return/one-turn.mp4) · [Scores and recordings](benchmarks/maze-reserves/flower-return/README.md) · [Issue 317](https://github.com/lucronn/sdcp/issues/317)

Across six boards I cut repeat commands from **45 to 24**. Two wins, four ties. I needed a win on a new board and got two ties, so I kept the current player.

On the last board both players scored **36**. Both had exactly enough battery to reach floor five. Staying alive cost extra. [All six games](benchmarks/maze-reserves/flower-return/series-results.json) · [Same picture, different clocks](benchmarks/maze-reserves/flower-return/clock-results.json) · [Four public games on Mac](benchmarks/maze-reserves/flower-return/mac-stock-results.json)

## One flower for two seconds

I fixed the missed flower. My score went down.

The new route cost two seconds. Ten floors later the player went up, down and up again while another flower got away.

At the last staircase both players had 41 nutrients. One had **1.4 seconds** left and picked up a flower on the way out. The other had **1.2** and took the stairs. That fifth of a second was worth **31 points**.

The detour scored **1,271**. The earlier trial scored **1,302**. I kept the current player at **1,333**. [Watch the 42-second comparison](media/practice-demos/maze-flower-detour/one-flower.mp4) · [Measurements](benchmarks/maze-reserves/flower-detour/README.md) · [Practice notebook and cameras](https://github.com/lucronn/sdcp/releases/tag/maze-flower-detour) · [Issue 316](https://github.com/lucronn/sdcp/issues/316)

## Two steps to the stairs

My maze player went back and forth in front of the stairs. Apparently it needed a second opinion.

I made it check the last four places it stood before turning back again. Repeat moves fell from **22 to 6** on one board. The score went from **1,392 to 1,519** on both Mac and Ubuntu.

On the new boards I got a tie and a loss. The trial cut repeat moves from 12 to 3 in the last game but finished one nutrient short. That cost 31 points. I kept the current player. [Watch the 33-second comparison](media/practice-demos/maze-nearby-exit/short-way-down.mp4) · [Four boards and the replay fix](benchmarks/maze-reserves/nearby-exit/README.md) · [Practice notebook and recordings](https://github.com/lucronn/sdcp/releases/tag/maze-nearby-exit) · [Issue 315](https://github.com/lucronn/sdcp/issues/315)

## The stairs looked like a wall

In eight seconds my player checked the same staircase 30 times. It was still there.

I changed when it reads the full picture and sped up the score reader. Extra checks near the bottom fell from **122 to 4** over the full game. The player used **6.3% less decision CPU on Mac and 7.3% less on Ubuntu**. All 3,397 recorded decisions matched across three games. Live reply times were mixed. [Watch the 19-second comparison](media/practice-demos/maze-deep-stairs/one-pass.mp4) · [Timings and four fresh games](benchmarks/maze-reserves/deep-stairs/README.md) · [Practice build and raw data](https://github.com/lucronn/sdcp/releases/tag/maze-deep-stairs) · [Issue 314](https://github.com/lucronn/sdcp/issues/314)

## One picture for two checks

At 8.6 seconds the miner finished one dig and clicked the next block. My recorder opened the same picture three times to tell me that.

I made the two checks share one read. Across **672 turns**, current picture reads fell from **1,113 to 672**. Recording those changes used **31–38% less CPU** on my Mac. All 40 dig sheets matched byte for byte. The timer starts after the player replies. [See the three original pictures](benchmarks/cavebots/practice-rows/iron.png) · [Measurements and fresh game](benchmarks/cavebots/practice-rows/README.md) · [Issue 313](https://github.com/lucronn/sdcp/issues/313)

## Three to start, five to finish

I told the player it had three disks, needed five, and could never move two together. It counted three different answers and took the minute off.

I fixed how it reads the instructions. It now solves all three boards in the fewest moves on Mac and Ubuntu. I selected the notebook after Kaggle returned a copy that matched **19,904 recorded decisions**. [Watch the three games together](media/practice-demos/ring-setup-instructions/three-boards.mp4) · [Every move and the release checks](benchmarks/ring-stacking/brief/README.md) · [Kaggle receipt](benchmarks/ring-stacking/brief/hosted.json) · [Get the notebook](https://github.com/lucronn/sdcp/releases/tag/ring-setup-instructions)

On the four public games, the new release matched **1,192 of 1,192** moves and decision pictures from the previous version across Mac and Ubuntu. All eight rounds finished without a missed turn. [Practice results and reply times](benchmarks/ring-stacking/brief/README.md#the-selected-notebook-in-four-public-games)

## When the player solved the wrong puzzle

I asked for six rings. The player moved three in 10.9 seconds and called it a day.

I taught it to check the stack after each click on the plus button. It now moves **five rings in 31 moves** and **six in 63**, the minimum for both. The six-ring game took 101.7 seconds on Mac and Ubuntu. I checked every lift and drop against the game pictures. [Watch the 25-second comparison](media/practice-demos/requested-ring-count/six-rings.mp4) · [Both boards and the interrupted Mac run](benchmarks/ring-stacking/requested-count/README.md) · [Original frames](benchmarks/ring-stacking/requested-count/film.json) · [Play the practice build](https://github.com/lucronn/sdcp/releases/tag/requested-ring-count)

## Timing the first racing reply

I changed how the driver reads colors and loaded three image functions at startup. The median first reply went from **8.95 to 6.63 ms on Mac** and **9.51 to 6.81 ms on Ubuntu**. Starting the player and getting that reply took 161 ms longer on Mac and 41 ms longer on Ubuntu. All 32 six-second starts scored 32 points.

The new player matched **15,442 recorded moves**. It also answered all 596 requests in four fresh Ubuntu games. I put the change in development. [Both experiments](benchmarks/racing-health/diagonal-tables/README.md) · [Replay by game](benchmarks/racing-health/diagonal-tables/prepared/replay.json) · [Original timings and practice build](https://github.com/lucronn/sdcp/releases/tag/racing-channel-differences) · [Timing investigation](https://github.com/lucronn/sdcp/issues/22)

## Inside the 428 ms reply

I missed a timer in the next picture’s record. The player spent **423 ms** inside its first decision. Its thread used **11 ms of CPU**. That leaves 412 ms to explain. The workflow now checks the next receipt and reports the split whenever a reply misses a turn. [Original timings](benchmarks/racing-health/visible-bottom/gap-clocks.json) · [Reproduce the measurement](benchmarks/racing-health/visible-bottom/README.md#three-ubuntu-runs) · [Linux investigation](https://github.com/lucronn/sdcp/issues/22#issuecomment-8115901128)

## The notebook Kaggle sent back

I saved the racing update privately on Kaggle, downloaded it again and replayed **15,442 decisions**. Every move matched. It also kept both level-30 Color Hunter wins in the earlier recordings. I selected that notebook for the contest. [Download it](https://github.com/lucronn/sdcp/releases/download/visible-racing-bottom/sdcp-contest.ipynb) · [Kaggle receipt](benchmarks/racing-health/visible-bottom/hosted.json) · [Replay by game](benchmarks/racing-health/visible-bottom/returned-replay.json) · [Earlier wins](benchmarks/racing-health/visible-bottom/color-check.json) · [Release checks](benchmarks/racing-health/visible-bottom/README.md#the-notebook-kaggle-sent-back)

I played four new games with each copy on the Mac. All **596 moves** matched. All **592 confirmed moves** took effect at the same frames in both copies. Two replies differed by one frame in arrival or receipt timing. On Ubuntu the opening Space replies took 14 ms, 428 ms and 30 ms. They arrived at frames 5, 13 and 5 and took effect at 8, 16 and 8. The middle run missed two turns. All three reported zero timeouts. I added a count of missed turns to the workflow. The ranked submission was a dry run. [Four games and the timing differences](benchmarks/racing-health/visible-bottom/README.md#four-fresh-games) · [Original logs](benchmarks/racing-health/visible-bottom/entry-archives.json) · [Measured results](benchmarks/racing-health/visible-bottom/delivery.json) · [New summary](https://github.com/lucronn/sdcp/actions/runs/52080837062) · [Submission rehearsal](benchmarks/racing-health/visible-bottom/handoff.json)

## Three frames and one point

I changed how the driver reads its health. On a road it had never seen, it spent an extra **0.15 seconds** on the green line. Both cars hit the same obstacle at the same time. The old one scored 2,226. The new one scored **2,227**. I checked 119,960 pictures to find that point. [Watch the 19-second race](media/practice-demos/racing-visible-bottom/one-point.mp4) · [Frames and scores](benchmarks/racing-health/visible-bottom/one-point.json) · [Both finish screens](benchmarks/racing-health/visible-bottom/README.md) · [Five paired races](benchmarks/racing-health/visible-bottom/results/qualification.json)

The other four races tied. The trial passed the practice test. On the Mac and Ubuntu the first 32 moves now match, up from 15. The next disagreement came from 14 missing pixels inside the car. Swapping just the measured position flipped both decisions. [See what each detector saw](benchmarks/racing-health/visible-bottom/next/new-turn.png) · [Both computers](benchmarks/racing-health/visible-bottom/hosts.json) · [Replayed decisions](benchmarks/racing-health/visible-bottom/next/next-turn.json)

I also tried the notebook in the format Kaggle's client prepares for upload. It repeated all **15,442 decisions** in the eight recordings. [Offline packaging check](benchmarks/racing-health/visible-bottom/offline.json)

## The row that changed the turn

I ran the same driver on Mac and Ubuntu. At 3.2 seconds the Mac waited and Ubuntu moved up. Swapping two pixels was enough to change the decision. The Mac counted an extra row of blue as health. I measured from the bottom of the car and ran it again. This time it moved up. [Watch both runs](media/practice-demos/racing-visible-bottom/two-pixels.mp4) · [Frame hashes](benchmarks/racing-health/visible-bottom/film.json) · [All 16 combinations](benchmarks/racing-health/visible-bottom/swaps.json)

That fixed one disagreement. I checked six previous recordings to see how often the evidence was that clear. Of 146 changed readings, 34 lined up exactly with the bottom edge in the original picture. In 103 the edge was halfway between the two estimates. Nine were too hard to call. [See the measurements](benchmarks/racing-health/visible-bottom/camera.md) · [Half a row](benchmarks/racing-health/visible-bottom/midpoint.json) · [Five paired race tests](https://github.com/lucronn/sdcp/issues/309)

## Five points on a familiar road

I flagged three bad turns, then ran the same road again with a different steering rule. It gained **five points**, from 3,443 to 3,448. All 17 extra green frames fell inside those three turns. On three new roads the two drivers made identical moves. On the fourth, nine moves changed and the score tied again. I kept the current contest notebook. [Five pairs of races](benchmarks/racing-health/stripe-followup/README.md) · [First different move](benchmarks/racing-health/stripe-followup/results/repeat/stripe-difference.json) · [Selection test](benchmarks/racing-health/stripe-followup/results/qualification.json)

On one of the new roads both drivers got 2,124. My original scorer gave them 2,123 each. At least it was impartial. Reading 21 extra pictures across 18 races gave me the same 18 scores as checking all 215,928 pictures. [Result card](benchmarks/racing-health/stripe-followup/scores/b-7475.jpg) · [Scorer checks](benchmarks/racing-health/stripe-followup/scores/followup/) · [Live Ubuntu run](benchmarks/racing-health/stripe-followup/scores/ubuntu.json)

## Two pixels changed the steering

I ran the same notebook on Mac and Ubuntu. Both drivers made the same first 15 moves. At **3.20 seconds** the Ubuntu driver moved up for four ticks. The Mac driver waited. The score was 16 on both screens. [First steering difference](benchmarks/racing-health/stripe-followup/scores/two-pixels.png) · [Original Mac picture](benchmarks/racing-health/stripe-followup/scores/mac-64.jpg) · [Original Ubuntu picture](benchmarks/racing-health/stripe-followup/scores/ubuntu-64.jpg)

I swapped colors between the two pictures at three spots on the edge of the car. I tried every combination. Swapping one pixel kept the same move. Swapping any two shifted the estimated center of the car by one row. That changed its health reading enough to flip the move. [All 16 checks](benchmarks/racing-health/stripe-followup/scores/first-split.json) · [Reproduce the comparison](benchmarks/racing-health/stripe-followup/finish.md)

## The point between two decisions

The game said 1,909. My scorer said 1,908. For once I could blame the scorekeeper. I wrote that too. [Watch the missing point](media/practice-demos/racing-last-point/last-point.mp4) · [Five frames](benchmarks/racing-health/stripe-followup/film.json)

The game sends four pictures at a time. At the finish, the scorer now checks the pictures just before the menu. That took **five extra reads across eight races**. All eight scores agreed with a separate check of 95,968 pictures. [The scorer and all eight results](benchmarks/racing-health/stripe-followup/finish.md) · [The original run](benchmarks/racing-health/stripe-followup/scores/crash.json)

## Two more frames before the crash

I left the car six pixels of room to dodge. It crashed **0.10 seconds later**. The extra time was worth a point, which my scorer promptly missed. It checked every fourth frame. The score went from 1,908 to 1,909 on frame 6,707. Frame 6,708 was the start screen. [See both cars and the scores](benchmarks/racing-health/one-step-in-reserve/turn-photos.png) · [Check the readings](benchmarks/racing-health/one-step-in-reserve/turn-photos.json)

The new driver gained **five points** on one fresh road and tied on the other two clean runs. Both drivers still crashed on the road I wanted to fix, so I kept the released notebook. [Four roads and three other games](benchmarks/racing-health/one-step-in-reserve/README.md) · [The three turns that cost points](benchmarks/racing-health/one-step-in-reserve/late-turns.json) · [All seven pairs](https://github.com/lucronn/sdcp/releases/tag/reserve-racing-step)

## When the car detector is wrong

Six minutes into a race, the tracker put the car ten pixels to the left of where it was. The driver steered right and drove off the line. The new version checked the line first. It was green, so the car was already scoring. Doing nothing was worth seven frames. [Watch the two drivers](media/practice-demos/racing-green-stripe/hold-the-line.mp4) · [The picture and both commands](benchmarks/racing-health/late-departures/results/stock/stripe-difference.json)

Over ten minutes, the revision finished **3,533 to 3,530**. The two new courses tied at **1,908** and **3,505**. I wanted a win on a fresh course before switching, so I kept the released notebook. The other three games matched on all 447 decisions. [Six full races and all three controls](benchmarks/racing-health/late-departures/) · [Original recordings](https://github.com/lucronn/sdcp/releases/tag/green-stripe-check)

## Turning back after the refill

At 17.80 seconds both cars were headed for the same blue square. The old player kept driving toward it. The revision could see that two keys already in the queue would collect it, so it turned back toward the scoring stripe. Both took the refill at 17.90. The revision got back on the stripe **0.20 seconds sooner** and finished **170 to 168**. [Watch the 12-second side-by-side](media/practice-demos/racing-queued-refill/already-on-the-route.mp4) · [Both games and the first different move](benchmarks/racing-health/queued-refill/mac-known.json)

On a new 45-second layout the revision gained **3 points on Mac** and **1 on Ubuntu**. The second layout tied at **243** on both hosts. In all eight instances where the player counted on its scheduled steering to collect a refill, the car’s fill visibly rose within two frames. [Six paired races](benchmarks/racing-health/queued-refill/qualification.json) · [Picture-by-picture check](benchmarks/racing-health/queued-refill/) · [Full ten-minute public course](https://github.com/lucronn/sdcp/actions/runs/52067766459)

Over ten minutes the **release won 3,530 to 3,529**. The revision gained four frames on the first return. At 542.90 seconds it left the stripe for seven frames while the release stayed on it. The release finished two green frames ahead. Both cars went the distance without crashing. I kept the release selected. The other three public games matched on all **447 decisions**. [Eight matched pictures](benchmarks/racing-health/queued-refill/full/score-photos.png) · [Full race and three other games](benchmarks/racing-health/queued-refill/full/) · [All four results](benchmarks/racing-health/queued-refill/full/qualification.json)

## Which rows repeat in the racing camera

About **62% of the resized rows** in two Off Line recordings could be copied from the row above. The revised reader returned the same pixels on **1,168 pictures** and made the same **297 steering decisions**. On a new run of the standard course, both notebooks scored **168** on Mac and Ubuntu. All **149** decision pictures and controls matched within each pair. [Watch the 10-second row overlay](media/practice-demos/racing-camera-rows/repeated-rows.mp4) · [Pictures and controls from the fresh race](benchmarks/held-out-racing/equal-camera-rows/mac-fresh.json)

On the first recording, the revised reader used 1.7% less decision CPU on Mac and 0.8% less on Ubuntu. On the second, it used 6.8% more on Mac and 16.9% more on Ubuntu. A same-thread Mac follow-up measured less than a 1% change either way. I kept the current contest release. [Paired timings, accuracy and independent Linux tests](benchmarks/held-out-racing/equal-camera-rows/) · [Selection criteria](benchmarks/held-out-racing/equal-camera-rows/qualification.json)

## Finishing two unopened color games

I froze both notebooks before choosing two more Color Hunter courses. The previous notebook stopped at **levels 28 and 29**. The revision reached the game's **level-30 win screen on both courses in 17.6 seconds**, first on Mac and again on Ubuntu. Every game kept all three lives. [Watch both Ubuntu finishes](media/practice-demos/odd-color-tiles/two-unopened-boards.mp4) · [Eight final screens](benchmarks/odd-color-tiles/faint-colors/win-check/final-screens.png) · [Registered conditions and all results](benchmarks/odd-color-tiles/faint-colors/win-check/)

The scorer checked the game's own lettering and the receipt for the click that ended play. When I put a level-29 header over a win screen, removed the message or removed the receipt, it withheld the win. Kaggle's returned notebook reproduced all **298 decisions** from the two new games. [Win-screen controls](benchmarks/odd-color-tiles/faint-colors/win-check/mac-terminal-controls.json) · [Kaggle replay of the first course](benchmarks/odd-color-tiles/faint-colors/win-check/kaggle-oblong.json) · [Kaggle replay of the second course](benchmarks/odd-color-tiles/faint-colors/win-check/kaggle-compact.json)

I replayed the notebook I downloaded from Kaggle on all four public starter games. It matched all **596 recorded actions**, 149 per game. The longer mixed replay first differed from its old recording on the fifth Warehouse decision. The previous release, this release and the Kaggle copy all chose Down there. [Per-game counts and the first changed move](benchmarks/odd-color-tiles/faint-colors/kaggle/returned-public-games.json)

## Two levels of red

On a fresh Color Hunter board, three circles had red at **168 out of 255**. The fourth had **166**. The selected notebook waited at level 29. The new one checked five places on each circle twice, clicked, and reached **“You win!!!” at 17.6 seconds**. Mac and Ubuntu both reproduced it with all three lives. Both notebooks won the other fresh board. [Watch the 16-second comparison](media/practice-demos/odd-color-tiles/two-levels-of-red.mp4) · [Twelve final screens](benchmarks/odd-color-tiles/faint-colors/final-screens.png) · [Exact samples and click](benchmarks/odd-color-tiles/faint-colors/film.json)

My first test counted changes from one playable board to another. Winning removes the board altogether, so that count tied. I kept the result and registered two new courses that count the game's win screen directly. The candidate matched all **596 public-game controls** and both earlier square-game replays. [Original selection result](benchmarks/odd-color-tiles/faint-colors/qualification.json) · [Fresh win-screen test](benchmarks/odd-color-tiles/faint-colors/win-check/protocol.md) · [Practice notebook and original camera records](https://github.com/lucronn/sdcp/releases/tag/faint-piece-colors)

## Reading the Play button

On two fresh Ubuntu boards the previous player spent all 30 seconds at the menu. The revision read the label inside the button, reached the first grid in **0.90 and 0.85 seconds**, and picked **23 correct tiles on each board**. All three lives were still visible at the end. On Mac both versions reached round 25. [Watch the 17-second comparison](media/practice-demos/odd-color-tiles/reading-the-play-button.mp4) · [All eight final screens](benchmarks/odd-color-tiles/opening-label/final-screens.png) · [Every Ubuntu click](benchmarks/odd-color-tiles/opening-label/ubuntu-results.json)

Reading the archived wide Ubuntu menu took **7.5 ms of CPU, down from 23.4 ms**, with both players timed on the same Mac. The revision still decodes the picture but only checks the lettering inside the button. It also matched **596 of 596 decisions** from the selected ring player across the four public games. [All 21 timing pairs per picture](benchmarks/odd-color-tiles/opening-label/decision-cost.json) · [Four-game comparison](benchmarks/odd-color-tiles/opening-label/public-starters.json) · [Frozen build and qualification](benchmarks/odd-color-tiles/opening-label/)

## Finding the different shade

The previous notebook watched the opening menu for 30 seconds. The new one picked **24 tiles in 30 seconds**, then did it again on a narrow board it had never played. In Color Hunter, a separate game with circles, it picked **28 correctly** and kept all three lives. It stopped when the biggest difference between the four colors fell to **3 out of 255**. [Watch the two notebooks and inspect the first tile](media/practice-demos/odd-color-tiles/reading-the-grid.mp4) · [Six final screens](benchmarks/odd-color-tiles/mac-final.png) · [Every contact and level change](benchmarks/odd-color-tiles/mac-results.json)

Ubuntu reproduced **28 correct circle choices**. On both square games it stayed at the Play button. I kept the ring notebook selected. Across the four public starters, the two notebooks matched all **595 decisions received**. Blarglike missed one decision time. A separate run at the same seed matched all 149 decisions in that game. [Six Ubuntu screens](benchmarks/odd-color-tiles/ubuntu-final.png) · [First starter circuit and timing gap](benchmarks/odd-color-tiles/public-starters.json) · [Color notebook and original game recordings](https://github.com/lucronn/sdcp/releases/tag/different-colored-piece)

## Making room in the contest notebook

The selected notebook had **4,608 bytes** of upload room left. Packing five large game readers cut the official Kaggle request from **1,043,968 to 922,885 bytes**. The next build has **125,691 bytes** to spend. I downloaded all **27 Python files** Kaggle actually ran and compared all 981,859 bytes with the parent. Every byte matched. The compact build also matched **596 of 596 controls** over four public practice games. [Exact upload sizes](benchmarks/submission-output/compact-policy-sources/measurement.json) · [Kaggle’s output files and source receipt](benchmarks/submission-output/compact-policy-sources/hosted-sources.json) · [Starter games and reproduction](benchmarks/submission-output/compact-policy-sources/)

## Waiting for the ring to move

The first player pressed Space again before the game showed the lift. It put the ring back twice and finished in **25.3 seconds with 17 drops**. Waiting for the ring to visibly move brought that down to **24.1 seconds and 15 drops**, the shortest solution. The replay pauses on the exact picture where the players chose differently. [Watch the two players](media/practice-demos/ring-stacking/after-the-lift.mp4) · [The two keys and the shared picture](benchmarks/ring-stacking/confirmed-moves/original-board-mac.json)

On a fresh square board, the earlier notebook accidentally clicked the plus twice and set up five rings. It lifted one and stayed there. The revision clicked once and solved the four-ring game. The original game counters read **0/31 and 15/15** on Mac. [See the four final game screens](benchmarks/ring-stacking/confirmed-moves/mac-counters.png) · [Reproduce the comparison](benchmarks/ring-stacking/confirmed-moves/)

Ubuntu reproduced both Mac finishes in **24.1 seconds and 15 drops**. The revised player also matched all **596 decisions** from the preceding ring player on the four public starter games. Kaggle’s private copy reproduced all **598 decisions** on the original and square four-ring boards. [Ubuntu counters](benchmarks/ring-stacking/confirmed-moves/ubuntu-counters.png) · [Four-game comparison](benchmarks/ring-stacking/confirmed-moves/public-starters.json) · [Qualified notebook and source](https://github.com/lucronn/sdcp/releases/tag/confirmed-ring-moves)

## Moving a stack of rings

The previous contest notebook watched a three-ring puzzle for 30 seconds and moved nothing. The new player solved it in **10.90 seconds** on both a wide and a narrow board. Each finish took exactly seven drops. On a fresh four-ring board it clicked the plus button, moved the stack to the right in **25.30 seconds**, and finished with **17 drops against a minimum of 15**. Two early lifts put the ring straight back. [Watch the two notebooks side by side](media/practice-demos/ring-stacking/three-and-four-rings.mp4) · [All six Mac games and their input receipts](benchmarks/ring-stacking/mac-results.json)

Kaggle saved the notebook privately with internet off. The returned copy reproduced all **299 decisions** from the four-ring game. The trial also matched every one of the **449 decisions** from an older sliding puzzle. [Hosted run and ordinary output](benchmarks/ring-stacking/kaggle/hosted.json) · [Solved puzzle, source and measurements](benchmarks/ring-stacking/)

Ubuntu reproduced the Mac finishes, including both extra drops on the four-ring board. Across the four public starter games the new player and the selected contestant made the same **596 decisions**. [All six Ubuntu games](benchmarks/ring-stacking/ubuntu-results.json) · [Starter comparison](benchmarks/ring-stacking/public-starters.json) · [Download the notebook and game records](https://github.com/lucronn/sdcp/releases/tag/pictured-ring-stacks)

## Reading the finished smelter

On the August development map the miner waited for the stone counter to confirm a purchase. Reading the finished building let it click its next target at **441.80 seconds**. The previous miner waited until **443.00 seconds**. Both saw identical decision pictures through the first different click. The revised miner dug **83 blocks** by the end of the game, the earlier miner dug **81**, and both had ten purchases with exact stone payments. [Watch the two live games side by side](media/practice-demos/cave-smelter-controls/when-the-miner-moves.mp4) · [Original frames, actions and outcomes](benchmarks/cavebots/completed-smelter/participant/august-mac.json)

On a live Cavebots replay the miner ordered a smelter at **42.0 seconds**. At **42.25 seconds** the game printed “Smelter [HP: 100%]” and stone fell from 15 to 10. An independent check found the same full-health heading in four of five distinct archived purchases. On the fifth, the tooltip disappeared. The reader left that one open. [Five original picture sequences](benchmarks/cavebots/completed-smelter/smelter-headings.png) · [Live game and measurements](benchmarks/cavebots/completed-smelter/)

On the August replay the smelter cost **five stone**, and the stone counter fell by four. The first full-health building and the new balance appeared together at **441.65 seconds**, 0.25 seconds after the order. The next decision could read them at 441.80 seconds. All 2,249 decisions and 2,248 input receipts were present. [Watch the two purchases](media/practice-demos/cave-smelter-heading/did-the-smelter-build.mp4) · [Measured frames and balances](benchmarks/cavebots/completed-smelter/august-live.json)

On the recorded August decision at **441.80 seconds**, a trial notebook recognized the finished smelter and moved on. The previous notebook kept waiting. The ordinary November purchase gave both the same next move. Ten altered pictures or input sequences kept the optical check from confirming a build. [Notebook comparison and controls](benchmarks/cavebots/completed-smelter/participant/checks.json) · [Registered live test](benchmarks/cavebots/completed-smelter/participant/protocol.md)

In the first live November comparison, both notebooks made the same **299 decisions**, bought **three buildings** and excavated **15 blocks**. A source-rebuild test caught an omitted module after both games finished. [Game-by-game receipts](benchmarks/cavebots/completed-smelter/participant/november-first.json) · [Source build and test status](benchmarks/cavebots/completed-smelter/participant/)

On a fresh 30-second run of each public starter game, the new miner and the selected notebook made **596 identical decisions** when given the same game observations. All **592** previous inputs were acknowledged. This covers racing, maze navigation, mining and flight. The selected contest notebook remains `nearby-cave-dig`. [Four-game results](benchmarks/cavebots/completed-smelter/participant/public-starters.json) · [Download the experimental notebook and original games](https://github.com/lucronn/sdcp/releases/tag/pictured-smelter)

## Reading the generator price

Both Cavebots players saw the same generator for sale at **62.8 seconds**. They had one iron and 23 stone. The old reader looked at three letters, missed the offer and ordered another dig. The revised reader checked the full price and pressed Q. At **63.2 seconds**, its stone counter dropped from **23 to 17**. With the same purchase timing, it finished April with **four buildings instead of two**, and one fewer excavation. [Watch the two decisions](media/practice-demos/cave-generator-price/the-generator-offer.mp4) · [Source, original pictures and measured outcomes](benchmarks/cavebots/generator-line/)

In a ten-minute August practice game, the revised miner excavated **120 blocks**, up from **94** on the same map. Both miners had **ten purchases with exact stone debits** and showed 599 seconds of continuous battle. One additional smelter visibly reached full health. Its posted price was five stone and the counter fell by four, so the payment check left it unconfirmed. On two fresh 90-second maps every move matched. [Original smelter pictures](benchmarks/cavebots/generator-line/smelter-pictures.png) · [Offer, resource counters and frame digests](benchmarks/cavebots/generator-line/smelter-pictures.json)

Ubuntu reproduced the April purchase at **63.2 seconds**. The selected and revised notebooks made **449 identical moves** on each of the two fresh maps on each machine. July ended with different totals on the Mac and Ubuntu, but the two players tied within each host. The selected notebook remains `nearby-cave-dig`. [Six Ubuntu games](benchmarks/cavebots/generator-line/ubuntu-results.json) · [Independent build and tests](https://github.com/lucronn/sdcp/actions/runs/52042874595)

The selected miner finished September with **58 excavations and nine paid buildings**. Two attempts with the new reader each missed one of 2,999 decisions. On those replies, **139 ms** and **128 ms** elapsed before the notebook callback started. The callbacks took less than 0.03 ms each. Both attempts missed the registered timing requirement. [Graphic](benchmarks/cavebots/generator-line/mac-september-timing.png) · [Game clocks](benchmarks/cavebots/generator-line/mac-september-clocks.json)

On a fresh ten-minute September map, Ubuntu's software renderer reached **394.55 seconds** in 791.9 seconds of play. The selected miner answered all 1,972 decisions available before the cutoff. The trial never started. Neither host produced a complete September pair. The earlier August gain and the two short-map ties leave `nearby-cave-dig` selected. [Ubuntu clock](benchmarks/cavebots/generator-line/ubuntu-september-clocks.json) · [Comparison across hosts](benchmarks/cavebots/generator-line/qualification.json) · [Original game files](https://github.com/lucronn/sdcp/releases/tag/full-generator-price)

## Why the miners chose different robots

Both Cavebots players dug the same iron and had exactly the same resources. The nearby block looked different in their pictures. One player read a bonus and went three blocks north for a patrol robot. The other read the words “Contains Patrol bot” beside the iron and took the one-block trip. I replayed all **898 moves** from the two April games. [Watch the two choices](media/practice-demos/cave-purchase-opening/the-next-robot.mp4) · [Pictures and decisions](benchmarks/cavebots/first-visible-offer/opening/)

I tested early buying before and after the first confirmed purchase. On April, the player that dug the most blocks (**27**) bought the fewest buildings (**two**). On a fresh June map, the selected and opening-only players made **449 identical moves** and finished with 20 excavations and two buildings each. I kept the selected notebook. Replaying April also showed why one affordable generator went unbought on four visits. Its label missed the reader’s cutoff by two pixels. [Four April policies and the June result](benchmarks/cavebots/first-visible-offer/opening/) · [Original generator offer](benchmarks/cavebots/first-visible-offer/opening/site-pictures/visit-1240.jpg)

## Buying the same generator

At **16.0 seconds**, both Cavebots players could see a generator for sale. Both had the stone. The selected player waited three more turns. The trial checked the same offer in two pictures and pressed Q. Its stone counter dropped from eight to two at **16.4 seconds**. The selected player's payment appeared at **17.0**. Each finished this 30-second game with 11 excavations and one building. [Watch the two purchases](media/practice-demos/cave-first-offer/buying-the-generator.mp4) · [Original decision and payment frames](benchmarks/cavebots/first-visible-offer/)

On two fresh 90-second maps, Mac and Ubuntu agreed. In April the trial paid for the first generator **0.6 seconds earlier**, then ended with **21 blocks and three buildings**. The selected player finished with **25 blocks and four buildings**. In May both finished with 19 blocks and two buildings. I kept the current practice notebook. [All 12 games and release decision](benchmarks/cavebots/first-visible-offer/qualification.json) · [Dig orders after the April purchase](benchmarks/cavebots/first-visible-offer/mac-april-orders.json)

## Reading the board after a nearby dig

In this 12.5-second Cavebots clip, 23 dig checks took **31 JPEG reads** with the previous reader and **23** with the trial. Both players picked the same moves. The trial keeps board pixels when the target is within three blocks of the last confirmed excavation. Across two 90-second Mac games, the packaged player used **5.69% and 5.25% less decision CPU** than the selected notebook. A third map saved **2.44%**. [Watch the game and both read counts](media/practice-demos/cave-dig-checks/one-picture-after-a-dig.mp4) · [Moves, original crops and paired timings](benchmarks/cavebots/sampled-block-votes/dig-rows/nearby/)

On Ubuntu the same two maps used **7.06% and 7.39% less decision CPU**. Across two ten-minute games the player made **130 fewer JPEG reads** while reproducing all **5,998 moves**. The notebook qualified for the practice download. A private copy returned by Kaggle also matched all 596 decisions on the four public starters. [Mac and Ubuntu qualification](benchmarks/cavebots/sampled-block-votes/dig-rows/nearby/qualification.json) · [Four starter games](benchmarks/cavebots/sampled-block-votes/dig-rows/nearby/kaggle/starters.json)

## One picture for the purchase and the board

Buying a building in Cavebots made the player decode the same JPEG twice. Across 25 purchases it decoded the picture 25 times instead of 50. Those decisions used about **39% less CPU** on Mac. On two 90-second recordings the packaged notebook saved **3.63% and 3.69% on Ubuntu** and **2.88% and 3.05% on Mac**. It reproduced all 898 moves. The July Mac result fell short of the 3% target, so the notebook remains experimental. [Timings, game pictures and inputs](benchmarks/cavebots/sampled-block-votes/purchase/) · [Watch the board readings](media/practice-demos/cave-block-votes/reading-the-mine.mp4)

I also ran two new four-game circuits. The selected and experimental notebooks picked identical controls on **1,192 of 1,192** shared decisions. The trial played each game. The public organizer produced eight 0.0 practice rows and supplied no raw scores. [Inputs, results and seeds](benchmarks/cavebots/sampled-block-votes/purchase/fresh-starters.json) · [Experimental notebook](https://github.com/lucronn/sdcp/releases/tag/cave-purchase-rows)

## Reading the same five colors again

At 10.6 seconds in Cavebots, **308 of 336 blocks** had shown the player the same five colors before. It reused those answers and calculated the other 28. On two recorded Mac maps that saved **2.2% of complete decision CPU**. Every move and surveyed block matched. On a fresh map the two notebooks dug 14 blocks each. [Watch the live camera beside the counted blocks](media/practice-demos/cave-block-votes/reading-the-mine.mp4) · [Timings, original moves and fresh-game check](benchmarks/cavebots/sampled-block-votes/)

## Reading Game Over while the sky keeps moving

The final notebook kept the Mac gain and matched every camera frame and control on four Ubuntu courses. On the two new courses, both readers passed **13** and **16** gates in one life. On the 13-gate course the first life ended at one. The player read Game Over and earned the 13 on its second life. [All lives, inputs and game scores](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/established-actor/pictured-restart/moving-scorecard/retry-outcome/ubuntu-results.json) · [Private Kaggle copy across four public starters](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/established-actor/pictured-restart/moving-scorecard/retry-outcome/kaggle/starters.json)

On Ubuntu the two previously stuck courses went from **4 to 7** and **1 to 7** gates in one life. On the two unopened courses one pair stayed at **13** and the other went from **3 to 7**. The game drew every score. [Watch the 45-second held-out course](media/practice-demos/painted-flight/seven-after-the-retry.mp4) · [All eight live Ubuntu games](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/established-actor/pictured-restart/moving-scorecard/)

On the July 14 Mac course the previous player lost at zero. Clouds kept moving behind the Game Over sign. The new player read the two words, pressed Space at **5.40 seconds**, and passed **five gates on its next life**. Later, the game accepted a retry without leaving the sign. A fresh reading one second later earned a third start. That life scored zero. [Watch the full matched minute](media/practice-demos/painted-flight/reading-game-over.mp4) · [Original game pictures, controls and receipts](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/established-actor/pictured-restart/moving-scorecard/retry-outcome/)

## The game needed one more Space press

Both players passed eight gates. After the loss, the game sent them back to its title screen. The previous player stayed there. The revised player recognized the opening at **26.40 seconds**, pressed Space, and flew for the remaining **3.2 seconds**. The second life scored zero. On two fresh one-minute courses both players scored **4** and **1** and finished on the Game Over panel. [Watch the side-by-side](media/practice-demos/painted-flight/the-second-space-press.mp4) · [Scores, inputs and original pictures](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/established-actor/pictured-restart/)

## The bird was in the right place

The first-flap player scored **1** on the May 21 course. The ordinary tracker had already seen the bird twice before it touched a cloud. When I made the player check those sightings before switching trackers, it scored **6**. Its live rerun reproduced all 596 pictures from the earlier six-gate flight. The April 30 course still scored **10**. [Watch both May 21 flights](media/practice-demos/painted-flight/the-bird-was-in-the-right-place.mp4) · [Where the tracker saw the bird on each opening](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/established-actor/opening-readings.json)

The two courses that had genuinely mistaken a cloud for the bird still scored **10 and 3**. On each, all 149 inputs and 596 pictures matched the previous successful flight. [Mac score changes](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/established-actor/mac-results.json) · [Per-course input and picture checks](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/established-actor/continuity.json)

Ubuntu recovered the same May 21 course from **0 to 6**. The two unopened Linux courses went from **10 to 10** and **7 to 8**. Kaggle's private build reproduced every picture and input from the four public starter openings, **596 of 596**. I selected this notebook as the practice download. The June 18 game still spent the final 3.6 seconds on its title screen after a retry. [Linux comparisons and photographed ending](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/established-actor/) · [Download the selected release](https://github.com/lucronn/sdcp/releases/tag/corroborated-flight-opening)

## Which one moved when I pressed Space?

The previous contest notebook picked a cloud and scored **0**. I changed the player to check which shape actually rose when it pressed Space. It found the bird at **0.60 seconds** and passed **10 gates** on the same course. Both players received identical pictures until the revised one queued its next flap. [Watch both runs](media/practice-demos/painted-flight/which-one-moved.mp4) · [Score and first different decision](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/repair.json)

On thirteen earlier courses and one longer flight, the rebuilt notebook reproduced **2,386 of 2,386** decisions made by the selected player. On eight other games, all **1,192** actions matched. [Earlier courses and starter-game replays](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/regressions.json)

On two fresh Mac courses the scores went from **0 to 3** and **6 to 1**. In the second game the new player found the bird, then hit the lower rim of the second pipe. On Ubuntu, the known cloud failure went from **0 to 7**. All twelve Mac and Ubuntu games answered all 149 turns. [Five Mac pairs](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/results.json) · [Ubuntu pair](benchmarks/flapping-gaps/painted-course/documented-start/launch-response/linux-results.json)

## When a cloud touches the bird

I put the contest notebook on another author's Flappy Bird game. The selected player hit the first pipe and scored **0**. Measuring the bird's fall from four camera positions got it to **2**. Following its yellow body when a white cloud touched its outline got it to **5**. All three flights used the same opening, seed and clock. At **8.40 seconds** the measured players scheduled their flap **100 ms earlier**. [Watch all three flights](media/practice-demos/painted-flight/the-cloud-and-the-bird.mp4) · [Inspect the matched pictures and inputs](benchmarks/flapping-gaps/painted-course/results.json)

On two fresh courses, both notebooks stayed on the animated title screen for all 149 decisions. The organizer had already supplied the start key. I separated that opening failure from the in-flight result. [Trial conditions and source](benchmarks/flapping-gaps/painted-course/) · [Issue 291](https://github.com/lucronn/sdcp/issues/291)

I wired the documented start key into the flight controller and replayed both courses. The scores went from **0 to 4** and **0 to 10**. On a third, untouched course it started, mistook a cloud for the bird, and scored **0**. All six recordings delivered every scheduled picture and decision. [Watch the 10-gate game in real time](media/practice-demos/painted-flight/ten-gates.mp4) · [See the cloud it followed](benchmarks/flapping-gaps/painted-course/documented-start/missed-bird.png) · [Course results and eight-game control comparison](benchmarks/flapping-gaps/painted-course/documented-start/)

On Ubuntu the same April 8 course went from **0 to 8**. Both notebooks answered all 149 turns. I checked the score against the numbers the Linux game actually drew. [Ubuntu cameras and score changes](benchmarks/flapping-gaps/painted-course/documented-start/ubuntu-results.json) · [Original games and experimental notebooks](https://github.com/lucronn/sdcp/releases/tag/painted-flight-practice)

I also played out four older courses where the new controller changed a flap. Two stayed at **4**. The others fell from **4 to 2** and **4 to 3**. I kept the existing contest download. [Every score and original camera](benchmarks/flapping-gaps/painted-course/documented-start/#earlier-flight-courses)

## One more frame before the flap

SDCP measured how far a flap lifted the bird and recovered both previous upper-pipe misses. The scores went from **0 to 4** and **1 to 4**. On the second course the notebooks received the same picture at **12.60 seconds**. Waiting one extra camera frame, **50 ms**, let the revised bird clear the pipe. [Watch the same picture and both decisions](media/practice-demos/flap-clearance/one-camera-frame.mp4) · [Measurements and test conditions](benchmarks/flapping-gaps/court-and-opening/flap-window/) · [Issue 290](https://github.com/lucronn/sdcp/issues/290)

Across **13 matched courses**, the revised notebook cleared three gates in one life on **13**, up from **10**. A third run on March 11 changed only that first delayed flap in the old controller. It reached two points. The full revision reached four. [All courses and the one-flap experiment](benchmarks/flapping-gaps/court-and-opening/flap-window/) · [Original camera bundle](https://github.com/lucronn/sdcp/releases/download/measured-flap-window/flight-window-cameras.tar.gz)

Both versions also cleared **13 consecutive gates** on a fresh 90-second course in the independent game. The thirteenth point appeared at **85.85 seconds**. [Watch the full flight](media/practice-demos/flap-clearance/thirteen-gates.mp4) · [Every score change](benchmarks/flapping-gaps/court-and-opening/flap-window/endurance.json)

On Ubuntu, repeatedly checking the same stopped screen made the previous notebook miss its next decision. The selected notebook finds the letter groups once and checks each possible label against them. That decision fell from **114 ms to 41 ms** of CPU time. It delivered all 149 decisions on the timed flight and kept all 13 Mac course scores. The private Kaggle download also matched all 596 previous starter moves and pictures. [Timing and selected notebook](benchmarks/flapping-gaps/court-and-opening/flap-window/native-print/shared-reader/) · [Linux camera receipt](benchmarks/flapping-gaps/court-and-opening/flap-window/native-print/shared-reader/timed-game.json)

## Flying through pipe gaps

The previous notebook scored zero in all nine 30-second matches. SDCP cleared **at least three gates in one life on seven of nine**, including all four runs on an independently authored game. In the replay it uses 17 flaps and scores its third point at **25.85 seconds**. On the two misses, the bird clipped the upper pipe at scores of 0 and 1. [Watch the paired cameras](media/practice-demos/flapping-gaps/independent-court.mp4) · [All nine matches and source](benchmarks/flapping-gaps/court-and-opening/) · [Private Kaggle build](benchmarks/flapping-gaps/court-and-opening/kaggle/hosted.json) · [Issue 290](https://github.com/lucronn/sdcp/issues/290)

Ubuntu reproduced the three independent-game points at the same frames as Mac. The notebook returned by Kaggle matched all **596 starter pictures and decisions** from the previous version. [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/52012877872) · [Four starter checks](benchmarks/flapping-gaps/court-and-opening/kaggle/starters.json)

## Timing individual flaps

The old notebook stayed on the game-over screen. A camera-guided player restarted the bird and passed **four gates in one life**. The visible score hit 4 at **25.65 seconds**. Both used the same one-line restart repair. The first different viewport and independent game both scored zero. [Watch the paired cameras](media/practice-demos/flapping-gaps/timing-the-flap.mp4) · [Measurements and fixture change](benchmarks/flapping-gaps/) · [Issue 290](https://github.com/lucronn/sdcp/issues/290)

## The puzzle decoder takes a break

On a 90-second sliding puzzle the Mac notebook decoded **94 pictures instead of 449**. It still checked every decision. Across six paired runs, that cut total decision CPU by **54.0% on Mac** and **67.8% on Ubuntu**. [Watch the two decode counters](media/practice-demos/numbered-picture-reuse/puzzle-decodes.mp4) · [Timing samples and game results](benchmarks/numbered-tiles/unchanged-picture/)

Both notebooks solved two fresh boards in the same number of moves and the same game time on each host. The revised notebook is now the practice download. [Practice selection](benchmarks/numbered-tiles/unchanged-picture/selection.json) · [Issue 289](https://github.com/lucronn/sdcp/issues/289)

## One notebook plays Dinosaur and Fifteen

The new practice download cleared **70 cactus groups** and solved a **55-move sliding puzzle** without restarting between games. The previous download managed 44 groups and needed 57 slides on the same course and puzzle. Reversing the order reproduced both results on Mac and Ubuntu. [Watch both games in 24 seconds](media/practice-demos/runner-and-fifteen/two-games.mp4) · [Original game records and results](benchmarks/submission-output/runner-and-fifteen/)

Kaggle built the combined notebook. Its downloaded copy matched the previous release on **all 596 decisions and pictures** from the four public starter openings. [Download the notebook](https://github.com/lucronn/sdcp/releases/download/runner-and-fifteen/sdcp-contest.ipynb) · [Issue 288](https://github.com/lucronn/sdcp/issues/288)

## The runner jumps before it lands

On the same Dinosaur course, the released player waited for its feet to touch the ground. The revision saw it descending and queued the next jump **0.20 seconds earlier**. It cleared **70 cactus groups instead of 44** and ran **32.55 seconds longer**. [Watch the identical picture and the two decisions](media/practice-demos/runner-full-landing/next-jump.mp4) · [See the game’s final scores](benchmarks/dinosaur-runner/approach-timing/first-collision-huds.png)

On three unseen two-minute courses, two tied. On the third, the new player cleared **36 groups instead of 16** and lasted **42.25 seconds instead of 21.40**. All 596 actions and pictures matched the reference on the four Kaggle starter openings. [Courses, source and measurements](benchmarks/dinosaur-runner/approach-timing/) · [Issue 287](https://github.com/lucronn/sdcp/issues/287)

## A shorter puzzle route after a second look

On three 4×4 puzzles, checking the route again after confirmed moves cut **210 slides to 200**. The new player solved both previously unseen boards sooner. Across all three, it saved **4.0 seconds** on each host, taking **81.2 seconds on Mac** and **80.6 seconds on Ubuntu**. [Watch the two original cameras](media/practice-demos/fifteen-confirmed-route/checking-again.mp4) · [Per-board results and source](benchmarks/numbered-tiles/keyboard-shortcuts/confirmed-route/) · [Issue 286](https://github.com/lucronn/sdcp/issues/286)

Kaggle built the candidate in a private save. The downloaded copy reproduced **596/596 pictures and decisions** across the four starter games. [Hosted notebook and game records](benchmarks/numbered-tiles/keyboard-shortcuts/confirmed-route/kaggle/replay.json)

## The Kaggle notebook plays the full starter schedule

The notebook downloaded from Kaggle played **40 minutes across four starter games**. It delivered **11,996 decisions** and missed zero decision intervals. The first 596 pictures and controls matched the earlier opening trials. The official Kaggle client also prepared a version-specific submission in a dry run. [Per-game results and verification](benchmarks/submission-output/first-ranked-entry/) · [Issue 285](https://github.com/lucronn/sdcp/issues/285)

## Start a fresh conversation on the live VM

The desktop admin now has a **Reset context** button beside **Stop**. It stops an active task and clears the chat. In a two-tab Chrome test, both tabs cleared, the history stayed empty after reload, and the next request reached the test runner with **zero previous turns**. The same VM session stayed online during rollout. [Verification results](benchmarks/desktop-agent-context/reset.json) · [Issue #284](https://github.com/lucronn/sdcp/issues/284)

## The puzzle notebook fits on Kaggle

Kaggle accepted a **996,613-byte** notebook after rejecting the **1,054,269-byte** upload. It built all seven native helpers. The copy downloaded from Kaggle matched the previous player on all **596 decisions and game pictures** across four starter games. [Watch the qualified puzzle player](media/practice-demos/fifteen-native-linux/two-unseen-boards.mp4) · [Measurements and reproduction](benchmarks/submission-output/kaggle-save/packed-native/) · [Issue 283](https://github.com/lucronn/sdcp/issues/283)

## Two unseen sliding puzzles on Linux

On board 368159, both players used **54 slides in 21.8 seconds**. On board 847321, the new player used **51 slides in 20.6 seconds**, down from **63 slides in 25.4 seconds**. [Watch the paired Linux games](media/practice-demos/fifteen-native-linux/two-unseen-boards.mp4)

The Linux control reproduced the earlier **63 versus 43 slides**, finishing in 25.4 and 17.4 seconds. The candidate passed the Linux game checks. The current download uses the [same player in the Kaggle-qualified package](benchmarks/submission-output/kaggle-save/packed-native/). [Measurements and reproduction](benchmarks/numbered-tiles/keyboard-shortcuts/native-route-pilot/linux/) · [Issue 282](https://github.com/lucronn/sdcp/issues/282)

## A faster search for a sliding puzzle

The selected player took **63 slides and 25.6 seconds** on the known board. The candidate finished in **43 slides and 17.6 seconds**. [Watch both games](media/practice-demos/fifteen-native-route/known-board.mp4)

On the previously unmeasured board, both players used **72 slides in 29.2 seconds**. The scorer checked all 1,796 camera frames and 448 input receipts in each of the four games. [Scores and reproduction](benchmarks/numbered-tiles/keyboard-shortcuts/native-route-pilot/) · [Issue 281](https://github.com/lucronn/sdcp/issues/281)

## Kaggle’s saved player on a new sliding puzzle

On a new 4×4 puzzle, both the previous release and the notebook downloaded from Kaggle finished in **50 slides and 20.2 s**. The new board could be solved in **48 slides**. Both players pressed Down first. From there, **49 more slides** were necessary, and that is exactly what both used. [Watch the two games](media/practice-demos/kaggle-column-route/saved-on-a-new-board.mp4)

On the earlier 71-move puzzle, the Kaggle copy and the selected release both finished in **63 moves and 25.4 s**. They matched **449/449 decisions**, **1,796/1,796 pictures** and **448/448** input acknowledgments on the same game frames. The returned player reproduced **1,347/1,347** original decisions on the three earlier Linux puzzles. [Code and measurements](benchmarks/numbered-tiles/keyboard-shortcuts/column-first/kaggle/) · [Issue 280](https://github.com/lucronn/sdcp/issues/280)

## A second route through the same sliding puzzle

On the original Mac puzzle, the previous player used **97 moves in 39.2 s**. The new player finished in **85 moves and 34.4 s**. At 7.0 seconds the candidate checked the same pictured board with the left column first. Its remaining plan went from 82 arrows to 68. [Watch the actual game](media/practice-demos/fifteen-column-route/two-routes.mp4)

Both players solved the first unseen Ubuntu board in **58 moves**. On the second, the new player used **63 moves instead of 71** and finished **3.2 seconds sooner**. I selected the new notebook for contest practice. [Measurements and source](benchmarks/numbered-tiles/keyboard-shortcuts/column-first/) · [Issue 279](https://github.com/lucronn/sdcp/issues/279)

## Which OpenAI model returns a usable desktop decision fastest?

On the VPS, GPT‑6.2 Sol Ultrafast returned the correct crop coordinates in **690 ms** at the median. The previous GPT‑6.1 Terra Fast profile took **1,008 ms**. Both were correct on **24/24 timed turns**, half using structured screen data and half using a small image. I switched the VPS to Sol. The Mac console now uses GPT‑5.6 Terra Fast. In four paired reads it took **2.79 s** at the median, down from **5.75 s** for Sol Fast. [Timings and deployment checks](benchmarks/desktop-demos/openai-model-latency/) · [Issue 278](https://github.com/lucronn/sdcp/issues/278)

## The puzzle notebook Kaggle returned

I downloaded the private version Kaggle saved and gave it the same sliding puzzle as the selected release. Both notebooks solved the fresh Linux puzzle in **39.0 seconds with the same 97 moves**. Each received its second camera update at frame 8. [Watch both games](media/practice-demos/kaggle-fifteen-openings/saved-second-turn.mp4)

The saved player reproduced **1,796 of 1,796 decisions** on the four original Linux recordings. On the four public starter games, the Mac run matched **596/596 controls**, **596/596 pictures** and **591/592** input acknowledgments on the same frame. One Cavebots click landed one frame later (50 ms). All fresh-game checks passed. [Measurement and code](benchmarks/numbered-tiles/keyboard-shortcuts/prepared/kaggle/) · [Issue 277](https://github.com/lucronn/sdcp/issues/277)

## The racer reads boxes from an earlier picture

On the ten-minute road, my racer opened **2,853** earlier pictures to locate orange obstacles. It used to build a color image and split it into channels each time. Now it reads the boxes directly from the decoder’s pixels. The JPEG still gets decoded. [Watch the reader work](media/practice-demos/racing-earlier-landmarks/read-the-boxes.mp4)

Across two recorded roads all **11,058 obstacle boxes** and **4,198 steering decisions** matched. On the ten-minute replay, the trial used **8.4% less decision CPU on Mac** and **26.2% more on Ubuntu**. In a separate two-minute Linux game the scores were **670 and 670**. I kept the previous notebook selected for contest practice. [Measurements and source](benchmarks/racing-health/earlier-camera-landmarks/) · [Notebook and original races](https://github.com/lucronn/sdcp/releases/tag/racing-earlier-landmarks) · [Issue 276](https://github.com/lucronn/sdcp/issues/276)

In two separate processes pinned to the same Linux CPU, the timing difference changed direction across repeats. Switching just the earlier-picture reader inside one Linux process used **22.3% less CPU in that reader** and **8.3% less for whole decisions**, using the median percentage change across four sweeps. The trial used less complete-decision CPU in 4 of 4. [Read the two follow-ups](benchmarks/racing-health/earlier-camera-landmarks/#following-up-on-the-linux-variation)

## Inside the turn

I gave SDCP and GPT-6.3 Astra the same road and a minute to drive it. Watch each live road beside what the driver actually saw. At 1:05, four frames of SDCP steering fit into one fifth of a second. At 1:13, Astra’s screenshot and the road have visibly parted company. [Watch Inside the turn](media/practice-demos/astra-ultra-fast-duel/inside-the-turn.mp4)

Best verified scores were **350 for SDCP and 46 for Astra**. SDCP’s local policy returned a command in a median **1.83 ms**. Astra, running Ultra with Fast service, took **1.94 s**. Its last call took 177 seconds and missed the finish. This was one course and one run per driver. [Public captions and tool calls](benchmarks/racing-health/astra-ultra-fast-duel/transcript.md) · [Measurements and original cameras](benchmarks/racing-health/astra-ultra-fast-duel/) · [Issue 275](https://github.com/lucronn/sdcp/issues/275)

## Watching the road speed up

I taught the racer to recheck two earlier pictures when the road speed changes. In the replay, the old driver misses the orange block’s future position by 18 pixels. The new driver puts the box right over it. [Watch the two forecasts and the race](media/practice-demos/racing-scroll-between-turns/before-the-turn.mp4)

On the four new roads, I could check 15 individual block predictions where the drivers disagreed by tracking each for 12 frames. The average miss fell from **10.03 pixels to 0.10**. The trial won 1 road, tied 1 and lost 2. On Road B it turned one frame earlier and lost three points. I kept the previous contest notebook selected. [Scores and original runs](benchmarks/racing-health/scroll-between-turns/) · [Trial notebook](https://github.com/lucronn/sdcp/releases/tag/racing-scroll-between-turns) · [Issue 274](https://github.com/lucronn/sdcp/issues/274)

## How the racer uses its last second

With 1.2 seconds left, my racer was still steering for things it would never reach. I taught it to count the frames left on the clock. On the Mac it stayed on the scoring stripe. The final screens show **107 points before and 110 after**. The automatic reader could confirm 109. [Watch the two cars](media/practice-demos/racing-finish-line/last-second.mp4)

Both cars scored **3,530** on the ten-minute unmodified course and tied on all four fresh roads. I kept the Fifteen notebook selected for contest practice. On the fresh roads, 595 of 600 off-stripe frames happened earlier in the race. [Measurements and original games](benchmarks/racing-health/finish-line/) · [Trial notebook](https://github.com/lucronn/sdcp/releases/tag/racing-finish-line) · [Issue 273](https://github.com/lucronn/sdcp/issues/273)

## Making the second turn of Fifteen

Across four paired Linux games, the median time to return the first arrow fell from **171 ms to 96 ms**. I moved the digit templates and a table of puzzle distances to startup. The new player received the second turn in **4 of 4** games. [Watch the two Linux players](media/practice-demos/fifteen-prepared-opening/second-turn.mp4)

The previous player missed the second turn in every Linux game. The new player received all 449 turns each time and solved each board 0.2 seconds sooner, using exactly the same moves. I selected this notebook for contest practice. [Measurements and original games](benchmarks/numbered-tiles/keyboard-shortcuts/prepared/) · [Notebook and source](https://github.com/lucronn/sdcp/releases/tag/fifteen-prepared-opening) · [Issue 272](https://github.com/lucronn/sdcp/issues/272)

## Finding a shorter finish mid-puzzle

At 2.6 seconds, both players had made six moves on the same sliding puzzle. The trial checked its route again and found a 74-move finish where it had been planning 112. At 3 seconds the selected player pressed Right and the trial pressed Up, on exactly the same picture. The trial finished in **32.4 seconds and 80 moves**. The selected player took **47.6 seconds and 118 moves**. [Watch the two players](media/practice-demos/fifteen-keyboard-route/shorter-finish.mp4)

The two fresh Ubuntu shuffles took **170 moves instead of 200** and **68.6 seconds instead of 80.6**. On one board, both players missed the second turn. Its four pictures arrived on the next turn. My test required a reply on every turn, so I kept the current contest notebook. [Originals and measurements](benchmarks/numbered-tiles/keyboard-shortcuts/) · [Experimental notebook](https://github.com/lucronn/sdcp/releases/tag/fifteen-keyboard-route) · [Issue 272](https://github.com/lucronn/sdcp/issues/272)

## Where the ship goes before a new key takes effect

At 25 seconds, both pilots saw the same green ship. The current pilot missed its next position by **10 pixels**. I let the trial read the direction the game was already holding. It missed by **0.7 pixels** and reached the second shield **2.65 seconds sooner**. [Watch the two estimates and the pickups](media/practice-demos/flight-shield-approach/held-keys.mp4)

On two fresh Asteroid Capitalist courses, the trial collected **four shields instead of three** and lost **seven ships instead of thirteen**. It earned **$3,190**. The current pilot earned **$3,200**. Shields are nice. The contest pays in dollars. I kept the current notebook. [All three pairs and original camera files](benchmarks/flight-shield-centers/approach/) · [Download the trial](https://github.com/lucronn/sdcp/releases/tag/flight-shield-approach) · [Issue 271](https://github.com/lucronn/sdcp/issues/271)

## Solving a sliding puzzle with one more row

I gave both notebooks the same sliding puzzle with an extra row. The current notebook waited 40 seconds. The trial read the rows and columns separately and solved it in **17.6 seconds and 43 moves**. Turn the board sideways and change which way the arrows work, and it finished in **15.6 seconds and 38 moves**. [Watch both players](media/practice-demos/rectangular-fifteen/one-more-row.mp4)

Linux repeated both wins in **17.4 and 15.4 seconds**. Both players still made the same 596 decisions on recordings of the four Kaggle starter games. These are public practice results. [Measurements and original pictures](benchmarks/numbered-tiles/rectangular-boards/) · [Download the trial](https://github.com/lucronn/sdcp/releases/tag/rectangular-fifteen-practice) · [Issue 270](https://github.com/lucronn/sdcp/issues/270)

## Playing with the image reader Kaggle built

Kaggle saved the selected notebook and built its six libraries. I took those files to a fresh Ubuntu machine and replayed the same 200-second maze. The player made **999 of 999 matching moves**. At 43.8 seconds it checked one square in the original picture and found the stairs. All **94 square images** matched the originals byte for byte. The player read the full-resolution picture **58 times**. [Watch the original stairs decision](media/practice-demos/maze-camera-resolution/one-square.mp4) · [Linux measurement](benchmarks/maze-reserves/visible-charge/last-point/reduced-camera/kaggle/linux.json)

I also ran the notebook Kaggle returned through all four public games on Mac. All **596 pictures and moves** matched the selected release. The organizer received and executed all **592 acknowledged moves** on the same frames. Kaggle’s private save produced the usual placeholder. [Four-game comparison](benchmarks/maze-reserves/visible-charge/last-point/reduced-camera/kaggle/mac-stock.json) · [Reproduce both tests](benchmarks/maze-reserves/visible-charge/last-point/reduced-camera/kaggle/) · [Native replay](https://github.com/lucronn/sdcp/actions/runs/51958834472) · [Issue 269](https://github.com/lucronn/sdcp/issues/269)

## Recognizing a maze after the wall appears

A yellow animation covered one wall in the first picture of floor 4. Six tenths of a second later, the brick was visible. On the next visit, the selected notebook treated it as a different room. The trial recognized the room, turned up, and collected two nutrients the selected player missed. [Watch the two actual turns](media/practice-demos/maze-uncovered-wall/remember-the-wall.mp4)

The trial reached **32 points at 90.8 seconds**. The selected player reached 32 at **179.8 seconds**. Both topped out at 32 on floor 4 over the four-minute Ubuntu game, so I kept the current notebook. All **2,398 decisions** replayed from their original camera pictures. [Scores and download commands](benchmarks/maze-reserves/uncovered-wall/) · [Native game](https://github.com/lucronn/sdcp/actions/runs/51955677734) · [Issue 268](https://github.com/lucronn/sdcp/issues/268)

## Two complete replays in less space

The second player’s 38.7 MB recording took **4.3 MB** to store alongside the first. Both complete Mac cameras and their index took **47.2 MB**, down from **81.5 MB**. The downloaded difference reconstructed the original recording byte for byte. [Watch the two players and the restored picture](media/practice-demos/paired-camera-storage/two-replays.mp4)

On two independent four-minute Ubuntu comparisons, the camera archives shrank from **436.5 MB to 288.2 MB**. The trial files took 0.73 and 1.16 seconds to rebuild after download. All four comparisons reproduced **7,792 decisions** and the original scores. The ordinary packer and the four published pair downloads now use the smaller format. [Measurements and download commands](benchmarks/maze-flower-approach/shared-arrow/ten-minutes/seek/paired/) · [Ubuntu comparisons](https://github.com/lucronn/sdcp/actions/runs/51953548250) · [Issue 267](https://github.com/lucronn/sdcp/issues/267)

## What one more pickup cost

At 78.2 seconds both players were beside the stairs with 31 charge. The selected player went down. The trial went left after a flower. It reached the flower’s old square four moves later. The counter finally went up at 83.4 seconds. The detour brought one more nutrient onto floor 4 and left the trial with **25 charge**, down from **30**. [Watch the chase and the actual counters](media/practice-demos/maze-short-crossing/one-more-pickup.mp4)

The 100-second Mac score went from **24 to 36**. Over four minutes on Ubuntu the best score rose from **32 to 36**. Both players stopped on floor 4. The diagnostic required an extra pickup and more charge at the crossing, plus floor 5 and more than 32 points on Ubuntu. I kept the selected notebook and left the three qualification boards unopened. [First-game scores and release criteria](benchmarks/maze-reserves/short-crossing/) · [Native run](https://github.com/lucronn/sdcp/actions/runs/51951976113) · [Issue 266](https://github.com/lucronn/sdcp/issues/266)

## One different step in the maze

At 94.2 seconds the old maze player turned back onto the empty square it had just left. The trial turned down and reached the next floor **10.6 seconds sooner**. It reached floor 27 seven seconds earlier and had time to collect three nutrients there. On the 200-second Mac clock the score rose from **972 to 1,026**. [Watch both turns and the original score displays](media/practice-demos/maze-repeated-walk/one-different-step.mp4)

On November 13 the four-minute score rose from **1,392 to 1,519**. The previously unopened boards finished at **1,824 → 1,888** and **32 → 32**. The four-minute peak fell from **1,320 to 1,302** on November 18. The trial reached floor 31 with 42 nutrients. The selected player reached floor 30 with 44. I kept the one-square notebook as the contest download. [Five paired comparisons](benchmarks/maze-reserves/repeated-walk/) · [Native games](https://github.com/lucronn/sdcp/actions/runs/51947864094) · [Issue 265](https://github.com/lucronn/sdcp/issues/265)

## Reading one square of the maze

At 43.8 seconds the smaller camera mistook the stairs for a wall. The player checked one square in the original picture and found the stairs. Full-size reads fell from **783 to 58** in the 999-turn recording. [Watch that turn](media/practice-demos/maze-camera-resolution/one-square.mp4)

The player used **13.1% less decision CPU on Mac and 15.0% less on Ubuntu**. Both hosts matched every move, board and counter on two held-out recordings. The 95th-percentile decision took longer on the November 16 recording on both hosts. [Every timing, including the two slower designs](benchmarks/maze-reserves/visible-charge/last-point/reduced-camera/) · [Issue 264](https://github.com/lucronn/sdcp/issues/264)

On a fresh 200-second maze both notebooks scored **972** on both hosts. All 999 pictures and moves matched. Median live reply time fell from **6.96 to 6.15 ms** on Mac and **13.04 to 10.91 ms** on Ubuntu. The one-square reader is now the selected contest download. [Original live cameras](https://github.com/lucronn/sdcp/releases/tag/maze-camera-one-square) · [Native game and stock circuit](https://github.com/lucronn/sdcp/actions/runs/51944379778)

## Playing the version Kaggle saved

I downloaded the version Kaggle saved and played the same games again. All **3,390 moves and pictures matched** across Mac and Ubuntu. With one charge left, the player took the battery at 192 seconds. It reached **192 points** in the 200-second maze and **408** in the four-minute run. [Watch the original release make that turn](media/practice-demos/maze-last-point-pickup/last-charge.mp4)

Some Ubuntu inputs landed on a different game frame. The published records reproduce both recordings byte for byte and avoid **214.9 MB** of duplicate footage. These are organizer practice scores. [Game counter, timing differences and reproduction commands](benchmarks/maze-reserves/visible-charge/last-point/kaggle/) · [Native runs](https://github.com/lucronn/sdcp/actions/runs/51939974206) · [Issue 263](https://github.com/lucronn/sdcp/issues/263)

## Jumping to one contest picture

I asked for the picture at 3:36 in a four-minute maze replay. On the Mac it took **277 → 48 ms**. On Ubuntu it took **613 → 57 ms**. The recording also shrank from **133.8 MB to 126.8 MB**. Both formats returned the same original JPEG. [Watch the lookup](media/practice-demos/contest-camera-seek/one-picture.mp4)

The ordinary contest practice recorder now writes this format. The old reader recovered all 2,697 pictures from three repacked games. [All six comparisons and raw times](benchmarks/maze-flower-approach/shared-arrow/ten-minutes/seek/) · [Download a real recording and try frame 596](https://github.com/lucronn/sdcp/releases/tag/contest-camera-seek) · [Issue 262](https://github.com/lucronn/sdcp/issues/262)

## Saving the last charge

I kept the battery rule for one charge left and tested it against the contest download. Over four minutes it scored **408** on the board where the old player scored **154**. Both scored **1,392** on November 13. The two fresh boards tied at **468** and **910**. [Watch the same turn and all four scores](media/practice-demos/maze-last-point-pickup/last-charge.mp4)

The last-charge rule passed every threshold and is now the selected contest notebook. The ordinary practice command reproduced all 999 pictures and moves from the 192-point Mac game. [All four native clocks and selection criteria](benchmarks/maze-reserves/visible-charge/last-point/) · [Notebook and original cameras](https://github.com/lucronn/sdcp/releases/tag/maze-last-point-pickup) · [Issue 261](https://github.com/lucronn/sdcp/issues/261)

## Taking the battery one square away

My maze player walked past a battery twice. The revised player took the first one and its charge went **from 10 to 15**. To replay the second mistake I switched on only the last-charge rule. After 957 matching moves, it turned right with one charge left, picked up the battery, and made it to floor 12. [Watch both pickups](media/practice-demos/maze-visible-charge/two-batteries.mp4)

The previous player finished the matched 200-second game at **154 points**. The last-charge rule scored **192**. All 958 pictures through the different arrow matched byte for byte. [See both landings and scores](benchmarks/maze-reserves/visible-charge/short-pair.json)

The organizer acknowledged each arrow. The charge increase appeared 0.4 seconds later in both games. All 499 and 999 decisions replayed from the original Mac pictures. [Camera, notebook and receipts](benchmarks/maze-reserves/visible-charge/) · [Paired Ubuntu runs](https://github.com/lucronn/sdcp/actions/runs/51931541771) · [Issue 260](https://github.com/lucronn/sdcp/issues/260)

In the four-minute Ubuntu comparison the broader rule took the November 12 score from **154 to 352**. On another board it took a battery with 19 charge and the score fell **from 1,392 to 120**. The fresh boards tied at **1,215** and **110**. I’m testing the one-charge rule against the contest download. [Watch the four-minute runs and the loss](media/practice-demos/maze-visible-charge/four-mazes.mp4) · [All five scores](benchmarks/maze-reserves/visible-charge/results.json) · [Follow-up qualification](https://github.com/lucronn/sdcp/issues/261)

## Remembering an empty staircase

My maze player made it upstairs on its last battery point. The nearest charger was nine steps away. On the next attempt the revised player arrived with nine points left. The selected notebook arrived empty again. Their best scores over four minutes were **42 and 72**. [Watch the two notebooks](media/practice-demos/maze-last-charge-crossing/last-battery.mp4)

Both players made the same first 617 decisions. At 123.6 seconds they saw the same picture and chose different arrows. The two fresh mazes finished tied at **154 and 1,392**. All 1,199 pictures and inputs matched on each board. The first November runs stopped early, so I kept them and repeated both pairs with a longer organizer wall allowance. [Game pictures, memory and score records](benchmarks/maze-reserves/last-charge-crossing/) · [Trial notebook](https://github.com/lucronn/sdcp/releases/tag/maze-last-charge-crossing) · [Issue 259](https://github.com/lucronn/sdcp/issues/259)

## When the hexagon can turn again

My Hextris player used to wait 0.6 seconds between two turns. Now it can see when the first turn has landed and send the next arrow after 0.4. At the first opportunity on each of four practice boards, the second turn finished on screen **0.2 seconds sooner**. On the board I developed it on, the old player reached Game Over at **151**. The trial was still playing at **1,501**. [Watch both notebooks](media/practice-demos/hextris-confirmed-rotation/turning-sooner.mp4)

I tried three new boards. March went from **1,998 to 2,454**. January and February tied, right down to the last pixel. I set the bar at two fresh wins before playing, so this version stays experimental. [Scores and original pictures](benchmarks/rotating-hexagon/confirmed-rotation/) · [Trial notebook](https://github.com/lucronn/sdcp/releases/tag/hextris-confirmed-rotation) · [Issue 258](https://github.com/lucronn/sdcp/issues/258)

## When the maze player turns back

My maze player took one step toward a flower and was still three squares away. The old version tried again. The revised version turned back. It reached floor 15 **0.8 seconds sooner**, with two more battery points and the same 25 nutrients. [Watch both players](media/practice-demos/maze-missed-approach/turning-back.mp4)

That saved two moves and earned exactly zero extra points. The three practice boards finished tied at **390, 300 and 418**. All six games ran the full two minutes. I also gave the players a 14-second clock with a flower they could catch. Both collected it at 10.6 seconds and made it upstairs at 12.6. [Watch that chase](media/practice-demos/maze-missed-approach/turning-back.mp4#t=15.6) · [See the original pictures and scores](benchmarks/maze-flower-approach/shared-arrow/pictured-landings/missed-approach/) · [Issue 257](https://github.com/lucronn/sdcp/issues/257)

## The maze player on native Ubuntu

On the first Ubuntu maze, the revised notebook reached the exact same 42-point picture **0.8 seconds sooner**. Both scored **390** on the new board. Selecting the trial required one win, so I kept the Fifteen notebook as the default. [Watch both clocks](media/practice-demos/maze-native-qualification/ubuntu-maze.mp4)

The revised player entered floor 14 **1.2 seconds ahead**. One step from the exit, it went left twice and right twice. It came back with the same 25 nutrients and four fewer battery points. The selected player went straight out. [Watch the four moves](media/practice-demos/maze-native-qualification/ubuntu-maze.mp4#t=36.2) · [Scores, inputs and original cameras](benchmarks/maze-flower-approach/shared-arrow/pictured-landings/qualification/) · [Issue 256](https://github.com/lucronn/sdcp/issues/256)

## Confirming a maze move through an overlay

My maze player paused when a pickup message covered a tile across the room. The player had already moved. I changed it to check the landing square and counters before waiting. In two live examples, the same next picture arrived in **0.4 seconds instead of 0.6**. On that two-minute clock the revised player reached floor 17 and scored **357**. The previous release finished on floor 16 with **336**. [Watch the original pictures side by side](media/practice-demos/maze-pictured-landings/landing.mp4)

On the held-out board, the old player stepped toward a flower it had already collected. The revised player read the higher count and turned away. The pictured peak rose from **35 to 42**. Both notebooks answered every turn in all four games. [Scores, receipts and source](benchmarks/maze-flower-approach/shared-arrow/pictured-landings/) · [Experimental notebook](https://github.com/lucronn/sdcp/releases/tag/maze-pictured-landings) · [Issue 255](https://github.com/lucronn/sdcp/issues/255)

## Ten minutes on the October maze

My maze trial beat the selected notebook **850 to 825** over ten minutes on the board where it had won the short game. Both reached floor 25. The trial picked up one more nutrient there. The selected player reached 825 six seconds sooner and had the stronger third attempt. [Watch both runs in 29 seconds](media/practice-demos/maze-full-clock-october/ten-minutes.mp4)

Each notebook answered all 2,999 turns. The recorder kept every original decision picture in **546 MB**, down from **2.77 GB** of JPEGs. The pictures also explain two extra waits. Both moves landed correctly, but a pickup message and a fading marker changed what the player saw elsewhere in the room. [Scores, pictures and source](benchmarks/maze-flower-approach/shared-arrow/ten-minutes/) · [Issue 254](https://github.com/lucronn/sdcp/issues/254)

## An earlier step toward a moving flower

My maze player used to wait for a moving flower to pick a square. In the July replay, it could end up in five places. Every shortest route started with the same arrow. The trial sent it one decision earlier and reached the same square **0.2 seconds sooner**. [Watch both notebooks](media/practice-demos/shared-maze-arrow/shared-arrow.mp4)

On a fresh 45-second maze, that head start was enough for one more flower on floor seven. The score went from **70 to 77**. On the other fresh maze, both reached **104**, and the trial got there **1.2 seconds sooner**. July finished tied at 20. Across six runs the notebooks answered all 1,194 turns. These were local practice scores. [Original pictures and all three comparisons](benchmarks/maze-flower-approach/shared-arrow/) · [Experimental notebook](https://github.com/lucronn/sdcp/releases/tag/shared-maze-arrow) · [Issue 253](https://github.com/lucronn/sdcp/issues/253)

## Four games on one puzzle player

I started two games with the same numbered board and the same keyboard instructions. In the second game, every arrow moved the empty square the other way. The running notebook solved them in **10.4 and 10.8 seconds**. The previous download never moved a tile in either game. [Watch the four games](media/practice-demos/fifteen-control-changes/four-games.mp4)

Game three switched to clicks on a 4×4 board. The trial made 44 clicks, including 23 that moved more than one tile. The previous download sent 75 clicks during the same 30-second clock. The Fifteen notebook is the selected download. [Recorded results and qualification](benchmarks/numbered-tiles/line-clicks/qualification/)

## Fifteen in fewer clicks

My previous player finished this sliding puzzle in **116 clicks and 46.8 seconds**. The new one finished the same shuffle in **44 clicks and 18.0 seconds**. Fifteen lets one click slide a whole row or column. Just combining straight runs in the old route would still take 94 clicks. After the fourth click, the player read the new board and found a 40-click finish. [Watch both notebooks](media/practice-demos/numbered-line-clicks/whole-row.mp4)

The original 40-second run ended before the previous notebook finished the fresh 4×4. I gave both players 80 seconds on that same board for the full comparison in the film. Both reproduced their original click sequences up to the first game's cutoff. On Ubuntu the trial solved all three registered boards in 19.2, 6.2 and 18.0 seconds. [Original games, route comparison and tests](benchmarks/numbered-tiles/line-clicks/) · [Experimental notebook](https://github.com/lucronn/sdcp/releases/tag/whole-line-fifteen)

## Which way does the empty square move?

I gave both notebooks the same keyboard instructions. The previous download made **zero moves in four games**. The new one solved **all four**. On the 4×4 puzzle, its first Up press moved the empty square down in one game and up in the other. It read the result and used that setting for the rest of the game. [Watch the two settings](media/practice-demos/tile-arrow-direction/opposite-arrows.mp4)

The 3×3 games took **10.4 and 10.8 seconds**. The 4×4 games took **24.8 and 24.0 seconds**. In the mouse control both notebooks solved the puzzle in 10.8 seconds and issued the same 149 actions. Three camera pictures differed by 41–44 pixels each. That missed my exact-picture check, so this is an experimental download. [Game records](benchmarks/numbered-tiles/arrow-direction/) · [Trial notebook and original cameras](https://github.com/lucronn/sdcp/releases/tag/numbered-tile-arrow-direction)

## When Snake’s controls change between games

Each notebook stayed running for three 30-second games. Both collected **9 apples** using arrows. I switched to letter keys for game two and reassigned all four in game three. The previous download collected **zero apples in both**. The new download collected **12, then 8**. [Watch both downloads](media/practice-demos/snake-episode-key-selection/keys-between-games.mp4)

On the first letter layout, the game accepted **N** at 2.05 seconds and the snake turned down at 2.40. On the second, it accepted **V** at 2.05 seconds and turned down at 2.40. On the four public games, all 596 decisions and their pictures matched the previous release on both Mac and Ubuntu. Kaggle completed a private offline CPU save. On native Ubuntu, the returned notebook also matched all 6,418 previous replies on each of two 32-episode practice orders. [Measurements and original game records](benchmarks/growing-trail/selected-rows/qualification/) · [Selected notebook](https://github.com/lucronn/sdcp/releases/download/snake-selected-camera-rows/sdcp-contest.ipynb)

## Snake reads 28 rows

My Snake player used to build an 800 × 600 RGB image to check 625 squares and four points on the border. Now it locates the board once and asks the JPEG decoder for 28 rows on each changed picture. The RGB data returned to the reader fell from **1.44 MB to 67.2 kB** on the wide board. The organizer still sends the same JPEG. [Watch both readers on the same game](media/practice-demos/snake-selected-camera-rows/seeing-the-grid.mp4)

Across two ten-minute recordings on Mac and Ubuntu, the complete player used **38.0–50.5% less decision CPU** and matched all **5,998 decisions** on each host. Every one of the **3,772,742 sampled colors** matched the previous full reader on each host. On a new food sequence, both notebooks collected **7 apples in 30 seconds** under each of two keyboard layouts. All **149 decisions and 596 camera frames** matched within each pair. [Timings, original pictures and source](benchmarks/growing-trail/selected-rows/) · [Experimental notebook](https://github.com/lucronn/sdcp/releases/tag/snake-selected-camera-rows)

## One Snake turn, two searches

At 5.4 seconds both Snake players wanted to turn down. My earlier player took 462 squares off its search queue. The new one started at the food and searched 17 distance layers covering 476 squares in total. [Watch the turn](media/practice-demos/snake-route-layers/same-turn.mp4)

Across two ten-minute recordings on Mac and Ubuntu, route search was **6.4–6.8× faster**. Reading the pictures and choosing the controls together used **5.7–7.7% less CPU**. Both players made the same **5,998 decisions** on the two recordings on each host. On a new food sequence, both notebooks collected **10 apples in 30 seconds** under each keyboard layout. On ordinary arrows and on the reassigned letters, the two versions matched all **149 replies and 596 camera frames** per game. [Timings and original games](benchmarks/growing-trail/route-layers/) · [Experimental notebook](https://github.com/lucronn/sdcp/releases/tag/snake-route-layers)

## The same Snake turn on different keys

I gave Snake the same four letters twice and changed what they meant. In one game, J turned the snake down. In the other it took K. My previous contest download collected **no apples** under either layout. The new player collected **eight on one food sequence and nine on another**, matching the ordinary-arrow route in every camera frame on Mac and Ubuntu. [Watch the three runs together](media/practice-demos/documented-snake-turns/turning-keys.mp4) · [Food counts and original games](benchmarks/growing-trail/documented-turns/)

One instruction said the arrows moved the camera. My first revision sent **13 movement commands** anyway. I fixed a fallback to generic movement. The corrected notebook sent **zero** in the same 12-second game and collected nine apples in a fresh game that actually assigned it the keys. [Original and corrected replies](benchmarks/growing-trail/documented-turns/scope/) · [Experimental notebook](https://github.com/lucronn/sdcp/releases/tag/scoped-snake-turns) · [Issue 246](https://github.com/lucronn/sdcp/issues/246)

## Three control schemes on one contest player

I played one warehouse three times without restarting the contest player. Every game opened on the same picture with the same instructions. In the first, pressing Up moved the character up. In the second, it took Down to get there. In the third, only left and right were reversed. Both notebooks solved all three. The new one took **75 arrow presses**, down from **78**, and **15.6 seconds** of total game time, down from **16.2**. Both answered all 222 turns. [Watch the three games on the same clock](media/practice-demos/prepared-contest-selection/three-control-schemes.mp4) · [Results for each control scheme](benchmarks/crate-pushing/walking-cost/alternate-pushes/startup/qualification/changed-controls.json)

I selected the notebook that prepares its rules before the first picture and counts the walking needed between pushes. It kept all 596 decisions and pictures on the four standard games on each of Mac and Ubuntu. The private Kaggle save also passed both 32-episode replay orders on native Ubuntu. [Qualification and download](benchmarks/crate-pushing/walking-cost/alternate-pushes/startup/qualification/) · [Issue 245](https://github.com/lucronn/sdcp/issues/245)

## Catching the second turn

My contest player used to load its rule reader after the clock started. I moved that work into startup. Across six Ubuntu warehouse games the old player missed three turns. The revision answered **894 of 894** and won all six with the same keys. On the two boards its median first reply fell from **113 to 15 milliseconds** and **107 to 31 milliseconds**. Startup took about 84 milliseconds more CPU. [Watch the missed turn and the recovery](media/practice-demos/prepared-game-rules/first-reply.mp4) · [Every timing and original camera](benchmarks/crate-pushing/walking-cost/alternate-pushes/startup/)

On a separate warehouse both players finished in 6.4 seconds with 31 presses. Their pictures and routes diverged at the fourth keypress. On the four standard games all 596 inputs and decision pictures matched the selected practice download on both Ubuntu and Mac. [Standard games and notebook save checks](benchmarks/crate-pushing/walking-cost/alternate-pushes/startup/ubuntu-stock.json) · [Issue 244](https://github.com/lucronn/sdcp/issues/244)

I replayed 32 episodes in both orders. Every one of the 12,836 decisions matched the same planner before its startup change. On the original warehouse, the planner won in **23 presses**, one fewer than the selected contest download. [All decisions and both live results](benchmarks/crate-pushing/walking-cost/alternate-pushes/startup/compatibility.json)

## Fewer steps to park four crates

Walking around a crate costs just as much as pushing it. I changed the warehouse player to count both. On four fresh puzzles it used **144 arrow presses**, down from **156**. On the clearest board it took two crates along different paths, made the same 17 pushes and cut the walk from 33 steps to 25. It won in **8.8 seconds**, down from **10.4**. [Watch both players](media/practice-demos/warehouse-footsteps/fewer-steps.mp4) · [See the original cameras](https://github.com/lucronn/sdcp/releases/tag/warehouse-footsteps)

On Mac, both players won all four. The new route finished earlier on two boards and tied on two. Total game time fell from **33.0 to 30.6 seconds**. Ubuntu reproduced the move totals. After a repeat, two Ubuntu games still missed the second decision slot, one per player. The new notebook stays experimental. [Full measurements](benchmarks/crate-pushing/walking-cost/alternate-pushes/) · [Issue 243](https://github.com/lucronn/sdcp/issues/243)

## The warehouse player is now the contest download

The public practice download now learns mirrored arrow keys from the character’s actual movement. On a separate warehouse with a target hidden under the starting character, the downloaded player uncovered it with one step and parked all four crates in **6.4 seconds**. I ran the regular practice command separately. All 59 actions and decision pictures matched the camera run. [Watch the side-by-side](media/practice-demos/pictured-warehouse-movement/reversed-arrows.mp4) · [Download the player](https://github.com/lucronn/sdcp/releases/download/pictured-warehouse-movement/sdcp-contest.ipynb)

Across Off-Line, Blarglike, Cavebots and Asteroid Capitalist, all **596 inputs and 596 pictures** matched the previous download on Ubuntu. The Mac repeat also matched all 596. Across 32 archived episodes, both run orders preserved all 6,418 earlier decisions. Kaggle completed the private offline save. [Qualification and original records](benchmarks/crate-pushing/pictured-movement/qualification/) · [Issue 242](https://github.com/lucronn/sdcp/issues/242)

## When the Down key moves you up

I reversed the arrow keys without changing the puzzle or its instructions. The game acknowledged **148 Up presses** from the released player without the character moving. The revision tried Down, saw the character move up and parked all four crates in **5.8 seconds**. It solved a different warehouse with both axes reversed in **12 seconds**. [Watch the side-by-side](media/practice-demos/pictured-warehouse-movement/reversed-arrows.mp4)

The released player won **1 of 4** fresh practice games on Mac and **1 of 4** on Ubuntu. The revision won **4 of 4** on each. In a separate replay, SDCP watched 16 × 16 pixels under the character. It reported the first change at **0.80 seconds** and returned zero image bytes. [Game measurements and code](benchmarks/crate-pushing/pictured-movement/) · [Desktop receipts](benchmarks/crate-pushing/pictured-movement/desktop.json) · [Issue 241](https://github.com/lucronn/sdcp/issues/241)

## After 2048 says you won

The game stopped moving at 17 seconds. My previous player searched for the board **365 times** on the same victory picture. The revision needed **one search**. Player CPU during that stretch fell from **5.85 to 3.27 seconds**. Before that screen it went from 1.17 to 1.15 seconds. All 1,344 decisions matched on five recordings. On the two held-out recordings CPU fell 1.26% and 1.36%. The revision missed the requirement for 5% on a held-out recording. The candidate remains experimental. [Watch the searches](media/practice-demos/exact-grid-search/after-the-win.mp4) · [Timing and fresh game scores](benchmarks/animated-number-merge/identical-grid-observations/) · [Issue 240](https://github.com/lucronn/sdcp/issues/240)

I tried a separate change while the tiles were moving. The player searched near the last confirmed board position and checked all 16 numbers before using it. It made the same **594 decisions** across four replays on Ubuntu and used **3.34–4.83% less CPU**. All four missed the 5% target. [Moving-board comparison and source](https://github.com/lucronn/sdcp/blob/d61243c7045c0512848a3e057006d19944ed0b70/benchmarks/animated-number-merge/identical-grid-observations/NEARBY.md)

## Reading the same 2048 tile once

The contest player now checks whether it has already read a tile with exactly the same pixels. On a 30-second 2048 recording, that cut digit reads from **2,305 to 574**. Both players made the same **1,046 decisions** across three recordings. The whole player used **2.7–2.9% less CPU on Ubuntu**. Scores tied in both fresh Ubuntu games. I set a 5% target for promoting the revision, so it stays experimental. [Watch which tiles needed another read](media/practice-demos/repeated-merge-faces/which-tiles-need-reading.mp4) · [All CPU timings and eight fresh games](benchmarks/animated-number-merge/repeated-faces/) · [Issue 239](https://github.com/lucronn/sdcp/issues/239)

## What changed in the desktop reader

I reran the current desktop reader on 24 saved edits from two Linux text editors. The same OCR engine found the expected word **4/24** times reading the whole selected area. Reading just the changed line still got **4/24**. When SDCP used the previous picture to isolate the moving cursor stroke, it got **18/24**. Median local processing fell from **36.6 ms to 2.8 ms**. Six edits still failed. These timings start with the native pixels in memory. [Scrub individual edits](https://lucronn.github.io/sdcp/editor-test/#edit-5) · [Watch both readers](benchmarks/desktop-demos/first-changed-text/comparison.mp4) · [All 24 results and timings](benchmarks/desktop-demos/first-changed-text/dec-25-repeat.json) · [Issue 192](https://github.com/lucronn/sdcp/issues/192)

## Same board, different keys

Two copies of Sokoban showed the same picture. The organizer said D moved right in one and A moved right in the other. My previous player stood still for both 45-second games. I changed the step that turns a planned move into a keypress. The new player won both in **7 seconds**. The same change took 2048 from **0 to 46 verified slides** with H/J/K/L. [Watch the two layouts and 2048](media/practice-demos/named-movement-keys/same-board-different-keys.mp4) · [Exact keys, clocks and pictures](benchmarks/worded-game-starts/direction-bindings/sentences/) · [Issue 238](https://github.com/lucronn/sdcp/issues/238)

On one identical photo with 216 different complete instructions, correct keys went from **0 to 144 to 216** across the three notebooks. In the ordinary arrow-key 2048 game the revision missed one turn. It verified 44 slides against the earlier 46 and both reached at least 448 pictured points. The new public download preserved every choice across two orders of 32 archived practice episodes. [Same-picture results](benchmarks/worded-game-starts/direction-bindings/sentences/same-picture.json) · [Selection checks](benchmarks/worded-game-starts/direction-bindings/sentences/qualification.json) · [Download the notebook](https://github.com/lucronn/sdcp/releases/download/movement-instructions/sdcp-contest.ipynb)

## One more move ahead on a crowded 2048 board

The players made the same first 34 moves. At 18.6 seconds, both saw two empty squares on exactly the same screen. Looking four moves ahead chose right. Looking five ahead chose left. The revised player finished this browser game **40 points behind** and tied the other at **20,920**. I kept the current contest download. [Watch the exact decision and both 90-second games](media/practice-demos/crowded-2048/two-saved-games.mp4) · [Inspect the final counters and each move](benchmarks/animated-number-merge/crowded-search/) · [Issue 237](https://github.com/lucronn/sdcp/issues/237)

Deeper search did help on positions taken from earlier losses. Across **96 paired continuations**, survival rose from **93 to 96** and wins within 64 moves from **37 to 41**. The Ubuntu decision time at the 95th percentile rose from **0.77 to 1.38 ms**. From ordinary two-tile openings **both won 16/16** on Mac and on Ubuntu. [All seeds and timings](benchmarks/animated-number-merge/crowded-search/full-games.json) · [Archived continuations on Ubuntu](benchmarks/animated-number-merge/crowded-search/ubuntu-continuations.json) · [Download the experimental notebook and original games](https://github.com/lucronn/sdcp/releases/tag/crowded-number-search)

## When the crop cuts through a letter

Two buttons said the same thing. My player clicked one because its crop cut off the bottom of a letter on the other. I changed it to read a little more of that button when ink reaches the edge. On **32 new Ubuntu menus**, it found **16/16** available targets, up from **13/16**, and left **16/16** missing or duplicated targets alone. Across all **120 menus**, wrong clicks went from **2 to 0**. [Watch the old and new crops](media/practice-demos/clipped-menu-label/one-more-row.mp4) · [Every decision and the reader change](benchmarks/printed-menu-ink/clipped-label/) · [Issue 236](https://github.com/lucronn/sdcp/issues/236)

A fresh download then played all four stock games on Ubuntu and matched the earlier player on all 149 pictures and moves per game. [Stock results and both offline save layouts](benchmarks/printed-menu-ink/clipped-label/ubuntu-stock.json) · [Download the experimental notebook](https://github.com/lucronn/sdcp/releases/tag/complete-menu-labels)

## Read the other button before clicking

The earlier contest player spent 30 seconds staring at the start screen. The revised player read the requested button, checked the uncertain word on its neighbor and **cleared six rounds**. Replaying the same opening with only the new instruction parser still produced zero clicks. On a separate set of fresh menus, both players made the same wrong click. That led to the crop repair above. [Watch both game cameras](media/practice-demos/quoted-menu-reader/read-the-other-button.mp4) · [Results, opening comparison and code](benchmarks/printed-menu-ink/) · [Issue 235](https://github.com/lucronn/sdcp/issues/235)

## Where the maze lost two turns

The menu reader once spent **463 ms** answering a maze turn. The practice runner now shows how much of each missed turn’s budget went to the decision thread and how much of the reply elapsed outside the decision function. The original receipt shows **254 ms outside** and **17 ms of decision-thread CPU**. Two turns came due at 150 and 350 ms. Subtracting those 17 ms still leaves both late, with the other measured times held fixed. [Watch the original game frames](media/practice-demos/stock-maze-deadlines/where-the-turn-went.mp4) · [Report and implementation](benchmarks/maze-control-clock/printed-reader-circuits/) · [Issue 234](https://github.com/lucronn/sdcp/issues/234)

In a separate race, I inserted two 450 ms waits. The first report discarded both timings when the game kept drawing. The revised runner measured **451 ms** preparing one request and **453 ms** inside the other decision. [Ubuntu calibration](benchmarks/maze-control-clock/printed-reader-circuits/calibration.json)

Both downloadable players then played the four stock games twice on the same Mac. **4/4** fresh mazes reached 20 points with all 149 turns. Across the entire four-game circuit, **3/4** fresh runs matched every reference picture, move and score. The menu reader matched twice. The default player missed one racing turn. The registered test required all four runs to match, so the menu reader stays experimental. [All four runs](benchmarks/maze-control-clock/printed-reader-circuits/results.json) · [Downloads and original cameras](https://github.com/lucronn/sdcp/releases/tag/mac-stock-clock-comparison)

## Reading two buttons used to take a whole picture

I changed how the contest player reads a menu. After finding the buttons in a thumbnail, it used to expand **1,484,784 full-resolution pixels** to read their labels. Now it returns **10,782 pixels**. Across 25 recorded menus, every crop and every decision matched. On Ubuntu it took **3.21 → 1.02 ms** to prepare the crops. The complete button decision took **61.6 → 62.7 ms**. [Watch the pixels each reader returned](media/practice-demos/printed-menu-regions/read-three-regions.mp4) · [Every timing and game](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/paired-views/label-regions/) · [Issue 233](https://github.com/lucronn/sdcp/issues/233)

Across the four Ubuntu pairs, median first replies were **124.7 → 116.4 ms** and complete games were **2/4 → 3/4**. Both versions made zero clicks in the separate duplicate-label game. The new player met the registered game timing threshold. [All four pairs](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/paired-views/label-regions/results.json) · [Download the notebook and original game cameras](https://github.com/lucronn/sdcp/releases/tag/printed-menu-regions)

Two clean downloads played the same 30 seconds on the Mac. The previous practice player made 0 clicks and cleared 0 rounds. The new reader made 25 clicks and cleared 6 rounds. This compares the whole text reader with the current practice download. The new notebook stays experimental. In the Mac stock maze it missed 5 decisions and scored 16 points against the previous download's 20. The longest reply before a missed turn took 463 ms. [Verified downloads](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/paired-views/label-regions/public-game.json) · [Both 32-episode replays](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/paired-views/label-regions/qualification.json)

## Four pictures arrived one turn late

I found a mistake in the scorekeeper. When the organizer skipped a decision, it sometimes sent the intervening pictures with the next request. I rebuilt **6,523 original requests across 44 games** and recovered 80 pictures from history. In the last four Ubuntu game pairs, both builds got every picture and cleared **six rounds in all four games**. Each made the frame-8 decision twice. One older Mac run genuinely lacked 52 pictures, so its round total is still unknown. [All corrected game records](benchmarks/four-color-memory/camera-history/rechecked.json)

I held one reply for **240 ms** while the game kept running. Four pictures of a blue flash arrived with the next decision. The player clicked blue and cleared six rounds. Replaying the original requests reproduced all 148 replies. Removing just those four pictures made it wait on that turn. [Watch the 14-second replay](media/practice-demos/practice-camera-history/the-late-flash.mp4) · [Check the original and modified replies](benchmarks/four-color-memory/camera-history/replay.json) · [Issue 232](https://github.com/lucronn/sdcp/issues/232)

## Read the button before the first flash

I downloaded the current practice player and the experimental one and gave both the same renamed start button on Mac. In 30 seconds the current player made **zero clicks**. The experimental one found the requested button and cleared **six rounds**. Both received all 596 pictures. This compares the whole text reader with the current public default. [Watch both downloads on the same clock](media/practice-demos/paired-menu-views/the-renamed-button.mp4) · [Original camera and click counts](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/paired-views/public-game.json)

The old contest reader checked each button twice, one contrast after the other. I let those reads run together. On the same Ubuntu menu the time to locate the button fell from **59 to 41 ms** across eight pairs, with identical words, confidence scores and clicks. The extra reader used **25 MiB** more memory. [Watch four actual reads on the clock](media/practice-demos/paired-menu-views/before-the-flash.mp4) · [Native calls and timings](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/paired-views/ubuntu-readings.json)

Across four fresh Ubuntu games per player, the median first reply fell from **135 to 116 ms**. Each version received all 596 pictures and cleared **six rounds in all four games**. Each met the frame-8 decision requirement twice. Both withheld every click on duplicate labels. The new notebook stays experimental. [All four game pairs](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/paired-views/) · [Download the source and original games](https://github.com/lucronn/sdcp/releases/tag/paired-menu-views)

## Four OCR threads read two buttons

The Linux text reader used four CPU threads to read two small button labels. I gave it one. Across eight pairs on the same picture, the worker used **40 ms of CPU, down from 160 ms**, and returned exactly the same words, confidence scores and click. The time to choose the button fell from **74 to 71 ms**. [See both measurements on the same scale](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/ubuntu-timings.png) · [Inspect every reading](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/ubuntu-readings.json)

With the game running, the new notebook answered the first turn sooner in **all four Ubuntu pairs**. The median fell from **175 to 136 ms**. It received the next decision on frame 8 in **two of four** games, up from zero. Both builds received all 596 pictures and cleared six rounds in all four games. The notebook stays experimental under its registered timing rule. The film shows which request carried frame 8. [Watch the 13-second comparison](media/practice-demos/one-thread-menu-reader/the-missing-camera.mp4) · [All eight games and the notebook](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/short-lines/) · [Issue 230](https://github.com/lucronn/sdcp/issues/230)

## A desktop reader starts the game

On one menu, “Read Later” sat beside “Ready Later”. The contest player already knew where both buttons were. I gave it SDCP’s desktop text reader for the cropped labels it couldn’t resolve. On 12 new menus with a valid choice, it picked the right button **10 times, up from 2**. On 12 more with a missing or duplicate label, it clicked zero times. A private Kaggle CPU run reproduced all 24 answers with internet off. [Watch the 17-second comparison](media/practice-demos/desktop-ocr-menus/read-the-button.mp4) · [Inspect the 24 original screens and answers](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/) · [Issue 229](https://github.com/lucronn/sdcp/issues/229)

I also moved reader startup ahead of the game clock. In eight paired Mac tests the median first reply fell from **169 to 69 ms**, at a cost of **102 ms** in startup time. On the same 30-second Mac game, the current public download stayed on the menu. The experimental download cleared six rounds. On Ubuntu the new reader took **212 ms**, missed the frame-8 decision, and fell short of the release requirement. The experiment is available as a prerelease. [Timings and original games](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/stable-spelling/desktop-reader/prepared/) · [Experimental download](https://github.com/lucronn/sdcp/releases/tag/prepared-desktop-ocr)

## The other button kept the player on the menu

I gave two contest notebooks the same starting picture. Both could read the requested button. One uncertain letter on the other button made the first reader wait for all 149 turns. The revision checked the rest of the lettering, ruled out the other button and completed **six rounds in 30 seconds**. The game acknowledged its opening click on frame 6. [Watch both games on the same clock](media/practice-demos/printed-control-words/the-other-button.mp4) · [See the five readings and the actual camera](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/word-shapes/other-button/README.md) · [Issue 228](https://github.com/lucronn/sdcp/issues/228)

The Mac fix still waited on Ubuntu. One unclear word erased the whole line. Keeping each word’s reading separately got Ubuntu from **zero to six rounds in 30 seconds** on the same opening. The player made zero clicks on duplicate labels. It also missed the valid button on an unfamiliar layout and waited there for the whole game. [See the new layout and every outcome](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/word-shapes/other-button/per-word/) · [Download the experimental notebook and original games](https://github.com/lucronn/sdcp/releases/tag/printed-control-words)

The first frozen reader found **3 of 8** available targets on previously unseen Chromium layouts, up from zero. The final reader found **4 of 8** on those same, now-known layouts. It withheld all six absent or ambiguous choices. On original Linux dialog pixels, it also corrected “Cancel”, which the released reader had read as “Cancei”. Four captures contained only two distinct button labels. [First unseen comparison](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/word-shapes/held-out.json) · [Final panel](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/word-shapes/other-button/per-word/cards.json) · [Native dialog readings](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/word-shapes/other-button/per-word/desktop.json)

## Reading the same flash twice

On a ten-minute Hard recording, the old notebook decoded rows from 2,950 pictures. I changed it to remember four measured colors when exactly the same picture and pad positions return. It needed 504 decodes. On Mac, the whole player used **269 milliseconds of CPU, down from 1,051**, and made the same 2,999 moves. A separate Easy camera saved 45%. The film shows the counters on the same eight seconds of level 49. [Watch the flash return](media/practice-demos/recurring-color-readings/should-this-flash-be-decoded.mp4) · [Source, inputs and timings](benchmarks/four-color-memory/four-sampled-colors/recurring-readings/) · [Issue 227](https://github.com/lucronn/sdcp/issues/227)
On Ubuntu the same Hard recording saved **73% of whole-player CPU**, and Easy saved 43%. In separate fresh one-minute games, both notebooks cleared ten rounds on both hosts. The released notebook also preserved all 6,418 recorded moves in each of two orders of 32 short episodes. [Whole-player timings and checks](benchmarks/four-color-memory/four-sampled-colors/recurring-readings/qualification.json) · [Fresh Mac and Ubuntu games](benchmarks/four-color-memory/four-sampled-colors/recurring-readings/README.md#fresh-games-and-the-contest-download) · [Download](https://github.com/lucronn/sdcp/releases/tag/recurring-color-readings)

A stale README briefly sent the practice installer to the previous release. I changed it to read the advertised main commit. The download in a fresh workspace then cleared all six rounds of the delayed-opening check. [Installer and game evidence](benchmarks/four-color-memory/four-sampled-colors/recurring-readings/README.md#check-the-ordinary-download)

## The first flash after the board moves

When the menu disappeared, all four pads moved, and one was already fading. The previous player lost the board. I changed it to follow three steady colors and the fourth pad’s measured position. It answered green on four of four original openings, up from two. In a fresh game the first flash was red. The old player completed **zero rounds** and the revision completed **six**. On each of the two recorded streams, only the revision answered red when both players received identical requests. [Watch both fresh games](media/practice-demos/first-fading-control/catching-the-first-flash.mp4) · [The three pictures and eight original traces](benchmarks/four-color-memory/visible-click-response/contest-selection/first-fade/) · [Issue 226](https://github.com/lucronn/sdcp/issues/226)

Both Mac and Ubuntu reproduced the zero-to-six result. Without the repeated picture, both versions finished six Easy rounds and eight Hard rounds on both machines. I downloaded the public release into a fresh workspace and it cleared the six delayed rounds again. [Fresh game from the public download](benchmarks/four-color-memory/visible-click-response/contest-selection/first-fade/normal-entry.json) · [Selection and standard-game checks](benchmarks/four-color-memory/visible-click-response/contest-selection/first-fade/qualification.json) · [Download](https://github.com/lucronn/sdcp/releases/tag/first-fading-control)

On an uninterrupted ten-minute Hard game, both notebooks cleared **49 rounds**, reached level 50 and made the same 2,999 decisions. [Both cameras at 599.80 seconds](benchmarks/four-color-memory/visible-click-response/contest-selection/first-fade/full-clock.png) · [Full-length results](benchmarks/four-color-memory/visible-click-response/contest-selection/first-fade/full-clock.json)

## One screen reader across games and text editors

I changed one C function that measures edges in a screen region. On the same three game recordings, the reader used **35–45% less CPU** on Mac and Ubuntu. All 1,047 outputs, including 165 crops from two text editors, matched a separate full-image calculation byte for byte. The whole player saved 2–3% on Ubuntu. Its Mac Pong time was essentially flat. The editor crops saved 15% on Mac and 14% on Ubuntu, just below the 15% target on that host. The notebook is experimental. [Watch the same game and text pass through both readers](media/practice-demos/shared-outline-rows/one-reader-two-screens.mp4) · [Code and all four before-and-after measurements](benchmarks/unfamiliar-paddle/changed-outlines/shared-reader/) · [Issue 225](https://github.com/lucronn/sdcp/issues/225)

In a fresh Mac game of Breakout and another of Pong, the packaged notebooks matched every move and picture in each pair. The normal desktop loader also reproduced all 165 editor outlines. [Fresh-game results](benchmarks/unfamiliar-paddle/changed-outlines/shared-reader/mac-fresh.json) · [Desktop loader](benchmarks/unfamiliar-paddle/changed-outlines/shared-reader/desktop-loader.json)

## One contest player for the memory board and both paddles

I restored the earlier memory-game reader to the notebook that can correct swapped paddle controls. The last download waited at both start menus. This one completed **six Easy rounds and eight Hard rounds** in 30 seconds on Mac and Ubuntu. One copy also matched all **6,418 moves** across 32 short episodes in each order on both hosts. [Watch both Hard games](media/practice-demos/contest-memory-paddle/the-player-that-left-the-menu.mp4) · [All three players and their results](benchmarks/four-color-memory/visible-click-response/contest-selection/) · [The single picture that can still make it miss the first cue](benchmarks/four-color-memory/visible-click-response/contest-selection/first-cue.png) · [Issue 224](https://github.com/lucronn/sdcp/issues/224)

## One player across 32 game openings

I played back 32 short practice episodes through one copy of the Kaggle notebook, then reversed the order. All **6,418 moves** in each direction matched a fresh copy on both Mac and Ubuntu. The check also exposed a missing ability. On both memory-game recordings the selected download waited for all 149 turns. An earlier experimental player clicked 28 times on Easy and 41 times on Hard. [Every decision and the reproduction](benchmarks/submission-output/episode-boundaries/) · [Issue 223](https://github.com/lucronn/sdcp/issues/223) · [The memory-game follow-up](https://github.com/lucronn/sdcp/issues/224)

## When the controllers switch

I changed which paddle the keys moved **15.6 seconds** into a game of Pong. The old player kept following the instructions. The new player watched which paddle moved after each keypress. When two different keys moved the wrong paddle, it switched at **32.0 seconds**. In the last 30 seconds the old player returned **0 balls** and the revision returned **4**. [Watch both players through the switch](media/practice-demos/paddle-key-feedback/the-controllers-switched.mp4) · [All four cases and the first failed revision](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/control-motion/) · [Issue 222](https://github.com/lucronn/sdcp/issues/222)

I switched the controls later in a fresh game, at 23.6 seconds. The revision recovered in 9 seconds and returned 4 balls in the final half minute. The previous player returned 0. [Fresh game](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/control-motion/steady/mac-late.json) · [Independent Ubuntu run of the first switch](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/control-motion/steady/ubuntu-handoff.json)

When the instructions were wrong from the start, S moved the right paddle down 18 pixels and W moved it back up 18. The left paddle stayed put. The new player changed its assignments in **2.4 seconds** and returned **eight balls in a row**. The former download missed fifteen without a return. [See both keypresses](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/control-motion/two-keypresses.png) · [Original camera evidence](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/control-motion/steady/mac-exchanged.json)

The new player is the selected contest download. In the four regular practice games it made the same 596 decisions as the previous player on both Mac and Ubuntu. The notebook saved by Kaggle reproduced all 897 decisions from the three control-swap games when I replayed them locally. [Download the player](https://github.com/lucronn/sdcp/releases/tag/paddle-key-feedback) · [Check the results](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/control-motion/steady/qualification.json) · [Fresh game from the public download](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/control-motion/normal-entry.json)

## Which paddle do the arrow keys move?

I mirrored a Pong court so the arrow keys moved the left paddle. The previous download made **zero returns and 15 misses**. The new player returned **nine balls in a row and missed once**, even when I swapped black and white. Then I played the same notebook twice and changed only “left” and “right” in the instructions. The mislabeled copy missed fifteen. Both complete runs answered all 299 turns. [Watch both copies side by side](media/practice-demos/mirrored-court-controls/which-paddle-do-the-keys-move.mp4) · [All games, source and the incomplete first control](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/qualification/) · [Issue 221](https://github.com/lucronn/sdcp/issues/221)

**The desktop watcher caught a crossing that two screenshots missed.** On one patch the first and last pictures matched pixel for pixel. The ball crossed in between. SDCP's desktop code measured **950 ms** from the first change to the return. It sent two times and zero images. Across 144 patch-and-time combinations, the watcher found seven such changes. I ran it locally on the original game recording. [See the exact three pictures](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/qualification/ball-crossing.png) · [Check all 144 results](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/qualification/desktop-watch.json)

I selected this notebook after both machines matched the preceding download on all 596 controls and decision pictures in the four public games. Both notebook layouts ran on Ubuntu. The notebook returned by Kaggle's private save reproduced 598 controls. [Qualification](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/qualification/qualification.json) · [Download the selected release](https://github.com/lucronn/sdcp/releases/tag/paddle-at-the-wall)

After syncing the download, the normal Mac practice entry reproduced all 299 moves and 1,196 pictures in a fresh game. [Installed-entry check](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/qualification/normal-entry.json)

## Reading a paddle when it touches the wall

When a paddle reached the wall, its white outline became part of the wall. My first two-paddle player could locate both paddles on **35 of 299 turns** in the wider Pong window. I taught it to read two narrow strips along each paddle’s path and compare them with the surrounding pixels. On the same 299 turns it found both **283 times**. The largest position error was just over five pixels. [Inspect the paired readings](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/replayed-paddles.json)

In a fresh minute on that court the longest rally went from **one return to nine**. Misses fell from **eight to one**. The new player also made nine consecutive returns in the other two window sizes, including one I held out until the notebook was frozen. The amber lines in the replay show the paddle measurements. [Watch the wider court side by side](media/practice-demos/paddle-at-the-wall/both-paddles-at-the-wall.mp4) · [All three scorecards and both failures from the earlier work](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/) · [Issue 220](https://github.com/lucronn/sdcp/issues/220)

Ubuntu repeated the wider result. The first player made one consecutive return and missed eight times. The revision made nine consecutive returns and missed once. Both answered all 299 decisions. [Ubuntu camera scorecard](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/ubuntu.json) · [Inspect the paddle touching the wall](benchmarks/unfamiliar-paddle/two-paddle-rally/at-wall/one-frame.png)

## One player, both ends of Pong

I gave the old and new players both paddles for a minute. The old player returned one ball. The new one returned **seven in a row**, switching sides six times. Misses fell from **13 to 3**. The green marker shows where the new player expected the ball to reach the paddle. At 50.50 seconds you can watch the left side miss. [Watch the same minute side by side](media/practice-demos/two-paddle-rally/both-ends-of-pong.mp4) · [Check the picture behind every return](benchmarks/unfamiliar-paddle/two-paddle-rally/) · [Issue 220](https://github.com/lucronn/sdcp/issues/220)

In the wider window the first two-paddle reader returned four balls but never two in a row. It had valid positions for both paddles on only 35 of 299 turns. [Both Mac scorecards and the failed target](benchmarks/unfamiliar-paddle/two-paddle-rally/mac.json)

## Five rows across the court

In keyboard Breakout the player checked five rows for a wall **1,726 times**. Every check returned no edge. Both readers agreed. Moving that work into SDCP's native reader cut the CPU for 149 decisions from **167 to 114 ms** on Mac. In Pong the same reader found 1,702 edge runs and used 113 ms, down from 132. [Watch the exact rows from both cameras](media/practice-demos/five-rail-rows/measuring-court-walls.mp4) · [Code and timed runs](benchmarks/unfamiliar-paddle/changed-outlines/rail-scanlines/) · [Issue 219](https://github.com/lucronn/sdcp/issues/219)

All three notebooks made the same **447 decisions** on the three recorded courts. On keyboard Breakout the new notebook used **36.2% less player CPU on Mac and 39.7% less on Ubuntu** than the selected release entering the test. Pong saved **22.8% and 22.4%**. Fresh pairs matched 596 decisions and 2,384 delivered game frames (all four pairs matched). I selected it for contest practice after both machines matched all four regular games and the private Kaggle save reproduced all 298 fresh court moves. [Full results](benchmarks/unfamiliar-paddle/changed-outlines/rail-scanlines/) · [Download the tested notebook](https://github.com/lucronn/sdcp/releases/tag/five-rail-rows)

## Redrawing only the edges that moved

At 17 seconds in Breakout the ball and paddle have moved. The old reader measures all **120,000** edge positions again. SDCP checks the pixels and measures **4,096**. The outlines match exactly. The same code runs on Pong and reproduced the full filter on **165 frames** from two Linux text editors. The replay shows the camera beside the edges the player actually used. [Watch the moving tiles](media/practice-demos/changed-court-outlines/only-the-moving-edges.mp4) · [Check the implementation and measurements](benchmarks/unfamiliar-paddle/changed-outlines/) · [Issue 219](https://github.com/lucronn/sdcp/issues/219)

Across the recorded Pong and keyboard Breakout games, the new reader recalculated about **2%** of the edge pixels. Whole-player CPU fell **11.3% on Mac and 18.2% on Ubuntu** for Pong, and **8.6% and 7.6%** for keyboard Breakout. Breakout missed my 10% target on both machines. On fresh 30-second games, **4 of 4** same-host pairs matched every control and picture. The two versions matched on **596 controls and 2,384 camera frames** in total. Both versions removed 14 bricks on each host. [All seven timing samples and fresh games](benchmarks/unfamiliar-paddle/changed-outlines/) · [Download the experimental notebook and original cameras](https://github.com/lucronn/sdcp/releases/tag/changed-court-outlines)

## The target under the player

The warehouse player saw four crates and three targets and waited all 30 seconds. I changed it to step off the square it was covering and look again. The fourth target appeared. It solved that board in **6.4 seconds** and two more in **8.0 and 6.2 seconds**. When I removed the target altogether it took one step, saw bare floor and left every crate alone. [Watch what the first step reveals](media/practice-demos/covered-warehouse-target/under-the-player.mp4) · [Inspect the moves, pictures and source](benchmarks/crate-pushing/covered-target/)

I selected the version that changes only the warehouse cell. On two additional boards the previous download made zero moves. The new one won in **10.4 and 9.0 seconds** on both Mac and Ubuntu. All **596** controls and decision-time pictures matched on the four regular games on each host. Kaggle’s private save also completed. [Selected notebook and the qualification results](benchmarks/crate-pushing/covered-target/selection/) · [Download the notebook](https://github.com/lucronn/sdcp/releases/download/covered-warehouse-target/sdcp-contest.ipynb)

## Replaying the steering the notebook actually saw

I replayed a race through the same notebook. Clearing just the scheduled steering changed 34 of its 149 decisions. Saving the organizer’s queued inputs restored **all 149**. The full eight-game Mac circuit took **371.5 s** live and **5.8 s** to replay all **1,192** controls. [Watch the first steering difference](media/practice-demos/mixed-camera-replay/same-picture-different-steering.mp4) · [Compare both inputs and the timing](benchmarks/mixed-practice-roster/complete-camera/)

The Linux player missed one turn. The organizer supplied the four earlier pictures on its next call, and the recorder kept all 596 pictures plus the 148 actual replies. Beside the Mac JPEGs, the extra replay data took **1.18 MB**, down from **94.74 MB** for a compressed copy of every request. [Native Linux clocks](benchmarks/mixed-practice-roster/complete-camera/coverage-ubuntu.json) · [Disk measurements](benchmarks/mixed-practice-roster/complete-camera/storage-mac.json) · [Issue 217](https://github.com/lucronn/sdcp/issues/217)

## Measuring the walls after a crate moves

The warehouse player used to locate every wall again when a single crate moved. I changed it to check the rows and columns the wall finder uses. It reuses coordinates only when those pixels still give the same answer. Through the winning push on a recorded four-crate game, player CPU fell **43% on Mac and 41% on Ubuntu**. The player still finished at five seconds on the game clock. [Watch the wall samples beside the original camera](media/practice-demos/warehouse-wall-scanlines/measuring-the-walls.mp4) · [Compare every timing and the implementation](benchmarks/crate-pushing/wall-scanlines/)

On the two fresh boards, three of four host-and-board comparisons matched every control and camera frame. In the fourth, the earlier player missed a turn and finished at 6.8 seconds. The revision caught every turn and finished at 6.6 seconds. I kept that failed comparison in the results. [All eight native games and the frozen notebooks](https://github.com/lucronn/sdcp/releases/tag/warehouse-wall-scanlines) · [Issue 216](https://github.com/lucronn/sdcp/issues/216)

## One notebook across eight episodes

I ran each notebook through four organizer games and four anonymous episodes in a single process on Mac and Ubuntu. The installed player waited at both Simon menus. The experimental notebook read the buttons and repeated the flashes. Completed rounds went from **0 to 8 on Hard** and **0 to 6 on Easy**. Both notebooks also won Connect Four and solved the four-crate Sokoban board. [Watch the two Mac players on the same game clocks](media/practice-demos/mixed-practice-roster/eight-episodes.mp4) · [See every game result and matching control](benchmarks/mixed-practice-roster/)

The recorder now checks each camera file against the earlier run before keeping another copy. Together the two Mac cameras used **284.8 MB, down from 564.0 MB**. After deleting the test reference I could still verify all eight experimental recordings. On a fresh race the recorder shared 586 of 586 distinct images and delivered every frame. [Disk allocation by episode](benchmarks/mixed-practice-roster/storage-mac.json) · [Live race](benchmarks/mixed-practice-roster/live-storage.json) · [Issue 215](https://github.com/lucronn/sdcp/issues/215)

## Clicking while the last button is still lit

The memory player used to wait for each button to fade after the screen already showed that its click worked. I let it click a different button as soon as the camera confirmed the first one. On the same two-minute Mac Hard game, the time between different buttons fell from **600 to 400 ms**. It completed **19 rounds, up from 17**. Easy stayed at 14. The revised player entered all fifteen clicks in the next round, but the recording ended before the game confirmed it. [Watch both players on the same sequence](media/practice-demos/visible-click-response/same-two-minutes.mp4) · [Compare all cues, inputs and level advances](benchmarks/four-color-memory/visible-click-response/)

I also gave the ordinary desktop watcher the click coordinates from both notebooks’ fresh Mac games. In local replay it reported the first changed frame for **553 of 553** responses, sent zero image bytes, and stayed quiet in all 64 checks on a different pad. The contest player received the organizer’s camera. [All desktop responses](benchmarks/four-color-memory/visible-click-response/desktop-mac.json) · [Issue 214](https://github.com/lucronn/sdcp/issues/214)

Ubuntu reproduced both fresh scores and the 600-to-400 ms interval. On a previously tested Hard board the Mac rematch improved from **17 to 20 rounds**. The revision remains experimental because the fresh Easy score tied. [All five paired comparisons](benchmarks/four-color-memory/visible-click-response/summary.json) · [Raw organizer recordings and notebooks](https://github.com/lucronn/sdcp/releases/tag/visible-click-response)

## Four colors from two strips of the game camera

The old player rebuilt a complete reduced picture to check four pads. I changed it to ask the JPEG decoder for the rows crossing those four points. On the last complete round of the two-minute Hard game it needed **10 of 123 rows**. Across the whole game both notebooks made the same 599 decisions. The old reader rebuilt 492 full thumbnails. The revision needed two, including the one that found the board after it moved. [Watch the rows both players used](media/practice-demos/four-sampled-colors/two-strips.mp4) · [Inspect the source and the measurements](benchmarks/four-color-memory/four-sampled-colors/)

On Ubuntu the two-minute Hard recording used **630 ms of player CPU before and 322 ms after**. The full JPEG still arrives, and the game still runs for two minutes. In a fresh Ubuntu Easy game the organizer’s median wait for a move on changed pictures fell from **6.48 to 4.21 ms**. Both players cleared six Easy rounds and seven Hard rounds on each host. [Ubuntu callback timings](benchmarks/four-color-memory/four-sampled-colors/cpu-ubuntu-hard.json) · [Mac timings](benchmarks/four-color-memory/four-sampled-colors/cpu-mac-hard.json) · [Fresh Ubuntu replies and camera evidence](benchmarks/four-color-memory/four-sampled-colors/fresh-ubuntu.json) · [Issue 213](https://github.com/lucronn/sdcp/issues/213)

## The player counted a piece of the title

On Ubuntu, the previous player saw five boxes where a memory game had four pads. The fifth box was a piece of the title. I changed the detector to check how much of each box connects to the pixel it will actually sample. The title’s center was background. The upper-left pad had 386 connected pixels. On the same opening the old notebook waited all 149 turns, and the revision cleared **six Easy rounds and seven Hard rounds**. [Inspect all five regions yourself](https://lucronn.github.io/sdcp/pad-reader/) · [Watch both players on the same clock](media/practice-demos/painted-pad-interiors/five-boxes.mp4) · [Read the source and camera results](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/first-turn/pad-surfaces/)

On a separate clipped board the camera delivered the same picture 596 times. The old player looked for the board 596 times. The revision checked once and remembered the result. On the original Ubuntu packets replayed on Mac, agent CPU time over the 30-second game fell **from 355 ms to 7 ms**. Both players withheld every click. When I restored an obscured pad on eight test pictures, the revision measured the first changed frame in all eight cases. [Every CPU measurement](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/first-turn/pad-surfaces/replay.json) · [All eight picture transitions](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/first-turn/pad-surfaces/opening-pixels.json)

I then gave both frozen notebooks two minutes on that Ubuntu layout. The revision cleared **14 Easy rounds and 17 Hard rounds**. At 1:41 the Hard game flashed blue once. The player recalled the previous sixteen pads, added blue and clicked all seventeen in order. The game advanced to Level 18. The old player waited on the menu in both modes. Both builds already had memory. The board repair made it usable here. [Watch the full two-minute game](media/practice-demos/painted-pad-interiors/two-minute-hard.mp4) · [Jump to the last completed pattern](https://lucronn.github.io/sdcp/#replay-38a7b498b27f6406?t=100) · [Check every flash and accepted click](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/first-turn/pad-surfaces/results-endurance.json)

Both earlier notebooks also stayed on the menu on a fresh layout. The revision cleared six Easy and seven Hard rounds on both hosts. On the other fresh layout it tied its immediate parent, so it remains an experimental download. [Mac results](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/first-turn/pad-surfaces/results-mac.json) · [Ubuntu results](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/first-turn/pad-surfaces/results-ubuntu.json) · [Tracked milestone](https://github.com/lucronn/sdcp/issues/212)

## Reading the button before the next camera update

The old player searched two resized copies of the screen for one button. I changed it to find the button shapes in a small picture and read their letters at full size. On the same Ubuntu opening, the first click took **103 ms**, down from **202 ms**. Both showed Level 8, but the old recording missed four frames. On a second opening on Mac, the old reader stayed on the menu for all 149 turns. The new one clicked correctly and cleared six rounds. [Watch the two recordings on the same clock](media/practice-demos/printed-menu-buttons/read-before-next-turn.mp4) · [Inspect the reader and measurements](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/)

Across four fresh games per host, median time to the first reply fell **from 109 to 80 ms on Mac** and **from 149 to 107 ms on Ubuntu**. The new player completed at least three verified rounds in seven of those eight games. The previous reader managed four. On nine separate browser menus the revision avoided two wrong selections and missed three valid buttons. [Mac results](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/results-mac.json) · [Ubuntu results](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/results-ubuntu.json) · [Nine browser menus](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/browser-cards.json)

I then cut startup work while keeping every character sample identical. On the three paired Ubuntu runs where both builds clicked the requested button, median time fell again **from 136 to 72 ms**. The revised player received all 596 frames in every run on both hosts. Two Ubuntu games still scored zero. At that screen size the board detector counted part of the title as a fifth pad and skipped the whole game. [See the five outlines on the original picture](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/first-turn/november-ubuntu.png) · [Inspect the separate startup experiment](benchmarks/four-color-memory/flash-format/independent-modes/printed-buttons/first-turn/) · [Follow the issue](https://github.com/lucronn/sdcp/issues/211)

## The menu moved every pad

An independent game moved all four controls **157 pixels** when the menu closed. The released player stayed on the menu. The experimental player read the button and found the colors again. On the Mac it completed **six rounds** when the game flashed the whole pattern and **seven** on a run that showed only the newest pad. [Watch the released and new players side by side](media/practice-demos/independent-memory-modes/when-the-pads-move.mp4) · [Inspect the pictured cues, clicks and code](benchmarks/four-color-memory/flash-format/independent-modes/)

Two other Mac runs missed the target. One stalled on a repeated opening color after a single round. One lost four camera frames. On Ubuntu three runs lost the opening update, and the fourth could not read its button. The experiment stays out of the selected practice download. [Ubuntu receipts](benchmarks/four-color-memory/flash-format/independent-modes/results-ubuntu.json) · [Criteria frozen before play](benchmarks/four-color-memory/flash-format/independent-modes/registration.md) · [Follow the issue](https://github.com/lucronn/sdcp/issues/210)

## Two changes between identical screenshots

In a Linux text editor, a word turned blue, went back to normal, changed again and came back. The first and last pictures match. The earlier SDCP watch reported the first return and stopped. I changed the guest and dashboard so one request can count every return during the watch. The new watch found both and sent four frame numbers with **zero image bytes**. [Scrub the original editor pixels and compare both replies](https://lucronn.github.io/sdcp/change-history/) · [Watch the old and new results on the same recording](media/practice-demos/count-selected-returns/two-changes.mp4) · [Inspect the guest, host and dashboard changes](benchmarks/desktop-demos/count-selected-returns/watch.patch)

I checked **264** selected areas from two editors and five game recordings against their original pixels. All 264 counts agreed. Eleven changed and returned twice. Their starting and ending pixels matched in all eleven. This was a local replay through the production guest and host. The largest JSON response was 200 bytes. [All counts, frame receipts and reproduction instructions](benchmarks/desktop-demos/count-selected-returns/) · [GitHub issue](https://github.com/lucronn/sdcp/issues/209)

## When one flash has two explanations

Three identical-looking boards asked the same player to repeat a growing pattern. With the rule hint removed, the selected release made zero pad clicks. I changed the player to distinguish the two ways a game can show the pattern. In 30 seconds it cleared **seven rounds** when it saw just the newest pad and **six** when it saw the entire sequence. On the third board, the single flash fit either rule. It waited and made **zero second-round clicks**. [Watch the same player face all three boards](media/practice-demos/flash-format/which-pattern.mp4) · [Inspect each pictured cue and accepted click](benchmarks/four-color-memory/flash-format/)

It also cleared seven rounds on three fresh independently authored boards. In all three the camera showed a single new pad. The full-replay result comes from the controlled board. The trial remains a practice experiment. [All eight paired results and the original recordings](https://github.com/lucronn/sdcp/releases/tag/infer-flash-format) · [Public issue](https://github.com/lucronn/sdcp/issues/208)

## Seven remembered rounds on Mac and Ubuntu

The same player learned the four pad positions on two authors’ Simon boards. On Ubuntu it cleared **seven rounds in 30 seconds on each board**, repeating the Mac result. The previous player cleared zero. Across hosts, all 64 acknowledged clicks hit the same pads in order, even though 57 landed at different coordinates. [Watch the two fourth rounds side by side](media/practice-demos/one-new-light/ubuntu-two-authors.mp4) · [See both original Ubuntu scoreboards and click positions](benchmarks/four-color-memory/one-new-light/selection/)

I selected the new notebook after all 596 standard-game moves and decision-time pictures matched on each host and both Ubuntu saves passed. Kaggle’s private copy also matched every move and picture on the Mac. Nine acknowledgments came a frame later in one game. Repeating the identical original file also shifted one acknowledgment by a frame. The score stayed at 20. [Download the selected player](https://github.com/lucronn/sdcp/releases/download/one-new-light/sdcp-contest.ipynb) · [Compare the original control clocks](benchmarks/four-color-memory/one-new-light/selection/qualification.json)

## The game showed one light and asked for four clicks

On two independently written Simon boards the game flashes one new pad per round. By round four the first three pads exist only in the player's memory. The released SDCP player pressed Start and stayed at Level 1. I changed the player to remember each flash and to recognize the screen's response to its own clicks. It reached **Level 8 in 30 seconds on both boards**. I froze the notebooks before either comparison. [Watch both players on the same clock](media/practice-demos/one-new-light/remember-the-whole-pattern.mp4) · [See every flash, accepted click and level heading](benchmarks/four-color-memory/one-new-light/)

I also replayed the two trial recordings through SDCP's desktop watch. In **54 of 232** selected areas the first and last pictures looked identical despite a change in between. The guest reported the change and return with zero image bytes sent. All 232 reports agreed with the camera. The contest player itself saw the organizer's pictures. [Check the guest and host receipts](benchmarks/four-color-memory/one-new-light/desktop-receipts.json)

## Checking the copy Kaggle saved

Kaggle saved the selected contest notebook on an offline CPU. The download came back 135,425 bytes smaller after Kaggle reformatted the JSON. All 26 cell sources matched. I ran that copy on the Mac through the organizer's four public games. It reproduced **all 596 moves and 596 decision-time pictures**, including the transitions between games. Kaggle's ordinary save produced the expected placeholder. The leaderboard score comes from a separate 32-game rerun. [Hosted receipt, four game results and original records](benchmarks/four-color-memory/last-flash/kaggle/)

## The driver remembered its first crash

The released SDCP driver crashed five times on the same road. Each crash card read **114**. I gave the driver a short memory of the car, obstacles and steering before it lost a life. Both drivers still made the first mistake. At **41.4 seconds**, on its second life, the revised driver recognized the approach and turned right toward a blue health refill. It finished on that life with **550** points. Total points across the two-minute race went from **635 to 664**. [Watch both drivers at the turn](media/practice-demos/remembered-racing-approach/second-life.mp4#t=5) · [Check the accepted steering and original scorecards](benchmarks/racing-health/remember-failed-road/)

On a second road the best life went from 247 to 252 and the total stayed at 603. Both players finished four fresh roads without crashing, so there was nothing for the new memory to learn there. Every one of their **2,396 decisions** on those roads matched. I kept the trial experimental. [All eight paired races](benchmarks/racing-health/remember-failed-road/measurements.json) · [Original recordings and experimental notebook](https://github.com/lucronn/sdcp/releases/tag/remembered-racing-approaches)

## Answer on the last light

On two fresh Simon boards, the earlier SDCP waited **450 ms** after the last lit picture to start each established round. The revised player saw the last lamp go dark and answered after **50 ms**. Round seven finished **2.4 seconds earlier**. That was enough to complete **11 rounds in a minute instead of 10** on both boards on Mac and Ubuntu. [Watch the first different decision on the familiar board](media/practice-demos/last-pictured-flash/answer-on-the-last-light.mp4) · [Check the camera, click and counter for every round](benchmarks/four-color-memory/last-flash/)

I selected the revised notebook for contest practice after both downloads played the four standard games. All 596 controls and pictures matched on each host. Both Ubuntu save layouts passed. [Download the selected player](https://github.com/lucronn/sdcp/releases/download/last-pictured-flash/sdcp-contest.ipynb) · [Reproduce the qualification](benchmarks/four-color-memory/last-flash/#selected-for-contest-practice)

## What happened between two identical pictures?

A red car crossed a patch of road and left. The first and last pictures both showed empty road. SDCP caught the change and measured **750 ms** until those pixels returned. The same watch caught all **8** temporary changes in recordings from two Linux editors. The guest compared the selected pixels locally and returned frame numbers and times with **zero images**. [Watch both cases in 16 seconds](media/practice-demos/selected-pixel-return/between-two-looks.mp4) · [Check all 152 selections and the actual dashboard change](benchmarks/desktop-demos/selected-pixel-return/)

I checked every region in a fixed grid across three game cameras. Two regions changed and returned, 42 changed without returning during the interval, and 100 stayed equal. Every answer agreed with the original camera pixels. The guest and host ran locally on recorded footage. [Original receipts](benchmarks/desktop-demos/selected-pixel-return/results.json)

## The Tetris correction played live on Linux

On Ubuntu, the released player cleared **6 rows** across two one-minute boards. The player that remembers an outstanding sideways tap cleared **8**. The Mac comparison was 6 to 8. Both notebooks also played the four standard games on each host. On Mac 596 of 596 moves matched, and on Ubuntu 596 matched. Across the two Tetris boards, all 598 Mac and Ubuntu pictures differed at the pixel level. The revised player made the same 598 moves on both hosts. Both Ubuntu save layouts passed. These results qualify the revised notebook for ordinary contest practice. [See the four original Linux counters](benchmarks/worded-game-starts/block-court/shift-descent/pending-shifts/selection/linux-counters.png) · [Check the qualification and raw files](benchmarks/worded-game-starts/block-court/shift-descent/pending-shifts/selection/) · [Watch the corrected move](media/practice-demos/paired-block-moves/one-extra-right.mp4)

I replayed board C through the installed practice notebook. All **299 moves and 1,196 camera frames** matched the qualification game, including the three cleared rows. [Installed game receipt](benchmarks/worded-game-starts/block-court/shift-descent/pending-shifts/selection/entry.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/pictured-pending-shifts/mac-selected-c.zip)

## When a keypress outruns the screen

At **6.20 seconds**, two Tetris players saw the same bar one column short. The first trial sent another Right. The correction remembered the Right already in flight and waited. The first trial overshot and landed at **10.20 seconds**. The correction landed at **8.40**. The released player took **8.85**. [Watch the three cameras](media/practice-demos/paired-block-moves/one-extra-right.mp4) · [See the exact pictures, intended columns and original receipts](benchmarks/worded-game-starts/block-court/shift-descent/pending-shifts/)

On two comparison boards, the release cleared **6 rows** in total and the correction cleared **8**. Board C went from 1 to 3 rows (230 to 430 points). D stayed at 5 rows (547 to 639 points). On the board used to diagnose the issue, both cleared 3 rows and the correction placed 17 pieces against 14. All eight 60-second games answered all 299 turns. The correction met the registered line and reply thresholds on these boards. [Check the original final counters](benchmarks/worded-game-starts/block-court/shift-descent/pending-shifts/final-counters.png) · [See the first two-key trial](media/practice-demos/paired-block-moves/one-decision.mp4) · [Download the tested practice notebook](https://raw.githubusercontent.com/lucronn/sdcp/main/benchmarks/worded-game-starts/block-court/shift-descent/pending-shifts/paired-moves.ipynb)

## What stopped three of the four stock games?

On two native Linux machines the river notebook played the full organizer schedule. Both finished the ten-minute race. The other games stopped between **6:42 and 8:09**. Across eight games the player supplied **19,693 of 19,694** moves the organizer reached. Another **4,298** turns never opened. [See all eight game clocks and both original archives](benchmarks/moving-lanes/transfer/departure-window/selection/stock-clock/)

In the six shortened games the player used **0.010–0.026 CPU cores** on average. The organizer, including the browser, used **1.78–2.38**. The test used the notebook selected at dispatch. The faster road player below has its own separate short-game and river measurements. [Checked CPU counters and coverage](benchmarks/moving-lanes/transfer/departure-window/selection/stock-clock/results.json)

## The same frog made the same move with less CPU

The player used to check the same traffic gaps again for each route it considered. It now checks the reachable moves together, using the lane edges and speeds it measured from the camera. With the new color reader, complete decisions used **32–34% less CPU on Mac** and **19–29% less on Ubuntu** across three games. All **1,347 moves** matched. [Watch the actual camera beside the measured lanes](media/practice-demos/learned-color-ranges/pictures-to-lanes.mp4) · [See the timing chart and both implementations](benchmarks/moving-lanes/transfer/color-reads/learned-bounds/road-margins/)

On a fourth camera the average turn went from **3.94 to 2.38 ms of CPU** on Mac. In the live game, median time for the organizer to get a move back went from **8.02 to 7.02 ms**. Both players got one frog home at **45.2 seconds**. [Original timings](benchmarks/moving-lanes/transfer/color-reads/learned-bounds/road-margins/september-timing.json) · [449 paired live moves](benchmarks/moving-lanes/transfer/color-reads/learned-bounds/road-margins/live.json)

I selected the new notebook for practice after both public downloads played all four standard 30-second games on Mac and Ubuntu. All **596 controls and 596 pictures matched on each host**. The candidate also completed both Ubuntu save layouts. [Download the selected notebook](https://github.com/lucronn/sdcp/releases/download/camera-road-margins/sdcp-contest.ipynb) · [Original organizer receipts](benchmarks/moving-lanes/transfer/color-reads/learned-bounds/road-margins/#selected-for-contest-practice)

## What the frog sees in a game picture

The player now counts the frog and the moving objects in each lane as it scans the picture. The old code built three arrays of color differences, then threw them away. On the same three games the new reader used **9–22% less decision CPU on Mac** and **11–14% less on Ubuntu**. All 1,347 original moves matched. It missed the 15% target on several courses. In a new live game both got one frog home at **45.2 seconds**. [Watch the game camera beside the measured board](media/practice-demos/learned-color-ranges/pictures-to-lanes.mp4) · [See the comparison and raw timings](benchmarks/moving-lanes/transfer/color-reads/learned-bounds/)

## When Backspace reaches the screen

Mousepad erased the pointer before it erased the letter. Reading the first redraw gave the wrong word. Checking for a change at the end of the printed line recovered **20 of 24** known edits, up from **18**. Waiting a fixed refresh recovered only **12**. On six separate recordings the old and new readers tied at **12 of 12** focal edits. [See the two actual frames and repeat the OCR](benchmarks/desktop-demos/first-changed-text/settled/)

## The desktop chose the same four points with half the round trips

I asked a Linux VM to point to whichever of two words still looked the same after a selection changed. An image-sending controller and SDCP landed on **the same four pixels** in two different editors. The controller needed eight round trips and received 8,903 bytes of new images. SDCP checked the fresh pixels inside the VM and used four round trips and zero new image bytes. Both had already seen three setup images. [Watch the four measured moves](media/practice-demos/appearance-choice/two-editor-routes.mp4) · [Try the comparison on the original pixels](https://lucronn.github.io/sdcp/appearance-choice/) · [Check the measurements](benchmarks/desktop-demos/appearance-choice/)

Median request-to-return time went from **182 to 168 ms**. One of the four moves was 17 ms slower. Each move used the real Linux pointer. [Per-move results](site/appearance-choice/decisions.json)

## Waiting 0.20 seconds got the frog home

At 12.2 seconds both players had seen the same 244 pictures. The older player jumped because the frog’s center would fit. Its left edge missed the opening by **8 pixels**. The revised player checked both edges and waited one turn. It landed **11 pixels inside**. Two more camera frames confirmed the bay was occupied. [See the two actual landings](benchmarks/moving-lanes/transfer/departure-window/selection/landing.png) · [Watch the first different move](media/practice-demos/hidden-log/previous-pictures.mp4) · [Frame numbers and measurements](benchmarks/moving-lanes/transfer/departure-window/selection/landing.json)

I selected this player for contest practice. Across three previously unseen courses the old notebook got **2 frogs home** and the new one got **7**. On the four standard games each notebook made the same 596 moves and saw the same 596 pictures, on Mac and separately on Ubuntu. Each standard game ran for 30 seconds. [Download the selected notebook](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/sdcp-contest.ipynb) · [Check the games and rebuild the release](benchmarks/moving-lanes/transfer/departure-window/selection/)

I also launched the final download through its normal practice link. On Mac it repeated all 149 moves in a 168-point race. On a fresh Ubuntu worker one player answered **all 596 scheduled turns** in four games after executing both organizer save layouts. [Mac receipt](benchmarks/moving-lanes/transfer/departure-window/selection/workspace-race.json) · [Ubuntu receipt](benchmarks/moving-lanes/transfer/departure-window/selection/ubuntu-entry.json) · [Hosted run](https://github.com/lucronn/sdcp/actions/runs/51617465768)

## Where the log ends under the frog

The frog covered the end of the log it was riding. I lined up four earlier pictures and recovered 16 of the 18 hidden columns. Then I covered **1,372 visible patches** on three fresh courses to check the reader against the originals. It reported **24,106 correct samples**, left 590 unknown and made zero incorrect calls. The same reader struggled with scrolling desktop text. Only one moving patch qualified there. Three of its five reported ink samples were wrong. [Watch the 21-second comparison](media/practice-demos/hidden-log/previous-pictures.mp4) · [Inspect the measurements and desktop failure](benchmarks/moving-lanes/transfer/departure-window/)

In separate live games I changed how the player chooses its departure from the log. It measures the whole frog and tests whether waiting or stepping sideways would let it fit the opening. On three courses registered before play, frogs home went from **0 to 2**, **1 to 1** and **1 to 4**. On the known course the release lost with two frogs home and the revision won with five. Every pair saw identical pictures up to its first changed control. [See all eight final screens](benchmarks/moving-lanes/transfer/departure-window/outcomes.png) · [Check the inputs, seeds and counts](benchmarks/moving-lanes/transfer/departure-window/results.json)

The downloadable notebook also matched the release on all **596 moves** across four published organizer games on Ubuntu. Both versions saw the same 596 pictures and finished with the same scores. [Download the tested notebook](https://github.com/lucronn/sdcp/releases/download/hidden-log-evidence/trial.ipynb) · [Check the four-game comparison](benchmarks/moving-lanes/transfer/departure-window/ubuntu-stock.json)

## Loading the text reader while the editor is quiet

A first edit used to arrive before the host started loading its text reader. It now starts when the owner chooses to watch for text, and its subprocess only loads what it needs to read. From the edit to its verified reading in Chrome, the cold median fell from **420 to 203 ms** in one run and **435 to 190 ms** with the order reversed. All 120 edit pairs returned the same words and native pixels. On Ubuntu the new worker matched the installed OCR command on 24 of 24 editor crops. These are local browser replays of two Linux editors. [Watch one measured edit](media/practice-demos/first-edit-wait/prepare-while-watching.mp4) · [Check the timings, warm results and original pixels](benchmarks/desktop-demos/text-watch-start/)

The reverse run missed the warm response-time target. Its 95th percentile went from **53 to 58 ms**, a 9% increase. The limit was 5%. The change remains in development. [All 30 warm pairs](benchmarks/desktop-demos/text-watch-start/reversed.json)

## Where did the half-second go?

Two runs showed the same four-in-a-row picture. Both replies took about half a second and both missed two updates. I put the delay in a different place each time. In the first run, preparing the request took **453 ms** and choosing the move took **0.12 ms**. In the second, the player took **459 ms**. [Watch both waits](media/practice-demos/missed-reply-clocks/two-late-replies.mp4) · [Inspect the original timing records](benchmarks/decision-timing/missed-reply-clocks/)

Ordinary practice now keeps an **88-byte** record of the last player callback. It saves the breakdown when the next picture establishes a gap. In two clean games, the previous and revised launchers each delivered all 149 decisions and won on the same frame. [Download the practice runner](https://github.com/lucronn/sdcp/releases/download/ordinary-missed-reply-clocks/practice-source-v2.tar.gz) · [Score and compare all five canvas games](benchmarks/decision-timing/missed-reply-clocks/mac-board.json)

The public race also identified delays during active play on Ubuntu. In an unmodified four-game Mac circuit the runner used one clock file across 596 decisions. [Ubuntu racing timings](benchmarks/decision-timing/missed-reply-clocks/ubuntu-race.json) · [Mac circuit and scores](benchmarks/decision-timing/missed-reply-clocks/mac-circuit.json)

## The player remeasured two squares and reused 40 readings

At **6.20 seconds**, the player receives a fresh picture. It resizes the board rectangle, compares the pixels in each square and remeasures the colors of just **2 of 42**. The other 40 retain their verified readings. The green outlines in the replay show the two it checked again. [Watch the 18-second comparison](media/practice-demos/changed-disc-samples/read-the-board.mp4) · [Inspect the sample pixels and code](benchmarks/four-in-a-row/changed-disc-samples/board-region/)

On Ubuntu, decision CPU through the winning drop fell from **719 to 375 ms** on the dashed board and **193 to 149 ms** on a second author’s canvas board. All **298 decisions** and all **12,516 cell colors** matched. The first attempt missed its speed target on the dashed board. [First attempt](benchmarks/four-in-a-row/changed-disc-samples/) · [Mac and Ubuntu timings](benchmarks/four-in-a-row/changed-disc-samples/board-region/)

Both versions won on three fresh board setups. On the canvas board, the revised player missed three scheduled updates after the win. Four timed repeats completed every update. I kept the earlier practice default because the original delay is still unexplained. [All live outcomes](benchmarks/four-in-a-row/changed-disc-samples/board-region/live-results.json) · [Repeat timings](benchmarks/four-in-a-row/changed-disc-samples/board-region/relay-check.md) · [Practice selection and standard-game checks](benchmarks/four-in-a-row/changed-disc-samples/board-region/qualification.json)

## The first move arrived in 65 ms instead of 123

The contest player used to spend its first turn loading code for games it wasn’t playing. It now stops as soon as it recognizes the game. On two Ubuntu workers, the organizer received the first Frogger move in **65 ms instead of 123 ms** at the median. The revision caught the next camera update on both workers. The old player missed it once. All four runs got **three frogs home**. [Watch the 16-second comparison](media/practice-demos/first-matching-reader/first-reply.mp4) · [Check the original cameras and timings](benchmarks/decision-timing/first-matching-reader/)

The same change cut the first tic-tac-toe decision from **54 to 13 ms** on Mac and **106 to 31 ms** on Ubuntu. Both versions chose the same first eight moves on all three tested games. [Timing method](benchmarks/decision-timing/first-matching-reader/openings.py) · [Mac measurements](benchmarks/decision-timing/first-matching-reader/mac-cpu.json) · [Ubuntu measurements](benchmarks/decision-timing/first-matching-reader/ubuntu-cpu.json)

I selected this notebook for contest practice after both versions produced **596 identical decisions** on the four standard games on each host. Kaggle ran the private CPU notebook with the competition input and compiled all six native helpers. [Selected notebook and test evidence](benchmarks/decision-timing/first-matching-reader/selection.json) · [Private save receipt](benchmarks/decision-timing/first-matching-reader/kaggle-save.json)

## The frog missed by two pixels

On March’s river, the earlier player got **one frog home** and lost at **44.4 seconds**. Checking whether the frog’s whole body fit the doorway got **all five home in 70.4 seconds**. The player measures the frog and the moving log from the game camera before deciding when to jump. [Watch the changed decision](media/practice-demos/bay-footprint/two-pixels.mp4) · [Four paired courses](benchmarks/moving-lanes/transfer/bay-footprint/)

On a new river, June, both notebooks saw the same **512 pictures**. The earlier frog clipped the wall by **two pixels**. Waiting **0.20 seconds** let the revised frog clear it by **seven**. Both won, in **84.2 and 78.8 seconds**. April and August also tied on frogs home. The revision stays experimental. [Inspect the prediction](benchmarks/moving-lanes/transfer/bay-footprint/june-forecast.json) · [Original inputs, pictures and outcomes](benchmarks/moving-lanes/transfer/bay-footprint/results.json)

## Which parts of a game picture actually need refreshing?

Step through the frog’s next move in your browser. It gets **one whole picture, then 40 updates**. The same 41 original JPEGs totaled **3.11 MB**. Sending the changed JPEG blocks brought that down to **1.86 MB** and reproduced every pixel on the displayed canvas. My first attempt, sending changed RGB spans, used **12.78 MB**. [Rebuild a frame yourself](https://lucronn.github.io/sdcp/camera-replay/#frame-4952) · [Inspect the camera bytes and hashes](site/camera-replay/camera.json)

Try the two decoders on that page. The original processed all **760 rows** each time. The revised one processed **533 rows on average**, then updated the changed pixels. Both reproduced all 41 pictures exactly. Local time to rebuild an update dropped from **5.0 ms to 3.1 ms** at the median across six Chrome runs. [Every update and timing](benchmarks/unfamiliar-paddle/camera-storage/browser-row-timing.json)

Switch the same viewer to the brick-breaker. Its **41 different pictures went from 437 kB to 29 kB**, and the decoder needed **75 of 600 rows** per update on average. On a four-in-a-row opening all 41 pictures were identical. The viewer fetched one picture and made no further camera requests. Every displayed pixel matched on all three games. [Try the moving ball](https://lucronn.github.io/sdcp/camera-replay/?game=paddle#frame-20) · [Independent Chrome canvas checks](benchmarks/unfamiliar-paddle/camera-storage/browser-check.json)

Watch the cars on the left and the refresh regions on the right. Across 398 pairs of original Frogger pictures on Mac and Linux, the block comparison could copy **80%** of each picture from the preceding one on average. I checked against the full RGB images. It missed **zero changed pixels**. [Watch 20 seconds of the original camera and the regions](media/practice-demos/exact-game-cameras/what-changed.mp4) · [Check every frame](benchmarks/unfamiliar-paddle/camera-storage/changed-blocks.json)

Using repeatable JPEG blocks cut two ten-minute replay downloads from **1.08 GB to 31.5 MB**. Both restore every original picture and game receipt. The recorder also writes pictures during play. Its peak memory on one full camera fell from **1,020 MB to 39–41 MB**. In a separate live game the notebook repeated all **449** inputs with identical pictures. [Measurements and restore command](benchmarks/unfamiliar-paddle/camera-storage/) · [Download the original cameras in the new format](https://github.com/lucronn/sdcp/releases/tag/exact-game-cameras)

## Does waiting help on three new rivers?

On February’s course, both players received the same **764 pictures** before the release jumped and the revision waited. The release got **3 frogs home** and lost. The revision got **all 5** and won at **167.8 seconds**. On March’s course both got **1 frog home** and made all **2,999 moves** identically. [Watch all three courses side by side](media/practice-demos/fresh-river-courses/three-rivers.mp4) · [Inspect the first different moves](benchmarks/moving-lanes/transfer/decision-clock/fresh-courses/results.json)

What did the player expect that wait to buy? Stopping its replay at the decision, it projected the rightmost bay **0.60 seconds** ahead. The live camera confirmed that bay **0.60 seconds later**. Its January projection also matched the next visible landing, in the fourth bay **1.40 seconds** later. [Predicted and actual landing times](benchmarks/moving-lanes/transfer/decision-clock/fresh-courses/forecasts.json)

January ended **0 against 5**, but the released player missed an observation at 0.40 seconds. I kept that first attempt and registered a repeat before replaying either notebook. All six original games ran for ten minutes on independent Ubuntu workers. [Original endings, camera downloads and repeat conditions](benchmarks/moving-lanes/transfer/decision-clock/fresh-courses/)

The January repeat reproduced **0 against 5** and both ending times. This time both players received **all 2,999 decisions**. Their pictures matched through the first different input at **92.6 seconds**. Across three courses with complete comparisons the revision won twice and tied the released player on the third. [Every picture and control checked against the first attempt](benchmarks/moving-lanes/transfer/decision-clock/fresh-courses/january-repeat-results.json)

## What happened between two identical screenshots?

The Linux editor showed “orbit” at both checks. In between, it briefly showed “xorbit”. SDCP’s display watcher caught the change and recognized when the original letters came back. All **8 of 8** test selections had identical pixels at both ends. Each had an interruption that the two endpoint pictures missed. The watcher checked the local pixels and sent **192 bytes per reply, zero images**. [Inspect the original editor frames](https://lucronn.github.io/sdcp/word-history/#orbit-436) · [Watch the 16-second comparison](media/practice-demos/desktop-reading-history/between-two-reads.mp4) · [Native code and measurements](benchmarks/desktop-demos/between-two-reads/)

The interactive page now runs the Linux reader **in your browser**. Pick “flint” while the editor shows “orbit”. It runs the same C code on those pixels and gives you the answer. I checked all **1,320** combinations of word and recorded frame. On the shipped dashboard, twelve repeat word checks took **12.88 ms** at the median after setup. Across 20 ordinary dashboard jobs, **0 of 86** image requests fit this small single-word shortcut. [Try a different word](https://lucronn.github.io/sdcp/word-history/#orbit-420) · [Dashboard timings and eligibility](benchmarks/desktop-demos/between-two-reads/)

## The Frogger player waited a fifth of a second and won

Both players had three frogs home. At **247.6 s**, on identical pictures of the same moving log, the release jumped left. The revision waited **0.20 s**, then jumped right. Its fourth frog reached home a second after that decision. The release got **Game Over with 3 of 5 frogs**. The revision kept playing and won with **5 of 5 at 409.8 s**. Both were independent ten-minute Linux games. [Watch the log and both endings](media/practice-demos/river-decision-clock/wait-on-the-log.mp4) · [Compare the actual cameras, controls and scores](benchmarks/moving-lanes/transfer/decision-clock/)

The revision uses the logs’ measured speed and the frog’s observed landing time. Waiting costs one decision and a hop costs two. On the three 90-second Mac courses, both players finished with **1, 5 and 2 frogs** and made all 1,347 moves identically. The revision is an experimental notebook. [Download it and all eight original games](https://github.com/lucronn/sdcp/releases/tag/river-decision-clock)

## Can the player move again before the next picture?

On the same July maze, both players collected the battery at **3.85 s**. The release waited for its next picture. The revision checked the accepted key and the visible route, then confirmed each step in the following pictures. It reached the next **five squares 0.20 s earlier** and kept that lead through three floor changes. Both scored **20** in 30 seconds. My first attempt gained the same 0.20 s and gave it back on the second square. [Watch 18 seconds side by side](media/practice-demos/refill-continuation/one-move.mp4) · [Original camera readings and controls](benchmarks/maze-refill-continuation/results.json) · [Code and timing table](benchmarks/maze-refill-continuation/)

The first trial repeated all **524** released decisions on April 17 and all **449** on September 18 in separate live games. The scores tied at **224** and **150**. The revision also repeated both recordings. The selected contest notebook stays in place. [Unscored practice checks](benchmarks/maze-refill-continuation/replays.json) · [Download the two trials and original game requests](https://github.com/lucronn/sdcp/releases/tag/verified-refill-walk)

## What did the desktop reader actually see?

Pick any of 24 edits in two Linux text editors. Both sides use the same frame and the same OCR engine. The full selected area yielded the expected word **4 times**. Keeping the surrounding letters and checking where the cursor moved yielded **18**. Median local processing went from **38.7 ms to 3.1 ms**. You can inspect the original image, both readings, and all six misses. [Inspect an edit](https://lucronn.github.io/sdcp/editor-test/#edit-5) · [Watch the 16-second comparison](benchmarks/desktop-demos/first-changed-text/comparison.mp4) · [Read the measured results](benchmarks/desktop-demos/first-changed-text/controls.json)

A fresh Mac run on those same 24 changes reproduced every OCR string. The full-area reader again found 4 words and the revised reader found 18. This time the medians were **62.1 ms and 5.3 ms**. [Repeat timings for every edit](benchmarks/desktop-demos/first-changed-text/repeat.json)

## What did the same GPT model see?

The comparison now shows what GPT asked the car to do on every turn. On turn nine it gave the same instruction to coast for 100 frames. The screenshot was 6,837 bytes and the reply took **2.23 seconds**. The car, stripe and obstacle measurements took 332 bytes and the reply took **1.14 seconds**. Five of the twelve pairs requested exactly the same controls. In eight later live races the two approaches each won two pairs, with total points favoring screenshots **274 to 237**. [Inspect turn nine](https://lucronn.github.io/sdcp/road-test/#turn-9) · [Check every public reply](site/road-test/turns.json) · [Eight live scores](benchmarks/held-out-racing/)

Pick any of the twelve racing turns. The left side shows the original screenshot. The right draws the car, sampled lane stripe, obstacles and pickups from the exact numbers sent to GPT-6.2 Sol. You can open the raw numbers and see both reply times. With a 1.5-second cutoff the same model was on time **2 of 12** times with screenshots and **9 of 12** with SDCP. Each approach won one of four separate live races. [Inspect all twelve paired inputs](https://lucronn.github.io/sdcp/road-test/) · [Turn-by-turn timings](benchmarks/matched-turns.csv) · [Watch the live race](media/same-model-race.mp4)

## Rechecking 149 moves in three seconds

A live maze took **48.35 seconds on Mac**. I recorded the exact requests the game sent, then started the earlier notebook twice. It repeated all **149 moves in 2.63 and 3.32 seconds**. On Ubuntu a live game took **88.17 seconds** and both rechecks finished within **4.55 seconds**. These timings include starting and stopping each notebook. [Watch the 16-second comparison](media/practice-demos/recorded-requests/check-two-players.mp4) · [Mac and Ubuntu timings](benchmarks/submission-output/recorded-requests/)

On four-in-a-row the two notebooks agreed through move 16. Replay stopped on move 17 after **1.44 seconds**, with the same picture and the same two choices that I found in separate live games. Giving compression a longer history cut the maze recording from **286.1 MB to 35.4 MB**. Every request byte survived. [Check the first different move](benchmarks/submission-output/recorded-requests/mac-board.json) · [Download the original observations](https://github.com/lucronn/sdcp/releases/tag/recorded-organizer-requests)

On the full-length Ubuntu maze, the live player reached **6:14.85 of 10:00** before its wall-time limit. Two fresh notebooks matched all **1,874** recorded replies in **39.08 and 39.86 seconds**. The organizer recorded 1,873 applied replies. The final reply had no application receipt. [Full clock, pictures drawn and last turn](benchmarks/submission-output/recorded-requests/ubuntu-full-maze.json) · [Native Ubuntu receipts](https://github.com/lucronn/sdcp/releases/download/recorded-organizer-requests/ubuntu-maze-receipts.tar.gz)

## How long does the first click take?

The four-in-a-row player used to prepare handlers for other games before looking at its board. I moved one check. On 12 fresh starts per version, the first canvas decision went from **38 to 27 ms**. In the three live starts per player, the organizer received the first click in **82.7 ms** with the previous player and **45.1 ms** with the revision, at the median. [Watch the clocks and the game](media/practice-demos/disc-opening/first-click.mp4) · [Code and every recorded launch](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/opening-latency/)

The revision won **4 of 4** practice games and answered **596 of 596** scheduled turns. One baseline was interrupted after 21 replies and repeated from the same seed. Its partial timing record is public. [Live results](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/opening-latency/live.json) · [Interrupted baseline](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/opening-latency/interrupted.json)

I selected this notebook after it repeated all 596 stock controls and game pictures on each of Mac and Ubuntu. Both Linux save layouts passed. Kaggle also ran the exact release as a private CPU notebook. [Selected download](https://github.com/lucronn/sdcp/releases/tag/pictured-disc-opening) · [Mac](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/opening-latency/mac-stock.json) · [Ubuntu](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/opening-latency/ubuntu-stock.json) · [Unscored Kaggle save](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/opening-latency/kaggle-save.json)

## The move that turned a draw into a win

At **3.4 seconds**, two contest notebooks saw the same sixteen discs. The old player clicked column 2 and eventually drew. The revised player spent **52 ms** on its reply and chose column 5, the only move that guaranteed a win. It finished with four dark discs across at **7.3 seconds**. I changed two search limits after studying the earlier draw. [Watch both games, paused at move 17](media/practice-demos/disc-endgames/winning-drop.mp4) · [Camera pictures, code and independent referee](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/)

Both versions also beat a second author's opponent and found the best first move on all 288 endgames. In the first comparison the old player missed one scheduled turn against the second opponent. The revised player answered all 149 turns in each game. [All four first attempts](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/live.json) · [Registered timing repeat](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/repeat.md)

The reversed-order repeat reproduced the draw and the win at the same times. On the second opponent the revised player also won, but missed frame 8 on its opening move. I kept the previous default. [Repeat outcomes](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/repeat.json) · [Opening timing](benchmarks/four-in-a-row/forced-wins/seventeenth-drop/opening.json) · [Trial download](https://github.com/lucronn/sdcp/releases/tag/pictured-winning-disc)

## Finding the win nine drops ahead

I gave both four-in-a-row players 240 legal endgames. The previous player kept the best available result on **227**. The revised player kept it on **all 240**. On one board the old move allowed a draw. The new move guaranteed a win within nine drops, even with the best defense. Two separate referees can replay every legal choice. [Watch the 19-second side-by-side](media/practice-demos/disc-endgames/forced-win.mp4) · [Boards, source and reproduction](benchmarks/four-in-a-row/forced-wins/)

Against the two outside opponents, both versions still drew one game in 8.6 seconds and won the other in 3.35. The improvement showed up on the generated endgames. [Live camera results](benchmarks/four-in-a-row/forced-wins/live.json) · [Original game recordings and receipts](https://github.com/lucronn/sdcp/releases/download/pictured-disc-endgames/four-original-games.tar.zst)

I selected the revised notebook after it repeated all **596** public-game moves on both Mac and Ubuntu. Kaggle ran all 26 cells and built all six helpers on its private CPU save. [Selected download](https://github.com/lucronn/sdcp/releases/tag/pictured-disc-endgames) · [Mac checks](benchmarks/four-in-a-row/forced-wins/mac-stock.json) · [Ubuntu checks and both save layouts](benchmarks/four-in-a-row/forced-wins/ubuntu-stock.json) · [Kaggle receipt](benchmarks/four-in-a-row/forced-wins/kaggle-save.json)

## Checking two contest players on one live game

I added a way to run two released players on the same game camera. Only the first plays. The second sees the same pictures and last move, then records what it would do. On the Mac, two separate maze runs took **99.1 seconds**. One shared run took **57.4 seconds**. On Ubuntu it went from **168.1 to 84.5 seconds**. On each machine all 149 decisions and pictures agreed with the separate games. Each game drew 600 frames. [Watch the 16-second comparison](media/practice-demos/live-notebook-comparison/comparison.mp4) · [Timing records and code](benchmarks/submission-output/live-notebook-comparison/)

I also tried a pair that disagrees. At **0.2 seconds** on an empty four-in-a-row board, one clicked the center column and the other waited. Two independent games confirmed those decisions. After the split, only the driving player's result counts. [First different move and independent checks](benchmarks/submission-output/live-notebook-comparison/mac-board-comparison.json)

## Four public games on Kaggle and two Linux machines

The notebook selected at launch, `pictured-column-player`, completed the ten-minute qualification in **1/4 games on Kaggle**, **1/4 on ARM Linux** and **1/4 on x86 Linux**. The three machines ran the organizer’s clocks. A qualifying game needed 600 seconds, 12,000 displayed frames and at least 99% of scheduled replies. These were unscored practice runs. [Kaggle game pictures](benchmarks/submission-output/kaggle-practice/kaggle-practice.mp4) · [All clocks and decisions](benchmarks/submission-output/kaggle-practice/comparison.json) · [Download the originals](https://github.com/lucronn/sdcp/releases/tag/kaggle-public-games-20261224)

| Game | Kaggle seconds | ARM seconds | x86 seconds |
| --- | ---: | ---: | ---: |
| Off Line | 600.0 | 600.0 | 600.0 |
| Blarglike | 272.9 | 423.0 | 291.6 |
| Cavebots | 291.8 | 469.6 | 293.2 |
| Asteroid Capitalist | 298.9 | 402.3 | 332.7 |


## Frogger makes the same 1,344 moves with less CPU

To check a hop, the previous player decoded all 174,800 pixels in the game picture. The new player can read a 29 × 53 patch around the frog. It also remembers each visible traffic lane once per picture. On three recorded courses it made all **1,344 of the same moves**, using **12.8% less decision CPU on Mac and 12.4% less on Ubuntu**. Every pixel in all 530 hop checks matched a full decode. [Watch the game and the actual crop](media/practice-demos/traffic-history/hop-evidence.mp4) · [Mac and Ubuntu measurements](benchmarks/moving-lanes/transfer/traffic-history/hop-region/) · [See the pixel checks](benchmarks/moving-lanes/transfer/traffic-history/hop-region/pixels.json)

I played both notebooks on a fresh course as well. Both reached bay 5 at 44.15 seconds on the Mac. On Ubuntu both also picked up bay 4 along the way. The frog takes the same amount of time to get across. I selected the new notebook after it repeated all 596 moves in the four standard games on each machine and passed both Kaggle save layouts. [Original game cameras](https://github.com/lucronn/sdcp/releases/tag/hop-camera-evidence) · [Download the player](https://github.com/lucronn/sdcp/releases/tag/pictured-hop-player) · [Selection record](benchmarks/moving-lanes/transfer/traffic-history/hop-region/selection.json)

## Reading the whole word when one letter changes

I replayed 24 edits from two Linux text editors. Ordinary OCR got the whole 256 × 256 selection from the right frame and found the expected word **4 times in 24**. SDCP kept the printed line around the change and used cursor movement to separate the word from the vertical stroke. It found the word **18 times in 24**. Median local processing fell from **38.7 ms to 3.1 ms**. [Watch the same edit side by side](benchmarks/desktop-demos/first-changed-text/comparison.mp4) · [Three-way timing comparison](benchmarks/desktop-demos/first-changed-text/controls.json)

The older change watch read only the altered pixels and got 0/24 whole words. The new reader got all 12 additions and missed six deletions. Sometimes the first picture after Backspace still shows the old word. Both watch formats requested the same two native revisions. This was a local replay of real Mousepad and GNOME Text Editor captures. [Every reading and miss](benchmarks/desktop-demos/first-changed-text/holdout.json) · [Implementation and reproduction](benchmarks/desktop-demos/first-changed-text/) · [Issue 192](https://github.com/lucronn/sdcp/issues/192)

## A picture from the race before it finishes

On a 65-second Mac race, the new practice recorder delivered its first verifiable game update 18 seconds after launch, with 65 seconds of wall time left. The one-minute picture showed 350 points. I ran the same road again with reporting off. All 324 decisions and their camera images matched, and both runs ended at 378 points. [See the one-minute picture](benchmarks/submission-output/kaggle-practice/off-line-at-one-minute.jpg) · [Check the arrival clocks](benchmarks/submission-output/kaggle-practice/minute-check.json) · [Originals from both games](benchmarks/submission-output/kaggle-practice/minute-evidence.tar.gz)

## Kaggle ran the selected contest notebook

I started a ten-minute test of each public game on Kaggle and on two Linux machines. A fresh Ubuntu runner compared the archived Kaggle upload with the released player. All 26 player cells, 75 runtime files and 102 public file hashes matched. [Public practice notebook](https://github.com/lucronn/sdcp/releases/tag/kaggle-public-games-20261224) · [Independent source check](https://github.com/lucronn/sdcp/actions/runs/51537418669) · [Linux game jobs](https://github.com/lucronn/sdcp/actions/runs/51536432367) · [Game clock updates](https://github.com/lucronn/sdcp/issues/94#issuecomment-8025051507)

Kaggle completed private version 1 with the competition data attached. I downloaded that version and checked all **26 code cells** against the selected release. Its output included **six compiled helpers** and an **853-byte submission.parquet** with one row, `placeholder` scored `0.0`. That is the expected result of saving a notebook before a scored competition run. [Kaggle save receipt](benchmarks/submission-output/kaggle-save/hosted.json) · [Original Parquet](benchmarks/submission-output/kaggle-save/hosted-submission.parquet)

Kaggle’s CLI converted the 957,370-byte notebook into an 824,951-byte upload, preserving every cell. An independent Ubuntu runner executed that upload with Jupyter and the public SDK. The files had identical columns and values. Kaggle wrote 853 bytes and Ubuntu wrote 937. The first Ubuntu check was missing the JPEG helper. After adding the JPEG development package, all six compiled there as well. [Ubuntu comparison](benchmarks/submission-output/kaggle-save/ubuntu.json) · [First Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51533112349) · [Reproduce the save](benchmarks/submission-output/kaggle-save/)

## Four in a row against two independent computer opponents

The previous notebook skipped every turn on two unfamiliar boards. The trial filled the first board for a draw in **8.6 seconds of game time**, then beat a second author’s offline opponent in **3.35 seconds**. The game showed four red discs across the second row from the bottom. Each of the trial’s 29 drops matched an accepted click and a later game picture. [Watch both boards](benchmarks/four-in-a-row/four-in-a-row.mp4) · [All six game records](benchmarks/four-in-a-row/games.json)

The first run of the second game stopped after one red disc. Its page referenced an external script. With the exact script served locally, the frozen notebook and the computer finished the round. Each notebook answered all 149 turns in each of the three comparisons. [Qualification](benchmarks/four-in-a-row/qualification.json) · [Rebuild the games](benchmarks/four-in-a-row/) · [Original camera archive](https://github.com/lucronn/sdcp/releases/download/column-game-trial/column-games.tar.zst)

The released notebook repeated all **596 moves** the previous player made across the four organizer games on both Mac and Ubuntu. A fresh Ubuntu machine installed it from the public project link, answered all **596 turns** and wrote a valid submission file in each of the two supported Kaggle directory layouts. I selected the notebook that drew the first game and won the second. [Mac games](benchmarks/four-in-a-row/mac-stock.json) · [Ubuntu games and saves](benchmarks/four-in-a-row/ubuntu-stock.json) · [Release decision](benchmarks/four-in-a-row/selection.json) · [Fresh public download](benchmarks/four-in-a-row/public-rehearsal.json)

## The maze player gained 123 points in the full ten-minute game

The notebook selected at the start of the test held **9,102** points on the January maze. The candidate held **9,225**. Each answered all 2,999 scheduled moves and drew 12,000 game frames. With 123 nutrients each, they reached floors 74 and 75. These are practice scores read from the screen. The public kit returned no score reading and saved 0 for both. [Watch the two notebooks](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/maze-finish.mp4) · [January scorecard](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/native/repeat/january/scores.json)

Across six boards the candidate won 4, tied 2 and lost 0. On Ubuntu, the confirmed score went from 360 to 408 in May and 416 to 442 in November. On the previously unused March board it went from 384 to 408. With 2.4 seconds left, the candidate turned right where the selected player went up. Both had 24 nutrients. The candidate reached floor 17 and the selected player finished on floor 16. I selected the combined maze notebook after it completed the four standard games and both Kaggle save layouts. [Six boards and reply clocks](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/) · [Original games](https://github.com/lucronn/sdcp/releases/tag/maze-warm-flower-trial)

The first 42 moves and game pictures in the current Mac run matched two older recordings. At 8.4 seconds its reply took 427 ms. The older replies took 11 and 9 ms. [First 42 moves](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/matched-opening.json)

Both notebooks answered all 596 turns of the four-game circuit on each system. On the three games outside the maze, every move matched. A fresh Ubuntu install of the public download answered all 596 turns and wrote both contest save layouts. The first Ubuntu checker failed after play. I recovered its original scores and fixed the reader lookup before repeating the check. [Mac games](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/mac-stock.json) · [Ubuntu games and saves](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/ubuntu-stock.json) · [First Ubuntu run](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/ubuntu-stock-first.json) · [Public-download rehearsal](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/public-rehearsal.json)

## Two ten-minute maze runs added 1.79 MB to an existing recording

Saved on its own, the new pair takes **510.3 MB**. The recorder found 4,710 of 4,714 picture files in an earlier recording and saved the 4 new ones alongside both turn logs. Keeping the earlier 511.2 MB archive brought the additional storage to **1.79 MB**. I rebuilt the standalone recording and checked every picture and both players’ original records. On a machine starting from scratch, the base and the small file together take 513.0 MB. [Rebuild the recording](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/STORAGE.md) · [Sizes and files](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/native/first/january/storage.json)

## A right turn with 2.4 seconds left earned one more floor

On a previously untested maze, both notebooks saw the same screen with 2.4 seconds left. The current player went up. The candidate went right and reached floor 17. Both had 24 nutrients, so the extra floor took the score from **384 to 408**. [Watch both moves](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/march-finish.mp4) · [Check the score and original pictures](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/native/first/march/scores.json)

Both players answered all 599 turns. I read the original public recording twice to verify the scores. Both players answered all 599 turns in the August repeat. The current notebook scored 504 and the candidate scored 504. [Five Ubuntu scorecards](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/ubuntu.json) The six-board comparison is complete. [Replay measurement](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/early-reader/march-replay.json) · [Follow the comparison](https://github.com/lucronn/sdcp/issues/189)

## The racer kept its 670-point finish and recovered the points lost on two roads

On the road where the selected driver scored 635 and crashed five times, the new driver scored **670 without crashing**. At 19.8 seconds it saw a refill eight sideways steps away and turned right. [Watch the comparison](benchmarks/racing-health/straight-refill-detour/straight-refill.mp4) · [Check the pictured path](benchmarks/racing-health/straight-refill-detour/geometry.json)

The previous experiment scored 674 on one road and 598 on another. Requiring a clear path to a visible refill brought them back to **680 with no crashes** and **612 with one crash**. The three new races matched all 1,797 moves and 7,188 pictures in their respective earlier recordings. On Mac both drivers scored 666 without crashing. [Compare the new and earlier races](benchmarks/racing-health/straight-refill-detour/matched-finishes.json)

On eight previously unseen roads both drivers made the same **4,792 moves**, received the same **19,168 pictures** and scored **5,479 points** each. On the new roads the driver checked a possible extra sideways step on 271 decisions. None had a refill on arrival. I kept the current contest notebook. The candidate needs to improve at least one previously unseen road to qualify. [All twelve roads](benchmarks/racing-health/straight-refill-detour/) · [Race data](https://github.com/lucronn/sdcp/releases/tag/racing-straight-refill)

## Checking 38 races without unpacking 91,795 files

The race score checker used to unpack both drivers’ recordings to find 33 finishes. It now reads the original turn logs, opens only the referenced pictures and checks the printed scores. On the same 19 roads, the check went from **33.7 to 2.45 seconds on Mac** and **9.09 to 3.87 seconds on Ubuntu**. [Watch the score appear](benchmarks/racing-health/one-extra-detour-tick/one-more-detour-tick.mp4#t=9.6) · [Mac timings](benchmarks/racing-health/streamed-scorecards/mac.json) · [Ubuntu timings](benchmarks/racing-health/streamed-scorecards/ubuntu.json)

The largest extracted race took **40.3 MB** on disk. The new reader wrote **zero temporary files**. Across 60 races from two studies it reproduced all 63 score appearances, their frame numbers and both score sheets pixel for pixel. [Rebuilt scores](benchmarks/racing-health/streamed-scorecards/reconstructed.json) · [Reproduce the measurement](benchmarks/racing-health/streamed-scorecards/)

## The racer chose its own way through the five-crash road

On the same two-minute Ubuntu road, the selected driver scored **635** and crashed five times. The new driver scored **670** without crashing. At 19.8 seconds a partly filled row in the health meter gave it 50 ms more to spend off the green stripe. It chose to turn right. [Watch the turn](benchmarks/racing-health/one-extra-detour-tick/one-more-detour-tick.mp4#t=0.1) · [See the finish](benchmarks/racing-health/one-extra-detour-tick/one-more-detour-tick.mp4#t=27.6) · [Check the turn](benchmarks/racing-health/one-extra-detour-tick/measurements.json)

The new live driver reproduced all 599 moves and all 2,396 pictures from the earlier 670-point Ubuntu race where I had supplied the right turn once. On Mac both drivers finished with 666 points and no crashes. [Independent recordings](benchmarks/racing-health/one-extra-detour-tick/related-cameras.json)

On 15 of 16 new roads both drivers made the same moves. On the remaining road the candidate scored **598** to the selected driver’s **612** and crashed four times instead of once. Across all sixteen the total fell from **10,604 to 10,590**. The planner had the extra 50 ms available at least once on every new road, on 772 of 9,584 decisions in total. On another road the selected car finished with 680 points and no crashes. The candidate crashed at 39.05 seconds and scored 674 across two lives. I kept the current contest notebook. [Watch the reference road](benchmarks/racing-health/one-extra-detour-tick/one-more-detour-tick.mp4#t=32.4) · [Nineteen-road comparison](benchmarks/racing-health/one-extra-detour-tick/) · [Download the original races](https://github.com/lucronn/sdcp/releases/tag/racing-one-extra-detour-tick)

## A more precise health meter bought one point in eight races

On eight new practice roads, the selected driver scored **5,381** and the new one scored **5,382**. Four scores rose, two fell and two tied. On a reference road the selected driver finished without a crash, the new driver crashed once. I kept the current contest notebook. [Watch the comparison](benchmarks/racing-health/fractional-car-health/health-reader.mp4#t=0.1) · [Eight-road scoreboard](benchmarks/racing-health/fractional-car-health/health-reader.mp4#t=50.5) · [Eleven-road measurements](benchmarks/racing-health/fractional-car-health/measurements.json)

I changed how the racer reads the partly blue row in its health indicator. Mac and Ubuntu disagreed on 41 of 599 moves, down from 313. Both still crashed five times on the original road and scored 618. Agreement was the easy part. [Both cameras](benchmarks/racing-health/fractional-car-health/mac.json)

I tried the reading in two places separately. Changing how much a pickup was worth reproduced all 599 moves of the 618-point run. Changing how far the car could leave the stripe bought 50 milliseconds before each crash and raised its total from 635 to 639. [Watch the two drivers](benchmarks/racing-health/fractional-car-health/health-reader.mp4#t=13.2) · [Detour-only controls](benchmarks/racing-health/fractional-detour-budget/measurements.json) · [Pickup-only controls](benchmarks/racing-health/fractional-pickup-value/measurements.json) · [Original recordings](https://github.com/lucronn/sdcp/releases/tag/racing-fractional-health)

## Eleven pixels sent the racer the other way

Same notebook, same road, same first 98 moves. At 19.80 seconds the Ubuntu car turned left and the Mac car turned right. I traced the difference to **one row of 11 pixels** in the car’s health indicator. Swapping just that row reversed both decisions in replay. [Watch the cameras](benchmarks/racing-health/break-the-five-crash-loop/earlier-escape.mp4#t=0.1) · [See the eleven pixels](benchmarks/racing-health/break-the-five-crash-loop/first-turn/eleven-pixels.png)

I gave the Ubuntu driver the Mac’s right turn once, then let it drive. **Five crashes became zero.** The best life rose from 114 to 670 points. The score resets after a crash, so the two-minute total went from **635 to 670**. The Mac finished the same road at 666. [Watch the one-turn test](benchmarks/racing-health/break-the-five-crash-loop/earlier-escape.mp4#t=13.3) · [Original controls and scores](benchmarks/racing-health/break-the-five-crash-loop/first-turn/measured-turn.json) · [Both hosts](benchmarks/racing-health/break-the-five-crash-loop/mac-evidence.json)

I also tested a turn the driver could choose on its own when it saw an orange square. That cut crashes from five to one. It banked 143 points on its first life and 501 on its second, for **644 total**. On eight new roads it made exactly the same 4,792 moves as the selected driver. I kept the current contest notebook. [Watch the driver choose its turn](benchmarks/racing-health/break-the-five-crash-loop/earlier-escape.mp4#t=19.5) · [All eleven paired roads](benchmarks/racing-health/break-the-five-crash-loop/measurements.json) · [Race recordings](https://github.com/lucronn/sdcp/releases/tag/racing-shallow-escape)

A fractional health reading gave **49.2% on Ubuntu and 49.3% on Mac** for the disputed picture. Both archived decisions then turned right. This reader has been tested on that pair of pictures. [Readings and replayed moves](benchmarks/racing-health/break-the-five-crash-loop/first-turn/fractional-fill.json)

## The racer found the 50 ms turn on its own

The racer saw the orange corner and held right for one extra tick. On the road that prompted the change, its first life went from **313 to 346 points**, and its first crash moved from **55.40 to 61.25 seconds**. Over two minutes it crashed once instead of twice. [Watch the side-by-side](benchmarks/racing-health/one-more-outward-tick/corner-driver.mp4#t=0.1) · [Recorded turns and scores](benchmarks/racing-health/one-more-outward-tick/measurements.json)

On eight new roads, both versions made the same **4,792 decisions** and received the same **19,168 pictures**. Both finished the clean reference road at 680 points. I kept the current contest notebook. [Road-by-road comparison](benchmarks/racing-health/one-more-outward-tick/) · [Original race recordings](https://github.com/lucronn/sdcp/releases/tag/racing-outward-corner)

On one new road, the car crashed five times, exactly 21.60 seconds apart. It earned 114 points each time. Its last 20 steering decisions repeated before every crash, and the right turn was scheduled for 50 ms after impact. The next test is whether turning earlier gets the car through. [Watch the first and fifth crashes together](benchmarks/racing-health/one-more-outward-tick/corner-driver.mp4#t=20.2) · [Five approaches and their accepted keys](benchmarks/racing-health/one-more-outward-tick/repeated-approach.json)

## One 50 ms tap bought the racer 5.85 seconds

At 54.80 seconds I changed one down tap to a second tap right. The first crash moved from **55.40 to 61.25 seconds**, and the car’s score went from **313 to 346**. The driver chose every move after that tap and finished the two-minute road with one crash instead of two. [Watch both cars](benchmarks/racing-health/two-crashes-on-606925/earlier-right-turn.mp4#t=0.1) · [Check the scores and clocks](benchmarks/racing-health/two-crashes-on-606925/measurements.json)

On the second life I tried moving two existing right taps 100 ms earlier. That bought **0.30 seconds and one point**, from 284 to 285. The first attempt missed an opening turn, so I saved it and repeated the race. [Printed scores](benchmarks/racing-health/two-crashes-on-606925/scorecards.png) · [All four recordings](https://github.com/lucronn/sdcp/releases/tag/racing-606925-steering)

I then asked whether the driver could recognize the first turn from the car and the orange obstacle on its screen. Across **6,589 recorded decisions on 11 roads**, the rule picked out that one turn. It reproduced all 599 moves from the improved race. I kept the current contest notebook. The next test is a fresh road where the rule changes a turn. [Camera rule and road-by-road check](benchmarks/racing-health/two-crashes-on-606925/other-roads.json)

## Opening the image reader before the first maze move

I moved the image reader’s setup to before the game clock starts. Across three paired maze openings, the first decision was 43% shorter on Mac and 42% shorter on Ubuntu. The full wait for that move was 22% shorter on Mac and 20% shorter on Ubuntu. [Watch the two hosts](benchmarks/decision-timing/ordinary-practice/maze-opening/first-maze-reply.mp4#t=0.1) · [Check the timings](benchmarks/decision-timing/ordinary-practice/maze-opening/result.json)

With the timing recorder switched off, the first reply went from 10.5 to 9.0 ms on Mac and from 30.9 to 26.1 ms on Ubuntu. The change passed the two-host timing test. I selected this notebook for contest practice after both players made the same 596 moves across all four standard games on each host. Ubuntu also passed both notebook save layouts. [Mac games](benchmarks/decision-timing/ordinary-practice/maze-opening/mac-stock.json) · [Ubuntu games and saves](benchmarks/decision-timing/ordinary-practice/maze-opening/ubuntu-stock.json) · [Release decision](benchmarks/decision-timing/ordinary-practice/maze-opening/qualification.json) A fresh Ubuntu runner installed the selected download, rebuilt it byte for byte, answered all 596 turns across four standard games and verified both save layouts. [Public rehearsal](https://github.com/lucronn/sdcp/actions/runs/51490747646) [Original cameras and clocks](https://github.com/lucronn/sdcp/releases/tag/maze-opening-clocks) · [Test conditions](benchmarks/decision-timing/ordinary-practice/maze-opening/)

## The maze player repeated all 2,999 moves on a second Mac

With one second left, the player reached **9,225**. On its last move it took the stairs to floor 76 and the score rose to **9,348**. Two Macs recorded the same picture and move on every one of the **2,999** turns. The replay shows those closing decisions alongside an earlier player that headed straight for the stairs. [Watch the January finish](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/january-final.mp4#t=0.1) · [Compare the two candidate recordings](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/january-repeats.json)

The current contest entry held **9,102** in both games. It missed five turns in the first game and three in the first second of the dedicated repeat. January required every turn from both players, so I kept the current download. The new player still finished one floor higher on the May and November practice boards on both Mac and Ubuntu. [Release decision](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/qualification.json) · [Dedicated Mac scorecard](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/mac-january.json) · [All dated games](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/)

## One slow reply shifted the last 808 maze decisions

The contest entry took **984 ms** to answer a picture that the earlier control answered in **27 ms**. Five turns went missing. After that, the two recordings looked different at the same game time. Shift one camera by exactly one second and all **808** final pictures and moves line up. [Watch the 22-second replay](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/january-first-attempt/five-missing-turns.mp4#t=0.1) · [Check the alignment](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/january-first-attempt/gap-alignment.json)

The new maze player answered all **2,999** turns and held **9,225** points. Its final decision showed **9,348**. The local control held **9,102** with five missing turns, so I’m using the registered dedicated Mac repeat for the release decision. Storing the new player’s recording added **13.5 MB** of picture data. [Scores, recordings and timings](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/january-first-attempt/) · [Dedicated Mac repeat](https://github.com/lucronn/sdcp/actions/runs/51480276992)

## Checking a ten-minute maze with 22 MB of temporary pictures

I reran the score check on the January recording that originally gave the stair-first player **9,225** to the contest entry’s **9,102**. The verifier read all 2,375 distinct pictures directly from the compressed recording. It kept 55 full pictures on disk to check the opening walls, the first different move and the finish. Temporary picture data fell from **1.11 GB to 22.3 MB**. The complete scorecard matched the earlier one. [Watch the January finish](benchmarks/maze-control-clock/last-stairs/last-five-seconds.mp4#t=0.1) · [Measured storage](benchmarks/maze-control-clock/last-stairs/current-notebook/archived-january-storage.json) · [Run the check](benchmarks/maze-control-clock/last-stairs/current-notebook/#checking-the-original-archives-on-a-small-disk)

## The maze player took the extra flower and still made the stairs

With five seconds left, the new player counts the steps to a flower and then to the exit. On the October board it kept the flower and matched the current contestant at **300**. On two fresh Mac boards it climbed one floor higher, finishing **408–384 in May** and **442–416 in November**. All three games finished. [Watch the three players side by side](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/three-maze-players.mp4#t=0.1) · [Game-by-game scores](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/mac-results.json)

Six Ubuntu games reproduced all three Mac scores using the public downloads. Across the three Mac games, the new recordings reused 1,373 pictures from the controls. Saving the remaining 32 pictures and the three action logs took **7.52 MB**. [Ubuntu scores](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/ubuntu-results.json) · [Reconstruct the original recordings](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/mac-deltas.json) · [Follow the release tests](https://github.com/lucronn/sdcp/issues/181)

August finished **504–504**, with identical decisions and pictures on all 599 turns. The candidate completed all four stock games on Ubuntu and passed 775 installed tests. The ten-minute January comparison is the remaining score check before choosing a contest entry. [August scorecard](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/mac-august.json) · [Four-game results](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/stock-qualification.json) · [January runs](https://github.com/lucronn/sdcp/issues/181#issuecomment-8015439817)

The second player in a November replay used **8.9 MB** of additional picture data. An independent copy used **214.6 MB**. Sharing 455 identical pictures kept the full recording and reproduced the same scores. [Storage measurement](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/capture-storage.json)

## Four seconds changed the winner on the October maze

At 116 seconds, the player that rushed upstairs led **285–266**. Both games stopped early in the original test. When the current contest notebook played the full two minutes on the same October board, it picked up one more flower, took the stairs at 117 seconds and reached **300**. The stair-first player peaked at **285**. Both completed all 599 decisions. [Watch the 26-second replay](benchmarks/maze-control-clock/last-stairs/current-notebook/one-more-flower.mp4#t=0.1) · [Scores on the original game pictures](benchmarks/maze-control-clock/last-stairs/current-notebook/mac-october.json) · [Next maze tests](https://github.com/lucronn/sdcp/issues/181)

Rushing upstairs worked on the two new boards. The last screens showed **408–384 in May** and **442–416 in November**. All three comparisons repeated on Ubuntu with the same outcomes as the Mac. The stair-first player missed its October target, so I kept the current contestant. A third player now checks whether it can pick up a flower and still reach the exit in time. [All 12 practice games](benchmarks/maze-control-clock/last-stairs/current-notebook/completed-pairs.json) · [Flower-then-stairs route calculation](benchmarks/maze-control-clock/last-stairs/current-notebook/flower-then-stairs/)

## The racer made the same decisions with less CPU time

The score digits and fuel refills are both blue. On eight recorded races, the driver could rule out a refill under the digits on 4,768 of 4,772 checks. Skipping the full search in those cases cut the CPU time for all 4,792 decisions by **3.1% on an Apple M4** and **3.6% on Ubuntu x86-64**. Every steering decision and every refill mask matched the original. [Watch the 27-second comparison](benchmarks/racing-health/score-strip-shortcut/reading-the-score.mp4#t=0.1) · [Timing on both hosts](benchmarks/racing-health/score-strip-shortcut/)

On two new two-minute roads, both notebooks scored 658 and 662. All 1,198 steering replies and 4,792 camera frames matched. I selected the faster notebook for contest practice. [Native road scores](benchmarks/racing-health/score-strip-shortcut/fresh-roads.json) · [Original notebooks and recordings](https://github.com/lucronn/sdcp/releases/tag/racing-score-strip-shortcut)

## Six blue pixels changed the racer’s next move

At 22.4 seconds on road 242189, I replayed the same decision on both game cameras. Removing six blue pixels changed the car’s first move from waiting to tapping up. Putting just those six back restored the wait. The refill-only car finished at 655, one point ahead of its control. [Watch the 46-second replay](benchmarks/racing-health/refill-only-panel/six-blue-pixels.mp4#t=0.1)

Across eight two-minute roads, the unfiltered driver scored **5,286 with no crashes**. The refill filter scored **4,989 with one crash**, winning one road and losing seven. I counted the best life on each road and kept the current contest download. The unfiltered driver scored 672 on road 601194 for the third time. The refill-only driver first changed its steering at five seconds and finished at 661. The earlier filter for both refills and obstacles scored 668. [Road-by-road scores and first turns](benchmarks/racing-health/refill-only-panel/) · [Native recordings](https://github.com/lucronn/sdcp/releases/tag/racing-refill-only-panel)

On 820648, filtering only refills repeated the combined filter’s 390-point crash at 71.1 seconds. The two notebooks differed on only 1 of 599 replies across the whole race. The obstacle-only car finished cleanly at 648. [Both crash roads](benchmarks/racing-health/refill-only-panel/crash-comparison.json) · [Speed test on the selected notebook](https://github.com/lucronn/sdcp/issues/180)

## Ignoring small patches of color cost the racer 408 points

Two recordings of the same road showed slightly different colors. At 13 seconds, 13 orange pixels were enough to send the same driver left in one recording and up in the other. I tried ignoring small patches of color. Both recordings then gave the same steering at 13.0 and 23.8 seconds. [Watch the pixels and native races](benchmarks/racing-health/stable-racing-edges/edge-filter.mp4#t=0.1)

Across eight two-minute practice races, the earlier experimental driver scored **5,286 points with zero crashes**. The filtered driver scored **4,878 with two crashes**, losing on seven roads and tying on one. Each road counts the best score on a single life. I kept the existing contest download. [Every pictured score](benchmarks/racing-health/stable-racing-edges/) · [Original game recordings and notebook](https://github.com/lucronn/sdcp/releases/tag/racing-stable-edges)

On road 242189, the car with both filters crashed at **104 points**. Filtering obstacles alone reproduced every move through that crash. Both cars reached 547 after restarting. Filtering only refills finished cleanly at **655**, one point ahead of the unfiltered car. [Watch the four filter settings](benchmarks/racing-health/stable-racing-edges/which-filter.mp4#t=0.1) · [Separate tests on road 242189](benchmarks/racing-health/stable-racing-edges/split-results.json) · [Next test on the seven remaining roads](https://github.com/lucronn/sdcp/issues/179)

## Eight racing scores matched the forecast. Seven races matched every picture.

I used earlier recordings to predict the scores on eight familiar roads. I published the predictions, then let the camera-only driver race. It hit all eight. Seven runs also matched every steering decision and game picture. On road 601194, the very first picture differed. The car made five different decisions, the first at 13 seconds, and still finished at 672. [Watch the two cameras](benchmarks/racing-health/shorter-sideways-driver/eight-road-replay.mp4#t=0.1) · [Predictions published before the races](https://github.com/lucronn/sdcp/blob/30f45e34/benchmarks/racing-health/shorter-sideways-driver/expected-paths.json)

Across eight two-minute races, the current contest driver scored **4,747 points and crashed twice**. The earlier experiment scored **5,272**. Shortening its turn from 0.15 to 0.10 seconds raised that to **5,286**, with **zero crashes** in both experiments. Each total adds the best life on each road. The new driver still scored below the current one on three clean roads, by 14 points on one, four on another and one on the third. I kept the current contest notebook. The shorter turn gained eight points on one road and six on another. [See the 0.05-, 0.10- and 0.15-second turns](benchmarks/racing-health/shorter-sideways-turns/short-turns.mp4#t=0.1) · [All eight scores](benchmarks/racing-health/shorter-sideways-driver/) · [Original recordings and notebook](https://github.com/lucronn/sdcp/releases/tag/racing-shorter-sideways) · [Investigate the five different steering decisions](https://github.com/lucronn/sdcp/issues/178)

At 13 seconds on the eighth road, the obstacle outline differed by **13 pixels**. Exchanging just those pixels between the two route calculations switched the first move from left to up and back again. [All five steering differences](benchmarks/racing-health/shorter-sideways-driver/README.md#why-the-eighth-race-steered-differently)

## The racer recognized both escapes from the game camera

The current driver crashed with 378 and 391 points on two practice roads. The experimental notebook spotted both turns for itself and finished with **655 and 648**. All 4,792 camera frames matched the two earlier winning runs. [Watch both turns](benchmarks/racing-health/sideways-before-up/sideways-escape.mp4#t=0.1)

Across eight familiar roads, the combined best scores went from **4,747 to 5,272** and crashes went from **2 to 0**. All six previously clean roads still finished. Three lost **22, 10 and 1 point**. I kept the current contest notebook. [Scores and cameras](benchmarks/racing-health/sideways-before-up/) · [Original captures](https://github.com/lucronn/sdcp/releases/tag/racing-sideways-before-up) · [Next steering test](https://github.com/lucronn/sdcp/issues/177)

## The racer cut median route-search time from 5.65 ms to 0.72 ms

I changed the order the racer checks possible routes. On the 14 turns that needed a search, the whole decision took **2.74 ms instead of 7.33 ms** on the Mac. On Ubuntu it went from **24.25 to 8.01 ms**. All 1,198 steering decisions matched. In two live Linux practices, every one of the 4,792 camera frames matched too. Across both full races, decision CPU fell **4.9% on Mac and 14.8% on Ubuntu**. [Both timing runs](benchmarks/racing-health/two-fresh-road-turns/)

In a separate steering test, I changed one move before each of two practice crashes. A 378-point crash became a **655-point finish** on one road. A 391-point crash became a **648-point finish** on the other. The next test checks whether the driver can spot both opportunities while keeping six clean roads clean. [Watch the 44-second replay](benchmarks/racing-health/two-fresh-road-turns/two-turns.mp4#t=0.1) · [Road-by-road scorecards](benchmarks/racing-health/two-fresh-road-turns/results.json) · [Recordings and notebook](https://github.com/lucronn/sdcp/releases/tag/racing-two-fresh-turns) · [Next portable driver test](https://github.com/lucronn/sdcp/issues/176)

## Holding a turn for 0.20 seconds took one life from 93 to 328 points

On the fifth life of a practice race, the car steered around an orange obstacle, then turned straight back toward it. I let it hold the escape for one more decision. It reached the two-minute finish with **328 points**. Turning back had ended that life at **93**. On the first life the same change took it from 59 to 85. [Watch the 49-second comparison](benchmarks/racing-health/hold-the-racing-escape/escape.mp4#t=0.1)

I built a driver that can spot the turn from the game pictures. Its best score on the difficult road went from **97 to 106**, with **seven crashes instead of eight**. On a clean road it scored 678, up one. On eight new roads it made exactly the same 4,792 decisions as the current driver. Both scored 4,747 combined best-life points and crashed twice. The current notebook keeps its place. [Scores and scorecards](benchmarks/racing-health/hold-the-racing-escape/) · [Original recordings and experimental notebook](https://github.com/lucronn/sdcp/releases/tag/racing-held-escape) · [Next two crash tests](https://github.com/lucronn/sdcp/issues/175)

## Skipping one right turn took the fifth life from 61 to 314 points

The selected racer crashed eight times on this road. On its fifth life, I removed one right turn and let the car drive itself again. It reached the two-minute finish with **314 points**. The original crashed at **61**. On the first life the same change cost **34 points and 5.80 seconds**. That run eventually reached 407 on a later life. [Watch all three steering choices](benchmarks/racing-health/first-contact-on-restart/contact.mp4#t=0.1)

I also tried steering left for 0.15 seconds. It earned 59 on the first life and 93 on the fifth. At the next decision the driver steered straight back toward the obstacle. I checked **9,584 decisions across 16 roads**. This situation turned up seven times, all on this road. The selected contest notebook stays the same. [Five native runs and scores](benchmarks/racing-health/first-contact-on-restart/) · [Original recordings](https://github.com/lucronn/sdcp/releases/tag/racing-first-contact-road) · [Next test](https://github.com/lucronn/sdcp/issues/174)

## The racer recognized both refills and finished with 639 points

The selected car crashed at **44.05 seconds with 233 points** on its first life. The new driver saw two blue refills, steered through both **0.20 seconds apart**, and finished the two-minute practice race with **639 points**. It chose the route from the game pictures. Its 599 replies and 2,396 camera frames matched the earlier successful experiment. [Watch both native runs](benchmarks/racing-health/paired-refill-route/paired-trip.mp4#t=0.1)

On **16 fresh roads**, both notebooks made all **9,584** steering decisions identically. All **38,336** camera frames matched. Each scored **9,129** combined best-life points and crashed **14** times. The previous notebook remains the contest download. [Scores, pickup pictures and callback times](benchmarks/racing-health/paired-refill-route/) · [Recorded races and notebooks](https://github.com/lucronn/sdcp/releases/tag/racing-paired-refill-route) · [Development issue](https://github.com/lucronn/sdcp/issues/172)

## Two refills 0.20 seconds apart kept the racing car alive

On one Off Line practice road, the car crashed at **44.05 seconds with 233 points**. I sent it toward the second of two blue refills. It picked up the first one on the way, collected the second **0.20 seconds later**, and finished the two-minute race with **639 points**. Taking the first refill alone bought it 1.15 seconds and four points. [Watch the 39-second comparison](benchmarks/racing-health/refill-reach/refill.mp4)

I ran the same test on the second life in a separate race. Taking both refills turned **241 points and a crash** into **403 points and a finish**. All five notebooks replayed all 599 decisions. These routes were registered for one road. The next experiment tests whether the car can recognize the opportunity on new roads. [Measured pickups and scores](benchmarks/racing-health/refill-reach/) · [Original races](https://github.com/lucronn/sdcp/releases/tag/racing-refill-reach) · [Next experiment](https://github.com/lucronn/sdcp/issues/172)

## One sideways tick took the racer from two crashes to none

At 37.40 seconds the car was moving down beside an orange obstacle. Both were moving six pixels per tick. I let the car step sideways once. It stayed on the road for the full two minutes and scored **680**. The previous driver crashed twice and peaked at **250**. [Watch the 43-second comparison](benchmarks/racing-health/before-the-descent/descent.mp4#t=0.1)

I tested both notebooks on eight new roads. On one, the same rule turned **393 points and one crash** into **655 points and a clean finish**. The other seven tied, with every steering decision and camera frame identical. Across the eight roads the best scores added up to **4,687 and 4,949**. Crashes fell from **three to two**. I selected the new contest notebook. [All eleven roads](benchmarks/racing-health/before-the-descent/results.json) · [Qualification and clean-road details](benchmarks/racing-health/before-the-descent/) · [Original races and download](https://github.com/lucronn/sdcp/releases/tag/racing-before-the-descent)

## The turn bought 0.20 seconds. The next life reached 468 points

On the first life I moved one right turn 150 milliseconds earlier. The car lasted **0.20 seconds longer** and scored **208 instead of 209**. After the restart, the same driver went the rest of the two minutes without crashing and reached **468**. The unchanged driver crashed twice and peaked at **250**. [Watch the 41-second comparison](benchmarks/racing-health/sideways-before-crash/earlier-steering.mp4#t=0.1)

On the second life I moved one left turn 100 milliseconds earlier. Both cars crashed at **75.85 seconds with 208 points**. All three runs used the same road. The contest notebook stays the same. [Measured scores and steering](benchmarks/racing-health/sideways-before-crash/measurements.json) · [Original races](https://github.com/lucronn/sdcp/releases/tag/racing-sideways-before-crash)

## The car steered around the wider obstacle

I tested a driver that measures the orange obstacle against the width of its own car. Beside an **8-pixel obstacle**, it stayed on the scoring stripe and finished with **396 points and one crash**. The current driver scored **260** and crashed twice. Beside an **18-pixel obstacle**, it took the wider turn. It finished with **420 points and one crash**. The current contest driver scored **417** on that road, and the earlier health-only pilot scored **237**. [Watch the two turns](benchmarks/racing-health/narrow-edge-width/obstacle-width.mp4#t=0.1)

On twelve new roads both drivers scored **6,942 points with five crashes**. All 7,188 steering decisions and 28,752 camera frames matched. I kept the current contest download. Next I’ll revisit road 259721, where both drivers crashed twice and peaked at 250. [Sixteen measured roads](benchmarks/racing-health/narrow-edge-width/results.json) · [Original races](https://github.com/lucronn/sdcp/releases/tag/racing-narrow-edge-width)

## The wider turn bought 3.35 seconds

On one road, staying on the green scoring stripe raised the car’s best score from **260 to 396**. On another, it took a wider turn at **38% health**. By 75.8 seconds it had **92% health** and stayed on the stripe. It crashed again at 84.05 seconds, 3.35 seconds later than in the previous trial. Its best score was **237**. The current driver took the wider turn and scored **417**. [Watch both decisions](benchmarks/racing-health/stripe-time-by-health/health-escape.mp4#t=0.1)

The other two roads tied. I kept the current contest download. All four roads were familiar. The next test is whether the distance to the next visible obstacle distinguishes the turn where staying on the stripe helped from the one where it cost 180 points. [Four-road measurements](benchmarks/racing-health/stripe-time-by-health/results.json) · [Original races](https://github.com/lucronn/sdcp/releases/tag/racing-half-health-pilot)

## One steering limit gained 136 points on one road and lost 180 on another

I tested a driver that would give up at most half its next steering interval to avoid the edge of an obstacle. On one road it kept a car with 83% health on the scoring stripe and reached **396 points with one crash**, up from **260 with two**. On another it made the same choice with 38% health. That car crashed again. Its best score fell from **417 to 237**. [Watch the three steering decisions](benchmarks/racing-health/cap-stripe-time/stripe-budget.mp4#t=0.1)

On 16 new roads the drivers each scored **10,491 points** with **one crash**. The cap never changed a steering choice on those roads. All 9,584 decisions and 38,336 camera frames matched. I kept the previous contest download. [Per-road measurements](benchmarks/racing-health/cap-stripe-time/results.json) · [Release decision](benchmarks/racing-health/cap-stripe-time/qualification.json) · [Original races](https://github.com/lucronn/sdcp/releases/tag/racing-stripe-time-budget)

## Waiting fixed one road and cost 180 points on another

On road 231277, switching after the first crash gave **260 points and 2 crashes**. Waiting for the same score twice gave **374 points and 1 crash**. On 669952, the first-crash driver got **657 points and 1 crash** and the two-score driver got **624 points and 2 crashes**. The candidate finally switched at 11.4 seconds, after scoring 30 twice. [Watch the paired races](benchmarks/racing-health/confirm-the-crash/two-scores.mp4#t=0.1)

On 16 new roads, the first-crash driver earned **9,964 points** and crashed **3** times. The two-score driver earned **9,784 points** and crashed **4** times. Each driver had two minutes per road. I added up its best life on each. The scores tied on 15 roads. On the other, the first-crash driver reached 417. The candidate crashed at 237, then 233, and kept waiting for a match. It never switched on any of the new roads. I kept the first-crash driver as the contest download. [Per-road measurements](benchmarks/racing-health/confirm-the-crash/results.json) · [Release checks](benchmarks/racing-health/confirm-the-crash/qualification.json) · [Original games](https://github.com/lucronn/sdcp/releases/tag/racing-repeated-score-trials)

## Sixteen new roads, three extra points

I gave each driver two minutes on 16 roads neither had practiced. The retry driver won four points on one, lost one point on another and tied the other 14. Adding up each road’s best score gave **9,956** for the previous driver and **9,959** for the retry. Both crashed **five times**. On the 13 roads the previous driver finished cleanly, all **31,148 camera frames** matched. [Watch the two fresh roads where the score changed](benchmarks/racing-health/after-result-card/fresh-roads/fresh-roads.mp4#t=0.1)

On four familiar roads, crashes fell from **23 to 4**. One road accounted for the biggest gain, from **21 crashes to one**. Another got worse. The previous driver crashed once and scored **374**. The retry crashed twice and peaked at **260**. I selected the retry driver as the new contest download. [Per-road measurements](benchmarks/racing-health/after-result-card/fresh-roads/results.json) · [Organizer checks](benchmarks/racing-health/after-result-card/fresh-roads/stock.json) · [Selected notebook and original games](https://github.com/lucronn/sdcp/releases/tag/racing-retry-fresh-roads)

## From 21 crashes to 1 on the same road

Both drivers crashed at 5.8 seconds. The contest notebook kept taking the same route. The trial saw its scorecard and took a wider line on the next attempt. Over two minutes, crashes fell from **21 to 1**. Its best score went from **32 to 653**. [Watch both drivers](benchmarks/racing-health/after-result-card/retry.mp4#t=0.1)

On a second road both drivers scored **667** without a crash. All **599 decisions** and **2,396 camera frames** matched. These were two familiar roads on the Mac. I kept the current contest download. Fresh roads are the next test. [Per-road measurements](benchmarks/racing-health/after-result-card/results.json) · [Original cameras, controls and practice notebook](https://github.com/lucronn/sdcp/releases/tag/racing-after-result-card-pilot)

## From 8–56 to 31–33 against the same Reversi opponent

The previous player usually looked three moves ahead. The revised player examined six to ten moves ahead on the same recorded decisions when it had a choice. On the Mac it turned a **48-disc loss into a two-disc loss** on the same opening. Both rounds finished, all 60 moves in each matched the screen, and both players answered all 299 scheduled decisions. [Watch the two rounds side by side](benchmarks/disc-placement/fixed-depth/lookahead/playing-deeper.mp4) · [Decisions, source and tested notebook](benchmarks/disc-placement/fixed-depth/lookahead/)

On a fresh seed the loss narrowed from **10–54 to 16–48**. Mac and Ubuntu reproduced the same 60 moves on each seed. Against the other Reversi opponent, the Ubuntu win went from **56–8 to 60–4**. The revised notebook delivered all **897 of 897** replies in those three Linux games. [Both seeds on both systems](benchmarks/disc-placement/fixed-depth/lookahead/cross-platform.json) · [Other opponent](benchmarks/disc-placement/fixed-depth/lookahead/full-window-ubuntu.json)

The original time-limited opponent still restarted the browser twice. That practice run ended after 13.3 of 60 game seconds, so I kept the existing contest selection. [Timed-opponent receipt](benchmarks/disc-placement/fixed-depth/lookahead/timed-upstream.json)

## Finishing a game against the second Reversi opponent

The released notebook stayed at **2–2**. The practice notebook played the same opening, made **29 legal placements** and lost **8–56** in 24.4 game seconds. I checked all 60 moves against the recorded board. Both notebooks answered all 299 scheduled decisions on the Mac. [Watch both boards](benchmarks/disc-placement/fixed-depth/second-opponent.mp4) · [Scorecards and original cameras](benchmarks/disc-placement/fixed-depth/)

This is the second author’s last opponent before it switched to a timed search. It looks eight moves ahead and sixteen in the endgame. With ten empty squares, the best black could still guarantee was a 44-disc loss. The last few moves explain four discs of the 48-disc margin. [Every late-game choice](benchmarks/disc-placement/fixed-depth/mac-endings.json) · [Original timed game](benchmarks/disc-placement/)

## Playing Reversi with 15 squares out of view

The previous player waited for all 64 squares and made no moves. With the same 49 square centers in view, the revised player placed **21 black discs**. Every click had a visible capture line, and every one flipped a disc in the recording. It stopped when the camera showed **30 black, 9 white and no legal capture it could see**. [Watch the first flip and both players](benchmarks/disc-placement/visible-brackets/visible-captures.mp4#t=0.1)

I replayed the same 21 clicks under a wider camera. All 43 visible positions matched. There were exactly **two** legal targets left for black, and both centers were outside the narrow view. On two fresh Linux cameras it placed **21 and 24 discs**. Sharing the image work and starting only the requested game reader cut the first reply from **225–253 ms to 31–46 ms**. Across four one-minute runs it answered **1,196 of 1,196 decisions** and reproduced the earlier final image for each view. [Timings and tested notebook](https://github.com/lucronn/sdcp/tree/main/benchmarks/disc-placement/visible-brackets/dispatch) [Original cameras, controls and scorecards](https://github.com/lucronn/sdcp/tree/main/benchmarks/disc-placement/visible-brackets) · [Two fresh camera sizes](https://github.com/lucronn/sdcp/issues/166)

## A full Reversi game in 18 seconds

I gave both players the same opening and the same instructions. The released contest notebook sat at **2–2**. The revised player read the board, played black and won **56–8 in 18.3 game seconds**. The recording shows every disc it placed. I checked all **60 moves** against the original camera frames. [Watch both boards](benchmarks/disc-placement/reversi.mp4#t=0.1)

It needed the whole board in view. A narrower window hid 15 square centers, and the revised player made no moves. A different Reversi game stalled when its computer opponent started thinking. The contest download stays on the previous release. [Scorecards, original pictures and notebook builds](https://github.com/lucronn/sdcp/tree/main/benchmarks/disc-placement) · [Test record](https://github.com/lucronn/sdcp/issues/165)

## The practice command was running an older notebook

GitHub had the selected contest notebook. The Mac could build the same file, but the normal practice command still opened an earlier maze release. I fixed the link and added a command to check it before a run. [Sync a practice workspace](https://github.com/lucronn/sdcp/tree/main/benchmarks/submission-output/selected-notebook)

I ran four 30-second games back to back. The selected notebook answered **596 of 596 decisions** on the Mac and again on Ubuntu. Both Kaggle save layouts also wrote the expected placeholder file. The replay lines up the first 12 seconds of each game and shows the actual input the notebook chose. [Watch all four games](benchmarks/submission-output/selected-notebook/quartet.mp4#t=0.1) · [Practice records and save files](https://github.com/lucronn/sdcp/releases/tag/selected-practice-entry-evidence)

## When waiting paid off in Hextris

At 26 seconds on the August board, both players saw two blue blocks about to land. The released player turned right. The trial considered both blocks and waited. A second and a half later, the score in the middle read **9 on the left and 18 on the right**. The released player reached Game Over at **2,466**. The trial was still playing at the two-minute limit with **4,915**. [Watch the turn and both finishes](benchmarks/rotating-hexagon/visible-landing-pair/landings.mp4#t=0.1)

October went the other way, **1,100 to 1,414**. On the two new boards, the trial considered nearby blocks together **142 times**. It chose the same next key every time. The scores tied at **151** and **2,097**, so I kept the current contest notebook. [Four paired games, original scorecards and controls](https://github.com/lucronn/sdcp/tree/main/benchmarks/rotating-hexagon/visible-landing-pair)

## The racer used 4.2% less CPU for the same steering

I stopped the racer from rebuilding the same list of reachable positions on every turn. It still read the obstacles in every picture. Across four timed Ubuntu roads, it used **4.2% less CPU** to make the same moves. The Mac result was **3.3% less**. [Watch the two drivers and the clocks](benchmarks/racing-health/route-geometry/geometry.mp4#t=0.1)

On a new two-minute road, all **599 steering replies** and **2,396 camera frames** matched. Both drivers finished at **332 points**. Median decision CPU fell from **3.30 to 3.18 ms** and the round trip fell from **7.43 to 7.25 ms**. I kept the current contest notebook because the four-road gain missed the 5% release target. [All eight roads, scorecards and timings](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/route-geometry)

## Twenty-one fewer crashes on four familiar roads

The new driver took the wide turn on the road that used to cost 21 lives. It scored **691** and finished cleanly. It also finished the second problem road with **676 points**, up from 610 and a crash on the previous trial. Across four familiar roads, the current contest driver crashed **22 times**. This one crashed **once**.

Eight new roads gave a closer result. On one, the current driver crashed and its best life scored **374**. The trial finished with **677**. On another, the current driver finished with **665** while the trial crashed and its best life scored **341**. It ended five points behind overall, **5,126 to 5,131**, with one crash apiece. I kept the current contest download. [Watch the two new roads](benchmarks/racing-health/keep-height-on-costly-turns/heights.mp4#t=0.1) · [All 24 races and their scorecards](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/keep-height-on-costly-turns)

## One turn changed which driver crashed

I swapped one fifth of a second of steering on the road where one driver had crashed 21 times. It went from **32 points to 683** and finished the two minutes without a crash. The driver chose every move after the swap. [Watch both cars at the first crash](benchmarks/racing-health/rejoined-turn-exchange/turns.mp4#t=0.1)

On another road I swapped the turn at **87.00 seconds**. The driver that normally crashed finished with **675 points**. The driver that normally finished crashed at **108.10**. Swapping only the next turn, at **87.20**, delayed the original crash by 1.35 seconds.

At 87.20 the wider driver saw the **exact same picture** in both runs. Changing only the steering already queued reproduced its different next move. After borrowing the 87.00 turn, it chose all **164** remaining replies itself. Each matched the clean driver, and all **657** road frames matched through 119.80 seconds. [Pictures, controls and scores](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/rejoined-turn-exchange)

## The car took the wider turn and finished the 21-crash road

At **4.80 seconds** the racer saw two choices. Staying on the scoring stripe would brush the pictured obstacle for two ticks. Moving wider would clear it for all four. I let it leave the stripe. On that road the selected driver scored **32 with 21 crashes**. The new one scored **691 without a crash**. [Watch the picture, both turns and the finish scores](benchmarks/racing-health/clear-the-whole-turn/turn.mp4#t=0.1)

On another road the same rule first changed the steering at **47.40 seconds**. This time the new driver crashed at **108.10**. The previous stripe driver had finished cleanly. Across four familiar roads, crashes fell from **22 to two** against the selected notebook. On eight unopened roads both stayed clean, but the trial gave up **18 points out of 5,426**. I kept the current contest download. [All 24 races and the candidate](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/clear-the-whole-turn)

I checked the road below the scoreboard on the course that lost a clean finish. From **57.15 through 87.20 seconds** the two cars and everything on the road matched in **602 straight frames**. Only 236 whole pictures matched. Every other pixel difference was inside the score display. The drivers made 149 matching decisions before choosing different keys at **87.00 seconds**, still on the same pictured road. [Watch the roads rejoin and split again](benchmarks/racing-health/clear-the-whole-turn/rejoin.mp4#t=0.1)

## Staying on the stripe fixed two roads and cost a third

I gave the racing driver one extra rule. Take the wider turn only if it keeps as much time on the scoring stripe. It finished both roads that had beaten the previous driver. One went from **360 to 665 points**, the other from **270 to 676**.

On a third road, the same picture came up on **21 lives**. The driver stayed on the stripe each time and crashed about a second later. The earlier driver took the wider turn there and finished with **691 points**. This one scored **32**. [Watch all three drivers and a new road](benchmarks/racing-health/preserve-stripe-ticks/stripe.mp4#t=0.1)

Across eight new roads the trial beat the selected notebook **4,908 to 4,807**, with **three crashes to four**. It also gained 333 points across 21 familiar roads, but its 22 crashes missed the clean-finish requirement. I kept the existing contest download. All 58 two-minute games delivered every scheduled decision. [Every road and original camera](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/preserve-stripe-ticks)

## One changed turn bought 28.8 seconds of identical footage

I gave the wider driver the released driver's up press at **17.40 seconds**. Their next **576 pictures matched**. At **46.00 seconds** they chose differently while still looking at the same road. The wider driver crashed at **57.10**, exactly as before. Running the exchange the other way gave the released driver nine extra points, from **661 to 670**. On a second road I moved a left press by one tick. Both drivers kept their original scores and crash times. [Watch the two roads](benchmarks/racing-health/later-up-or-right/one-turn.mp4#t=0.1) · [All eight games and their original pictures](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/later-up-or-right)

## Did a 50 ms delay cost 301 points?

I gave each driver the other’s first right press. The release scored **661** either way. The trial scored **360** and crashed at **57.10 seconds** either way. With the same opening press, both saw the same road at **17.40 seconds**. One steered up. The other held right. [Watch the four-run comparison](benchmarks/racing-health/delayed-right-tick/right-press.mp4#t=0.1) · [Measurement and original cameras](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/delayed-right-tick)

## The road that went from 21 crashes to zero

My released driver scored **32 points and crashed 21 times** on one road. I gave the car more room around obstacles while keeping its planned left and right turns in order. It scored **691 without a crash** on the same road. Across 13 familiar roads, crashes fell from **23 to 1**. [Watch the two drivers on the same roads](benchmarks/racing-health/keep-turn-direction/roads.mp4#t=0.1)

Then I drew eight new roads. The release finished all eight clean with **5,383 points**. The trial scored **4,988** and crashed twice, both on the same road. I kept the existing notebook as the contest download. All 42 races ran for two minutes. Scores came from the game camera. [Every road, score and recording](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/keep-turn-direction)

## Reading the same Hextris board with less CPU

The two notebooks played the same one-minute Hextris game on Ubuntu. All **299 decisions** and **1,196 camera frames** matched. Both finished with **246 points** on the board. Median CPU per live decision went from **2.365 to 1.988 ms**. The whole request, including delivery, went from **4.940 to 4.576 ms**. [Watch the fresh board and both clocks](benchmarks/rotating-hexagon/thumbnail/april.mp4#t=0.1)

On the two archived boards the revised player used **39.7%** and **42.7%** less CPU on Ubuntu. It decoded every incoming picture and checked which source pixels had changed before resizing those areas. All **4,417** archived thumbnails matched the released reader byte for byte. I selected the faster notebook as the contest download. [Timing passes, package and original cameras](https://github.com/lucronn/sdcp/tree/main/benchmarks/rotating-hexagon/thumbnail) · [GitHub issue](https://github.com/lucronn/sdcp/issues/161)

## Two minutes at the Hextris board

My puzzle player was losing **9 to 27** at the 30-second mark. Two minutes told a different story. It finished August with **2,466 points against 553** and October with **1,414 against 25**. The control clicked play and let the pieces fall. The player read their colors and turned the board. In October it was still playing when the clock stopped. [Watch both games side by side](benchmarks/rotating-hexagon/contest/two-minutes.mp4#t=0.1)

On the four public contest games the same notebook matched all **596 decisions and 2,384 pictures** across four 30-second openings. It also reproduced every move on 46 recorded roads. I selected it as the new contest download. [Released notebook and source](https://github.com/lucronn/sdcp/releases/tag/rotating-puzzle-player) · [Original scores and cameras](https://github.com/lucronn/sdcp/tree/main/benchmarks/rotating-hexagon/contest)

I also tried skipping a flight check that ran on every Hextris turn. It already rejected the game before decoding any flight images. Both versions still read 149 board thumbnails. In a fresh Ubuntu game the median request took **5.074 ms** before the change and **5.079 ms** afterward. I kept that change out of the download. [Timing passes and image-read counts](https://github.com/lucronn/sdcp/tree/main/benchmarks/rotating-hexagon/dispatch)

## Ten minutes in the stock organizer

I ran the downloadable notebook through all four public games on two Linux machines. Only Off Line finished ten game minutes on both. The other games reached **6:52 to 7:54** before their time ran out. The organizer applied **19,399 of the 19,401** replies it had time to reach across all eight runs. The score file contained eight zeros and the organizer supplied no raw scores. [Read the eight game clocks and input counts](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/next-program-clearance/stock-clock#what-the-public-organizer-completed) · [Original Linux run](https://github.com/lucronn/sdcp/actions/runs/51336288634)

## Learning to turn the Hextris board

My contest notebook watched the Hextris play button for 30 seconds. Twice. I taught it to click the triangle, then to read the colors and rotate the board before the next piece landed. On two new boards that took the scores from **9 to 27** and **27 to 34** compared with clicking play and letting gravity handle the rest. A separate Ubuntu run repeated the 9-to-27 result. [Watch the 32-second comparison](benchmarks/rotating-hexagon/hextris.mp4#t=0.1) · [See all four boards and their final score digits](https://github.com/lucronn/sdcp/tree/main/benchmarks/rotating-hexagon)

## The same turn, 50 milliseconds later

I tried keeping every steering key and changing only when it landed. On twelve familiar roads that recovered most of the points the wider driver had given back. All three roads the wider driver had rescued ended in crashes again. On eight new roads the release scored **4,240 with 17 crashes**. The timing trial scored **3,936 with 19**. One delayed turn came early in a race that lost 301 points. The contest download stays put. [Watch the 32-second comparison](benchmarks/racing-health/turn-timing/turns.mp4#t=0.1) · [All twenty pairs and the original cameras](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/turn-timing#what-happened-in-the-twenty-pairs)

## Twelve roads without a crash

I changed the racer so it takes a wider turn only if that buys it at least one extra tick before a pictured obstacle. On twelve two-minute roads the released driver crashed **23 times**. The new driver crashed **zero**. On eight roads neither had played, the new driver scored **5,442 points against 5,159**. [Watch two crashes side by side with the clean finishes](benchmarks/racing-health/later-side-contact/roads.mp4#t=0.1)

One new road accounted for 310 extra points. Across the other seven the racer gave back 27. A familiar road also fell from 642 to 632, so I kept the current contest download. On the new road with the largest loss, the revised driver steered left where the old one turned right. Next I’ll test whether changing the timing while keeping the original direction preserves the points. [Twelve scorecards, tested notebook and recordings](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/later-side-contact#twelve-finished-roads)

## The same 50 ms tap helped both drivers when exchanged

The wider driver tapped up once at 5.40 seconds. Taking the tap away raised its score from **639 to 643**. Giving the tap to the original driver raised its score from **642 to 648**. Each driver chose every later move for itself. All four finished without a crash. [Watch the four starts and final scores](benchmarks/racing-health/opening-up-tick/tick.mp4#t=0.1) · [Actual keys, camera measurements and retained short run](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/opening-up-tick#both-drivers-gained-points)

## One steering decision was enough for a clean finish

On the road where my racer crashed 21 times, I let the new rule change one steering decision at 4.80 seconds. The original driver handled the remaining 115 seconds. It finished with **689 points and zero crashes**. Keeping the old opening and turning the rule on afterward also worked, for **684 points**. [Watch the four cars side by side](benchmarks/racing-health/clearance-switch/windows.mp4#t=0.1)

On the road where the new rule lost three points, two cars both had 256 points at 48 seconds. One was 42 pixels farther up the road. Turning extra clearance on from that position scored **645**, three above the released driver. Using it throughout scored **639**. Next I’ll isolate the first difference on this road, a 50 ms press of up. [All eight finished races, cutoffs and controls](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/clearance-switch#eight-two-minute-races)

## One extra pixel cleared the 21-crash road

I gave the car one more pixel of side clearance when a turn skimmed orange. On road 669952 it went from **32 points and 21 crashes** to **687 points and a clean finish**. On 518136 it went from 374 and one crash to 665 and zero. [Watch the two drivers](benchmarks/racing-health/racing-side-clearance/clearance.mp4#t=0.1)

Across four roads the new racer had zero crashes. It also scored 639 on a clean course where the released racer scored 642. I kept the released notebook selected under the published per-road score requirement. [All four results, source and camera recordings](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/racing-side-clearance#four-fresh-pairs)

## Did one right turn cause 21 crashes?

I kept, removed and reversed the same 50 ms turn in three live races. All three cars crashed at **5.80 seconds with 30 points**. The changed turns altered 94 camera frames. Every crash time and score still matched through two minutes. The next test gives the car one extra pixel of side clearance whenever a planned turn skims an obstacle. [Watch the three-way replay](benchmarks/racing-health/opening-right-tick/opening.mp4#t=0.1) · [Camera measurements and original recordings](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/opening-right-tick#what-changed)

## Can the racer wait another 200 milliseconds?

When debris hid the car, I checked where its existing keys would take it over the next four ticks. On 680443 the last two boxes touched an obstacle. The racer steered and finished with **675 points and zero crashes**, up from **259 and two**. On the two roads where my last version went looking for trouble, the path was clear. Every picture and control matched the release. [Watch the four-tick check](benchmarks/racing-health/next-program-clearance/clearance.mp4#t=0.1)

Across 46 practice roads the new driver scored **28,559** against **28,143** with **26 crashes against 28**. The other 45 roads matched frame for frame and control for control. That includes all eight new roads, where each driver scored **4,424 points with 23 crashes**. I selected the revised notebook for the contest. [All 46 paired results and original recordings](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/next-program-clearance#what-happened-across-46-roads)

## What 150 milliseconds of steering changed

At 78.40 seconds one racer waited and the other pressed up for 150 milliseconds. I swapped that reply. The driver that used to finish with **374 points** now crashed again and scored **267**. The one that used to crash scored **374**. Both copied the other driver's entire race, right down to the last camera frame. [Watch the four runs side by side](benchmarks/racing-health/recovery-reply-exchange/exchange.mp4#t=0.1)

On another road the same experiment went the other way. Giving the released driver one recovery reply took it from **259 points and two crashes to 675 and zero**. Its old path was about to touch an obstacle. On the losing roads it could already coast clear. [All twelve races, controls and measured paths](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/recovery-reply-exchange)

## One more look before a crash

The orange debris hid the car. One picture earlier, I could still see whether it had already taken damage. Giving the racer that last reading took it from **259 points and two crashes to 676 points and zero crashes** on the same two-minute road. It tied the old racer on all five rematches. [Watch both cars and the six scorecards](benchmarks/racing-health/previous-car-fill/prior-fill.mp4#t=0.1)

On a new road the first 391 decisions matched. At 78.40 seconds the new racer found its car under the debris and pressed up. Fourteen seconds later it had crashed again. Its best life scored **267**. The previous racer scored **374**. I kept the previous notebook. [Watch the extra crash](benchmarks/racing-health/previous-car-fill/unseen-road.mp4#t=0.1) · [All six first-round scores](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/previous-car-fill/primary.json) · [Original eight-road comparison](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/previous-car-fill/first-unseen.json)

I finished all **38 paired roads**. Across the eight neither notebook had played, seven tied and the previous racer won the other one. The revised racer finished those eight with **5,003 points and three crashes**, against **5,110 and two**. [All 38 results, recordings and notebook checks](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/previous-car-fill#what-happened-across-all-38-roads)

## When should the racer trust its old camera?

I kept the ordinary camera reading whenever it could still find the car. On road 680443 the racer finished with **677 points and zero crashes**, against **259 and two crashes** for the release. On T it scored **661**, up from the previous experiment’s 637 and one short of the release. [Watch three racers on the same roads](benchmarks/racing-health/post-impact-reacquisition/reacquire.mp4#t=0.1)

It tied three roads and lost one point each on the other two. Both losses first diverged just after a picture of a full car. I’m testing whether the last clear health reading can keep it from overreacting to the debris. [All six scores and original recordings](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/post-impact-reacquisition)

## The car was still in the picture

Orange debris covered my racer and the old driver stopped steering. The new reader found both sides of the car, made its own recovery move and finished the two-minute road with **678 points and zero crashes**. The old driver scored **259 and crashed twice**. [Watch the 32-second camera comparison](benchmarks/racing-health/post-impact-car/impact.mp4#t=0.1)

I tested that recovery separately. Adding 50 milliseconds of right steering saved both previously crashing lives. Removing it made both previous finishers crash. Across six roads the new reader won five scores and lost 25 points on T, so the camera-horizon racer stays selected. [Six road scores, four steering swaps and the original footage](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/post-impact-car)

## How much does 50 milliseconds of steering buy?

On the first life, one extra tick of right steering took my racer from **259 points and a crash** to **680 points at the two-minute finish**. Same road, second life, same camera picture. This time it took two extra ticks to finish, with **416 points instead of 258**. [Watch both turns in 29 seconds](benchmarks/racing-health/right-turn-clearance/steering.mp4#t=0.1)

I changed one reply per race and let the released driver make every later decision. Seven fresh runs had all 599 decisions. An earlier tap changed neither crash. Both winners steered right again after the hit. The next test isolates that later tap. [All six alternatives, scores and original cameras](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/right-turn-clearance)

## How much of the road can the racer see?

On Z3 the new racer scored **675 with 0 crashes**, against **218 with 3 crashes**. It could see its whole plan on that turn. On V the road ran out of view after 17 of 26 ticks. Both notebooks scored 662 on T and 678 on V. [Watch the 33-second comparison](benchmarks/racing-health/camera-road-horizon/horizon.mp4#t=0.1)

Across 30 practice roads the new notebook scored **18,609** against **18,152**, adding up the best life on each road. Crashes went from **6 to 3**. Both scored **5,007** across the eight unopened roads, with 2 crashes apiece. I selected the camera-horizon notebook for the contest. [All 30 road scores and cameras](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/camera-road-horizon)

## Can the racer see a gap worth keeping?

On Z3 the revised racer scored **675 with 0 crashes**. The selected racer scored **218 with 3 crashes**. Both scored **662 on T**. It checks whether the car can pass the next two obstacles and still earn points. [Watch the 20-second comparison](benchmarks/racing-health/three-racing-crashes/traffic/crossings/crossings.mp4#t=0.1)

The revised racer finished **21 of 22 roads crash-free**, against **20 of 22**. Adding the best score from each road gave **13,601** against **13,145**. On three previously unplayed roads it scored **1,831** against **1,831** with 1 crash against 1 crash. The previous notebook stays selected. On V the revised racer scored 677 against 678, one point below the registered total for the remaining familiar roads. [Road scores and original cameras](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/three-racing-crashes/traffic/crossings) · [Watch the one-point difference on V](benchmarks/racing-health/three-racing-crashes/traffic/crossings/road-v.mp4#t=0.1)

## Can the racer recognize the turn itself?

On the three-crash road the general notebook scored **680 with 0 crashes**, against **218 with 3 crashes** for the selected notebook. It chose the turn from the position of the orange squares and the steering already queued. [Watch the 23-second live comparison](benchmarks/racing-health/three-racing-crashes/traffic/traffic.mp4#t=0.1)

Both cars finished all four protected roads. Three tied. On T the new driver scored **660 against 662**, so I kept the selected notebook. Its first different move came at **92.20 seconds**. [All six road pairs](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/three-racing-crashes/traffic) · [Scorecards and race clocks](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/three-racing-crashes/traffic/primary.json)

## The racer waited for the same crash three times

On the same stretch of road, my racer chose to do nothing three lives in a row. I changed one steering reply at **33.60 seconds**. The first life went from **218 points and a crash** to **675 points without crashing**. Every later reply came from the same notebook. [Watch the 30-second comparison](benchmarks/racing-health/three-racing-crashes/three-crashes.mp4#t=0.1)

I tried that choice separately on the second and third lives. Each survived the rest of its two-minute race. Four earlier changes failed to extend the first life. [Seven interventions, original cameras and full scores](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/three-racing-crashes) · [General reader test](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/three-racing-crashes/traffic)

## When the racer is running out of health

I taught the racer to check whether it’s chasing a real refill or a cloud of blue flecks when its health is nearly gone. The resulting notebook finished **six roads without a crash**. On S it scored **648** against the release’s **585**. On T it scored **662** against **249**. [Watch the 32-second comparison](benchmarks/racing-health/road-debris/low-health/low-health.mp4#t=0.1)

Across **17 practice roads**, the new notebook scored **10,491** against **9,496**, adding up each road’s best life. It crashed **3 times**, down from **9**, and finished **16 of 17** roads without a crash. On the three previously unplayed roads it scored **1,580** against **1,564**. Both drivers crashed three times on the last one. I selected this notebook for the contest. [All 17 road results](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/road-debris/low-health#eleven-more-roads) · [Qualification](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/road-debris/low-health/qualification.json) · [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/low-health-racer)

## The racer mistook debris for refills

My racer was trying to collect the confetti. On road S, changing one steering reply at **18.80 seconds** turned an **84-point first life** into **648 points without a crash**. I tried the filter’s next reply at **19.00**. That changed no pictures in the entire race. [Watch the 32-second comparison](benchmarks/racing-health/road-debris/road-debris.mp4#t=0.1)

I also tried filtering loose pixels for the whole race. That scored **661** on S, above the release’s **585**, but lost points on T and crashed more often on the new road Y. I kept the release and built a version that checks for debris when health is low and the car’s queued keys still leave it off the stripe. [The camera and what the driver saw](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/road-debris/road-marks.png) · [All fourteen race records](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/road-debris/results.json)

## When the car is already steering home

On road T my racer used to crash twice. I taught it to account for the steering keys it had already sent before chasing another refill. Two versions finished the full two minutes without a crash, scoring **654 and 662** against the release’s **249**. [Watch the 32-second comparison](benchmarks/racing-health/return-reserve/committed-return/queued-return.mp4#t=0.1)

I ran all three drivers on six roads. The 662-point version also gained **13 and 4 points** on two previously unplayed roads. Road S still collected its toll. Both trials crashed there, so I kept the released driver. [All eighteen photographed scores](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/return-reserve/committed-return/best-scores.png) · [Scores and race clocks](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/return-reserve/committed-return/results.json)

## Can the racer afford the trip back?

The car earns points on the green stripe. I taught it to check whether it has enough health to get back before it chases a refill. On road T its first life went from **34.5 seconds to 94.2**. Its best life more than doubled, **249 to 518**, and it crashed once instead of twice. [Watch the 37-second comparison](benchmarks/racing-health/return-reserve/return-reserve.mp4#t=0.1)

Road S spoiled the promotion. The trial improved its first life from **62 to 84**, then finished with a lower best score, **537 against 585** on Linux. Standard racing tied at 168. I kept the released driver. [All scores and original footage](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/return-reserve) · [What caused the road T gain?](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/return-reserve/t-switches.md)

## The last clear turn on road S

My racer saw a blue health refill and went for it. It crashed at **14.65 seconds**. I replayed the same road and changed one decision. Waiting at **14.20** bought **3.25 seconds** and raised the first-life score from **62 to 75**. By **14.40**, the best of nine directions bought a tenth of a second. [Watch the 34-second comparison](benchmarks/racing-health/last-clear-turn/last-clear-turn.mp4#t=0.1)

I tried teaching the driver to pass up refills it couldn't reach. Over two minutes on road S, its best life fell from **585 to 311** and crashes went from **one to three**. The other eight Linux roads were exact ties, down to the steering and camera frames. I kept the released driver. [Nine road scorecards](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/last-clear-turn/results.json) · [Original recordings](https://github.com/lucronn/sdcp/releases/tag/racing-last-clear-turn) · [Ongoing work on road S](https://github.com/lucronn/sdcp/issues/156)

## Is another refill worth leaving the stripe?

My racer gets points for staying on the stripe. At 77% health it used to leave the stripe for a refill. Now it stays put. At 42% health it still goes for the refill. On road E the revised driver scored **691**, up from **676** for the earlier refill reader. [Watch the 30-second comparison](benchmarks/racing-health/refill-value/refill-value.mp4#t=0.1)

Across eight Linux practice courses the released notebook scored **3,751 with 12 crashes**. The earlier reader scored **4,627 with one**. The revision scored **4,748 with one**, winning seven courses and giving up three points on the standard course. Those totals add up the best photographed life on each road. All 13,026 decisions arrived. [Eight scorecards](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/refill-value/results.json) · [Original recordings and notebooks](https://github.com/lucronn/sdcp/releases/tag/racing-refill-value)

I selected the revised notebook after it reproduced all **447 controls and 1,788 pictures** across the three other standard games. Both Kaggle save layouts and all 712 tests in the downloadable source passed. The remaining crash came 14.65 seconds into road S. [Download the selected notebook](https://github.com/lucronn/sdcp/releases/download/stripe-and-refills/sdcp-contest.ipynb) · [Qualification results](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/refill-value/qualification.json) · [The crash, decision by decision](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/refill-value/s-contact.json)

## The scoreboard was steering the racer

The racing game paints its score and health refills the same blue. My driver was counting pieces of the score as things to collect. I taught it to look for a small solid square. In two recorded pictures it dropped every false pixel in the digits “67” and kept every pixel of the real refill. [Watch the 34-second comparison](benchmarks/racing-health/pictured-refills/score-and-refills.mp4#t=0.1)

Across five Linux courses the released driver crashed **five times**. The trial crashed **zero**. On new road O it scored **588 against 278**. On the Mac problem road it scored **663 against 342**, and the first crash disappeared. The trial lost three points on each of two other Linux roads and missed one scheduled decision on F. The current release stays selected. [Five Linux scorecards and clocks](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/pictured-refills/results.json) · [Mac finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/pictured-refills/mac-finish.jpg) · [Try the exact trial notebook](https://github.com/lucronn/sdcp/releases/download/pictured-refills/refill-trial.ipynb)

I repeated F with both drivers receiving all 599 decisions. The trial scored **653 with no crashes** against **575 with one**. [Matched-clock repeat](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/pictured-refills/f-repeat.json) · [Next test on the scoring stripe](https://github.com/lucronn/sdcp/issues/155)

## Two pixels moved the car

At 12.6 seconds the car sat at the same height on Mac and Linux. Two pixels inside the car changed color enough for the Linux driver to place it one row too high. That changed when it turned left. Reading the top and bottom edges gave both drivers the same position and the same steering. [Watch the cameras and the two pixels](benchmarks/racing-health/pictured-car-center/pictured-car-center.mp4#t=0.1)

I checked the change against 3,615 original pictures with measurable edges. One-row errors fell from **67 to 36**. All **709 tests** passed. [Independent picture measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/pictured-car-center/outline.json) · [Seven-course race comparison](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/pictured-car-center)

In seven Linux races the better position reading gained one point on one road. Five roads tied, including both previously unused ones. On the remaining road the trial scored 478 against 575 and missed an early decision. I repeated that road. Both drivers received all 599 decisions. The trial scored **479 with two crashes**, against **575 with one** for the release. I kept the released notebook. [Repeat scorecard](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/pictured-car-center/f-repeat.json) [All first attempts and their clocks](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/pictured-car-center/results.json)

At 12.8 seconds both cameras showed a blue **67**. The driver counted parts of the score as health refills. Swapping 31 pixels in those digits changed when it turned left. [Compare the score pictures](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/pictured-car-center/score-digits.png) · [Follow the next test](https://github.com/lucronn/sdcp/issues/154)

## The racing change that won on Mac and lost on Linux

The racer looks 26 moves ahead. I tried charging it a little for planning beyond the top of the picture. On my Mac that took one road from **342 points and three crashes** to **650 and zero**. On Linux the same trial crashed twice and scored **501**. The released driver crashed once and scored **575**. I kept the released driver. [Watch the two Linux drivers](benchmarks/racing-health/visible-lookahead/seven-roads.mp4#t=0.1) · [Compare all seven roads](https://github.com/lucronn/sdcp/tree/main/benchmarks/racing-health/visible-lookahead)

On one previously unseen road the trial reached **665**, up from **379**, and avoided a crash. On the other it dropped from **661 to 642**. One of the fourteen runs missed a scheduled decision. I kept that run in the results. [All pictured scores, crashes and decision counts](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/visible-lookahead/results.json) · [The first different command on Mac and Linux](https://github.com/lucronn/sdcp/blob/main/benchmarks/racing-health/visible-lookahead/first-different-turn/comparison.json)

## Where a game picture spends its time

On x86 Linux the maze took **61 ms** to get a frame to Chromium's picture timestamp, then **24 ms** to deliver it to Python. In the space game those numbers were **54 ms** and **10 ms**. I tracked all 2,400 frames across four runs. Most of the wait happened before Chrome started encoding the picture. [Watch the game cameras and clocks](benchmarks/maze-control-clock/frame-pacing/draw-stages/game-picture-clocks.mp4#t=0.1) · [Both Linux workers and the original recordings](https://github.com/lucronn/sdcp/tree/main/benchmarks/maze-control-clock/frame-pacing/draw-stages)

I also tried a different Chromium drawing schedule. All 4,768 paired pictures and 1,192 moves matched. The best saving in 30 seconds of play was a tenth of a second. I kept the standard setting. [Eight timed comparisons](https://github.com/lucronn/sdcp/actions/runs/51258090742)

## The February detour

At 14.2 seconds in February the previous player entered a side branch. The trial turned back to check a longer corridor it had just seen. The previous player finished in **4:03.050** and the trial in **3:23.300**, 39.75 seconds sooner. [Watch the original cameras](benchmarks/first-person-maze/seen-junction/february-junction.mp4#t=0.1)

Across May, September, December, April and July all **14,995 moves** and **59,980 pictures** matched. On the unopened January course, both finished in **4:12.150**. Both players finished all seven practice mazes. I selected the trial after its 706 installed tests, both save layouts and four standard games passed. [All seven results](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/seen-junction/games.json) · [Independent Ubuntu checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/seen-junction/verification.json) · [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/longer-corridor-first)

## Five finishes on five previously tested mazes

My previous notebook finished four of these five practice mazes. The new one finished all five. In May a short step left let it see around the wall. It found the exit in **4:18.900** after the previous player timed out at ten minutes. December, April and July kept the same finish times. February took **39.75 seconds longer**. [Five paired games](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/passage-closures/outcomes.json) · [Watch May side by side](benchmarks/first-person-maze/passage-closures/may-passage.mp4#t=0.1)

I froze both notebooks before opening a sixth course. On its first try in September the new player finished in **1:41.850**, down from **1:43.650**. Each of the six games delivered all 2,999 decisions. All 701 installed tests passed, and all 596 controls and decision pictures matched across four standard games. [September first attempts](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/passage-closures/september.json) · [Independent checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/passage-closures/verification.json) · [Download the notebook and tested source](https://github.com/lucronn/sdcp/releases/tag/five-first-person-maze-finishes)

## A sideways step finishes the May maze

The released player timed out after ten minutes. At 10.2 seconds the trial took a 0.15-second step left. The opening moved 158 pixels across the camera, the center cleared, and it walked through. The game printed **4:18.900** at the finish. July stayed at **3:28.550**. February also finished, **39.75 seconds slower**. All three Ubuntu games delivered 2,999 of 2,999 decisions and sent zero controls after the result. [Original scores and controls](https://github.com/lucronn/sdcp/tree/main/benchmarks/first-person-maze/passage-closures) · [Watch the two cameras](benchmarks/first-person-maze/passage-closures/may-passage.mp4#t=0.1)

## Which river pictures can the player skip?

The revised Frogger reader skipped **380 JPEG decodes** and reproduced all **1,344 moves** on the original three courses on both hosts. Ubuntu decision CPU fell 7.2%, 0.7% and 3.0% on May, July and August. Mac CPU rose 13.2% on May. The release keeps its current reader. [Raw timings and source](https://github.com/lucronn/sdcp/tree/main/benchmarks/moving-lanes/transfer/defer-earlier-picture) · [Two live crossings, four stock games and both saves](https://github.com/lucronn/sdcp/blob/main/benchmarks/moving-lanes/transfer/defer-earlier-picture/qualification.json)

On two fresh Ubuntu layouts both players crossed in **9.25 game seconds**, with all 596 pictures matching per pair. The revised notebook passed 696 installed tests and both input layouts. Its 596 controls and decision pictures across the four standard games matched the release. [Optional trial notebook and original native records](https://github.com/lucronn/sdcp/releases/tag/river-earlier-picture-trial)

## Where 30 game seconds go on Linux

On x86-64 Ubuntu, 30 seconds of maze play took **61.9 real seconds**. The organizer spent **51.1 seconds waiting for Chromium to deliver pictures**. Switching off Chrome’s frame-rate limit took 63.4 seconds. Across 16 runs of the maze and the space game, all 4,768 paired camera pictures matched. The new setting missed the 10% speed target in both games on both hosts. [Both hosts’ clocks and verified controls](https://github.com/lucronn/sdcp/tree/main/benchmarks/maze-control-clock/frame-pacing) · [Original cameras and run records](https://github.com/lucronn/sdcp/releases/tag/stock-game-frame-pacing) [Watch the game cameras](benchmarks/maze-control-clock/frame-pacing/two-game-clocks.mp4#t=0.1)

Each ten-minute game gets 14 minutes of real time, an average of **42 real seconds for every 30 seconds of play**. I checked 4,800 pictures from eight maze and space-game openings on two Linux machines. Even if the slowest 10% of picture waits took zero time, those openings would still take **46 to 56 seconds** apiece. The ordinary frames need to arrive faster, too. [All eight clocks and the calculation](https://github.com/lucronn/sdcp/issues/94#issuecomment-7980967836)

## Replaying ten minutes of Frogger in 75 MB

The July recording contains 11,964 distinct pictures. Keeping only the eight most recent pictures in memory cut the Mac verifier’s median peak from **818 MB to 75 MB**. It reproduced all 2,991 moves in each of four fresh processes. The median replay took 21.2 seconds before and 20.9 seconds after. A deliberately truncated JPEG failed verification. [Raw measurements and corruption check](https://github.com/lucronn/sdcp/blob/main/benchmarks/moving-lanes/transfer/defer-earlier-picture/replay-memory/mac.json) · [Full July camera](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/full-packed-onward-july.tar.zst)

On fresh Ubuntu the same verifier went from **953 MB to 140 MB**. Median replay time went from 29.7 to 29.2 seconds. The same 2,991 controls and the same damaged-picture rejection reproduced on both hosts. [Ubuntu measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/moving-lanes/transfer/defer-earlier-picture/replay-memory/ubuntu.json) · [Native verification](https://github.com/lucronn/sdcp/actions/runs/51245227741)

## The two-flower contestant on the four stock games

The revised maze notebook passed its 705 installed tests and both competition input layouts on Ubuntu. All 596 controls and original pictures matched the release across four standard half-minute games. [Frozen notebook](https://github.com/lucronn/sdcp/releases/download/maze-two-visible-flowers-trial/sdcp-contest.ipynb) · [Reproducible source](https://github.com/lucronn/sdcp/releases/download/maze-two-visible-flowers-trial/practice-source.tar.gz) · [Original stock scores and save records](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/stock-qualification.json)

## The October maze with two visible flowers

With 4.6 seconds left, the released player went left and the revised player took the stairs. At the last shared camera the revised player led **285–266**. The wall limit stopped the two runs at 117.65 and 116.2 game seconds, respectively. The registered comparison required 120. [Original scores, pictures and player downloads](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/october.json) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51238618462) [Watch the game cameras](benchmarks/maze-control-clock/last-stairs/two-flowers/october-maze.mp4#t=0.1)

October offered no flowers on the proposed route. On the winning January and August recordings, the revised player reproduced all 2,999 and 599 moves respectively. [Decision traces and the final January images](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/opportunities.json)

## What the final five seconds bought in the maze

The dedicated January pair showed 9,102 points for the release and 9,225 for the challenger. The first different move came at 595.4 game seconds. The three held-out boards supplied no qualifying scoring gain. The first January attempt ended at 9:46, before the new rule could act. The released player remains selected. The video shows the two January cameras. [Scores, clocks and first moves](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/results.json) · [How to reproduce the numbers](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/outcomes.md) [Watch the game cameras](benchmarks/maze-control-clock/last-stairs/last-five-seconds.mp4#t=0.1)

## Reusing two-thirds of the maze pixels

Across 1,448 original game pictures the decoder reused 62,097 of 91,224 bands (68.1%). Every one of the 6.95 billion RGB bytes matched on both machines. Decoding 489 February pictures took 1.699 → 1.600 seconds of Mac CPU (5.8% less) and 3.131 → 3.749 on Ubuntu (19.7% more). The release keeps its existing decoder. [Per-picture timings, source and original tests](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/jpeg-bands/README.md) [Watch the game cameras](benchmarks/maze-control-clock/jpeg-bands/maze-pixel-bands.mp4#t=0.1)

## Checking which parts of a maze JPEG changed

On 105 consecutive February picture pairs the median change covered 21 of 63 horizontal bands. A native experiment returned all 19.2 MB of the original RGB across four controlled pictures, including a change right on a band boundary. The current test asks whether checking for unchanged regions saves CPU once the comparison itself is counted. [Frozen code, controlled cases and timing criteria](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/jpeg-bands/README.md)

## The release decision for the maze scoreboard

The released player stays selected under the registered thresholds. Both save layouts passed. 4 of four short stock games qualified, and the packaged source passed 698 tests. [Selection, scores and source hashes](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/scoreboard-columns/selection.json) · [Both hosts’ timings](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/scoreboard-columns/compared-hosts.json)

## Keep two visible flowers before the exit

The revised maze player now takes the turn toward two visible flowers with 3.6 seconds left on the August replay. All 599 August moves matched the released player, as did every move in February and March. On January's camera it still turned toward the stairs with 4.6 seconds left. The rebuilt notebook passed 705 tests. I registered a separate two-minute October game on Ubuntu to see whether this decision improves an independent score. [Four original decision traces, frozen player and comparison criteria](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/README.md)

## Two hosts read the same maze scoreboards

The one-pass reader used 59.4% less scoreboard CPU on the Mac and 63.0% less on Ubuntu. Across all 599 full decisions the savings were 4.7% and 2.6%, respectively. Both rebuilt players reproduced all 4,796 controls. The timing requirement held the candidate out of the selected release. [All turn timings and fidelity checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/scoreboard-columns/compared-hosts.json) · [Ubuntu originals](https://github.com/lucronn/sdcp/actions/runs/51236849482)

## Reading the maze scoreboard in one pass

The released player made 28,872 small scoreboard crops in two minutes of maze play. A single scan now finds the ink for its existing digit reader. Reading 599 scoreboards took **62.55 ms** of Mac CPU, down from **154.20 ms**. Counting full decisions, including the game pictures, CPU fell **4.7%**. All **4,796** recorded moves matched across four games. [Timings, source and original pictures](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/scoreboard-columns/mac.md)

## Two flowers beat the stairs

Both players had 468 points with 3.6 seconds left. The new rule reached the stairs in 2.8 seconds for 26 points. The released player collected two flowers worth 18 each and won **504–494**. Both delivered all 599 decisions. [Pictured scores, clock and original August game](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/august-score.md) [Watch the game cameras](benchmarks/maze-control-clock/last-stairs/august-two-flowers.mp4#t=0.1)

## Two more boards for the five-second maze rule

March showed 442 points for the release and 442 for the challenger. All 599 pictures and moves matched. August showed 504 points for the release and 494 for the challenger. The first different move came at 116.4 game seconds. February tied at 494. [Both score records](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/held-out.json) · [Original game cameras](https://github.com/lucronn/sdcp/releases/tag/maze-finish-clock) · [Native games](https://github.com/lucronn/sdcp/actions/runs/51234379085)

## Which way to turn with 4.6 seconds left

The released maze player reproduced all 2,999 moves on its original January camera. The new player matched the first 2,976, then turned right toward stairs three steps away. Going up was worth 122 points and a flower was worth 74. The first live attempt ran out of wall time at 9:46, before the five-second rule could act. [See the shared picture and both moves](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/same-picture.png) · [Read the clocks, controls and original recordings](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/original-decision.md)

## Testing the maze clock on a second board

On February 23’s two-minute practice maze, the new final-five-seconds rule and the released player both scored **494 points**. All **599 pictures and moves** matched. The new notebook passed **701 tests**, both save layouts and a separate four-game check that reproduced all 596 stock controls. [Game cameras, measured scores and downloadable notebook](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/february.md)

## How much of the ten-minute maze fits on Linux?

With the same player and 14-minute wall limit, the Mesa renderer took x86-64 from **4:50 to 7:36** of maze play. ARM64 went from **7:48 to 7:23**. Every input due before cutoff was applied. Each run ended one drawn frame short of its last clock tick, and all four hit the time limit before ten game minutes. Mesa stays an experiment. The replay shows the separate Mac run that reached **9,102 pictured points**. [Four clocks, original organizer records and score evidence](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/headless-mesa/README.md) [Watch the game cameras](benchmarks/maze-control-clock/headless-mesa/maze-headless-clock.mp4#t=0.1)

## Recording a minute of maze scores in 1.43 MB

The Mac maze player made the same 299 decisions in a new one-minute run. Its scoreboard archive used **1.43 MB** for pictures represented by **108.5 MB** of distinct full JPEGs. Every picture and command matched, and seven accepted replies landed one frame apart between runs. On the separate ten-minute recording, checking all 2,999 decisions took **1.59 s on x86 Linux** (down from 16.89 s) and **2.09 s on ARM Linux** (down from 18.74 s). [Original measurements, capture command and recording](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/headless-mesa/score-check.md)

## Checking a ten-minute maze score in under a second

The released player reached **9,102 pictured points** on floor 74 in the ten-minute stock Mac maze. Checking all 2,999 decisions from the top 40 rows of each picture took **0.94 seconds**, down from **10.72 seconds** for the full JPEGs. The score download is **14.5 MB** and the full camera is **505.4 MB**. Both reproduced every confirmed score change at the same frame. [Original score strip, four timing pairs and both downloads](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/headless-mesa/score-check.md)

## Smaller replay archives from the same game pictures

Storing the original game JPEGs in play order made two earlier four-game archives **6.70% and 6.76% smaller**. Both passed the 3% target. The six games where I first tried it went from **97.05 MB to 90.46 MB**. I extracted both orders and checked all 8,400 picture paths and 70 control and game receipt files against the originals. New archives use play order by default. The digest-order option reproduced the original download byte for byte. [Measurements, archive command and public source files](https://github.com/lucronn/sdcp/tree/main/benchmarks/flight-closing/stock-clock/steering/held-clearance/archive-order)

## Holding an accepted turn through the next game decision

Across two new two-minute courses, the released player earned **$4,160**, the earlier clearance trial earned **$4,150** and holding its turns earned **$4,150**. The released player stays selected. Sharing identical JPEGs reduced the six-game download from **110.2 MB to 97.0 MB** with every camera path preserved. [Six scorecards and confirmed movements](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/held-clearance/README.md) · [Original game pictures](https://github.com/lucronn/sdcp/releases/download/flight-visible-position-trials/held-clearance-cameras.tar.zst) [Watch the game cameras](benchmarks/flight-closing/stock-clock/steering/held-clearance/hold-one-turn.mp4#t=0.1)

## Steering when the lane closes on two new flights

The two new courses paid **$4,470** for the released player and **$4,300** for the clearance trial. On the original paths the cue signaled within 0.4 seconds before **4 of 12** confirmed losses. The released player stays selected. [All four first games, full clocks and game cash](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/clearance/README.md) · [Original cameras](https://github.com/lucronn/sdcp/releases/download/flight-visible-position-trials/live-clearance-cameras.tar.zst) Both changes moved the pictured ship after 250 ms. The packet showing that movement reached the player after 400 ms. [Watch the game cameras](benchmarks/flight-closing/stock-clock/steering/clearance/live-clearance.mp4#t=0.1)

## One earlier turn before the ship disappears

Reversing one movement 0.4 seconds before a recorded ship loss moved the first loss from **57.8 to 58.6 seconds** on stock and **22.0 to 59.6 seconds** on the second course. Across the two-minute runs the released player earned **$4,300** and the altered runs earned **$4,610** in pictured game cash. Both turns were picked from earlier recordings. A live player still needs a visible cue to choose them. [Four complete games and pictured results](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/before-loss/README.md) · [Original camera downloads](https://github.com/lucronn/sdcp/releases/tag/flight-visible-position-trials) [Watch the game cameras](benchmarks/flight-closing/stock-clock/steering/before-loss/one-earlier-turn.mp4#t=0.1)

## Waiting only after a pictured reserve loss

The reserve-loss trial earned **$4,300** against **$4,300** across the stock and unopened two-minute courses. The trial changed six controls on stock and 14 on the unopened course. All 1,198 decision pictures matched the released player byte for byte. Both players ended with five ships on stock and six on the unopened course. The trial missed the registered game criteria, so the released notebook stays selected. [Per-course cash, best single game, ships and restarts](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/reserves/loss-results.md) · [Three additional camera recordings](https://github.com/lucronn/sdcp/releases/tag/flight-visible-position-trials) [Watch the game cameras](benchmarks/flight-closing/stock-clock/steering/reserves/reserve-loss-steering.mp4#t=0.1)

## Timing the flight reserve counter on the same game pictures

Across four recordings and **7,210 timed calls per reader** on the Mac, the extra work to read the reserve counter fell from a median of **0.61–0.69 ms** using the native HUD crop to **0.013–0.015 ms** using the existing steering picture. That is a **46–47×** difference for this one observation. Both timers ended as soon as the ship count was available. The reduced-image reader matched 3,621 counts and left four blank. [Median and 95th-percentile times](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/reserves/reserve-only-times.json) · [Two-order timing method](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/reserves/timing.py)

## Reading the flight reserve counter in 51 pixels

The small reader matched **3,621 of 3,625** readable full-size ship counts. It left 4 blank and disagreed on 0. It returned a number on 0 of 14 menu pictures. On the Mac the extra work took a median of 13.1–14.7 microseconds per recording, after the normal steering image had been decoded. The 3,645 observations cover the stock holdout, the Ubuntu recording and both first attempts on a fresh course. The reader met the registered conditions on each source. [All four source recordings and exceptions](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/reserves/README.md) [Watch the game cameras](benchmarks/flight-closing/stock-clock/steering/reserves/reserve-icons.mp4#t=0.1)

## Two ways to steer after the ship disappears

The released player earned **$4,490** over the stock and fresh two-minute courses. Waiting for a visible ship earned **$4,450** with the waypoint held and **$4,450** with the route still updating. The six original recordings contain 3,594 decisions. Both movement trials passed 697 source tests. Both trials missed the registered acceptance rule. The released notebook stays selected. [Cash, remaining ships and the first different controls](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/README.md) · [Six original game recordings](https://github.com/lucronn/sdcp/releases/tag/flight-visible-position-trials) [Watch the game cameras](benchmarks/flight-closing/stock-clock/steering/flight-steering.mp4#t=0.1)

## The released maze notebook on four full public contest games

On ARM64, **1 of 4** games qualified. The organizer applied **9,451 of 9,451** decisions it reached. 0 fell within play and went unfilled. Another 2,545 scheduled turns fell after the games stopped. On x86-64, **1 of 4** games qualified. The organizer applied **8,896 of 8,896** decisions it reached. 0 fell within play and went unfilled. Another 3,100 scheduled turns fell after the games stopped. The organizer supplied no raw scores and wrote 0.0 in all eight output rows. Both save layouts passed on each host and each participant served the four games without a callback error. [All eight game results and original archives](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/stock-clock/README.md) · [Native hosts](https://github.com/lucronn/sdcp/actions/runs/51205027608)

## The waypoint after the ship disappears

When the released player lost sight of its ship at 60.6 seconds, it advanced to the next waypoint. The first trial stayed on the previous waypoint. On identical pictures, all 49 later steering differences with a visible ship coincided with different waypoint indices. I froze a second trial that keeps the original waypoints and releases only the movement keys. It reproduced every visible-ship movement across 2,999 stock decisions and 299 Ubuntu decisions. It withheld steering on 253 and 15 pictures respectively. [First movement change](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/fixed-stock.json) · [Second live comparison and acceptance rule](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/waypoint-registration.md)

## Where the flight player keeps steering after losing sight of its ship

In the ten-minute Asteroid Capitalist practice run, the ship counter fell by one on **30** occasions confirmed by two pictures on each side. All 30 times, the player’s detector found no ship in the first picture showing the lower count, and the organizer accepted movement keys on that turn. On 28 occasions the detector also missed the next picture. On Ubuntu, both drops in the one-minute recording showed the same behavior. At 57.8 seconds on the Mac the count fell from eight to seven. The player steered up and left. The next pair with a detected ship began at 61.6 seconds. A paired game can test whether waiting for a fresh position helps the score. [All 30 events](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/ship-returns.json) · [Two Ubuntu events](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/ubuntu-ship-returns.json) · [Replay the measurement](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/ship_returns.py)

## The pictures behind each stock flight balance

The released notebook played **600 seconds** of Asteroid Capitalist on the default stock course. The best single game showed **$3,150**. Across 5 games the recorded total was **$10,550**. The organizer's practice row contained 0.0 and its raw score was unavailable. The practice runner kept **28 original pictures** (1,244,950 bytes) to support the per-game balances. The full camera check covered 3,000 pictures (130,591,826 bytes). On Ubuntu, 299 of 299 shared controls and 299 decision pictures matched. The revised runner saved 4 original pictures over its 60-second flight. Both runners rebuilt the same contestant notebook. The revised suite passed 697 tests. [Game balances and pictures](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/full-game.json) · [Earlier stock circuit](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/earlier-circuit.json) · [Original downloads and updated practice runner](https://github.com/lucronn/sdcp/releases/tag/stock-flight-balance-pictures) [Watch the game cameras](benchmarks/flight-closing/stock-clock/stock-flight.mp4#t=0.1)

## The released player on the July transfer course

The released notebook finished July in **3:28.550**. The alternate-look notebook finished July in **3:28.550**. 11,996 of 11,996 shared game pictures matched. 2,999 of 2,999 shared controls matched. [Both scorecards, original cameras and full control histories](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/selected-july-clock.json) [Watch the game cameras](benchmarks/first-person-maze/opening-bounds/july-finish.mp4#t=0.1)

## Choosing a notebook after the May and July maze trials

The released notebook stays selected. The alternate-look player added no verified finish on the two transfer courses. It reproduced all 8,997 controls on the three previously won recordings and passed 700 installed tests. [Game outcomes and selected notebook](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/selection-review.json)

## Checking the alternate-look maze notebook against the stock games

On native Ubuntu, the alternate-look maze notebook passed 700 tests, both organizer save layouts, and all four stock games. Each of the 596 controls and each of the 596 camera pictures matched the released notebook. The packaged source also reproduced all 2,991 river decisions and 2,093 minefield decisions across seven boards. [Restored measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/compatibility.json) · [Native organizer](https://github.com/lucronn/sdcp/actions/runs/51207371752)

## Checking for longer laps in both complete May games

The earlier player repeated an exact **11.6-second** sequence from 76.4 seconds through the end. The camera showed 45 complete laps, with 2,560 matching pairs of playfield pictures, held keys and choices. The alternate-look player had no exact sequence that lasted at least a minute and completed two laps through the end. Both games timed out. [Full clock measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/full-camera-cycles.json) · [Calculation](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/camera_cycle.py)

## Two first attempts on the unopened July maze

Both notebooks received the same first game picture. The earlier player finished in **3:28.550**. Its organizer recorded 0 missed slots and 0 action errors. It sent 0 further controls after the finish. The alternate-look trial finished in **3:28.550**. Its organizer recorded 0 missed slots and 0 action errors. It sent 0 further controls after the finish. The trial never triggered an alternate turn. 2,999 of 2,999 controls on the shared clock matched. [Both original games, scorecards and control histories](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/july-native.json) [Watch the exhausted-map finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/july-finish.mp4) [Watch the repeated-corridor finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/july-finish.mp4) [Watch the game cameras](benchmarks/first-person-maze/repeated-corridor/july-finish.mp4#t=0.1)

## The full May game after changing a repeated turn

The trial timed out at ten minutes. The earlier camera-steering player timed out at ten minutes. It first changed a turn at **112.8 seconds**. The normal replay reproduced all 2,999 moves and confirmed 8 alternate looks. Both live games received identical camera pictures and chose identical controls up to that decision. No period of 30 seconds or less matched the whole final minute. The parent had 38 different playfield crops in its last minute. The trial had 117. Its organizer recorded 0 missed slots and 0 action errors. [Compared clocks, original archives and photographed turns](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/native-may.json) [Watch the game cameras](benchmarks/first-person-maze/repeated-corridor/may-first-alternate-look.mp4#t=0.1)

## The cost of checking whether a maze route has repeated

Before the map handoff, the same 274 decisions used **113.4 ms** of CPU in the parent and **110.3 ms** in the loop reader. The 95th percentile went from 1.838 to 1.776 ms. While steering from the camera, the same 289 decisions used **148.0 ms** of CPU in the parent and **148.2 ms** in the loop reader. The 95th percentile went from 0.765 to 0.752 ms. Five alternating pairs of fresh Mac processes replayed the original pictures from the Ubuntu game. The comparison ends before the first differing move at 112.8 seconds. [Every timing sample](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/matched-prefix-cpu.json) · [Method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/cycle_timing.py)

## Watching two identical May laps eleven seconds apart

The May player started repeating at **76.4 seconds**. The replay shows one complete lap beside the next. Every one of the **232** paired playfield pictures and its most recent control matches. The timer differs. The player completed 45 laps of the loop before time ran out. [Original frame numbers and measured area](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/may-repeated-lap.json) · [Full decision history](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/repeated-camera.json) [Watch the game cameras](benchmarks/first-person-maze/exhausted-map/may-repeated-lap.mp4#t=0.1)

## A different turn after a repeated camera sequence

At **112.8 seconds** on the original May camera, the new player chose a short left look where the preceding player chose right. It requires three matching sequences of moving views and controls before changing a turn. The package passed 700 tests. On the selected notebook's three winning recordings the new player's controls matched December 2,999/2,999, February 2,999/2,999, April 2,999/2,999. [Original decision and all camera comparisons](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/repeated-corridor/earlier-cameras.json)

## How long the May players repeated the same views

The released player repeated the same playfield pixels, held controls and chosen moves every **21 seconds** from 390.4 seconds to the end. The camera recorded 9 complete cycles. The camera-steering trial repeated the same playfield pixels, held controls and chosen moves every **11.6 seconds** from 76.4 seconds to the end. The camera recorded 45 complete cycles. The comparison uses every supplied decision picture and omits the game's clock. [Periods and the original control sequences](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/repeated-camera.json) · [Method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/camera_cycle.py)

## What happened after the May player ran out of routes

At **55 seconds** the trial ran out of reachable directions on its map and switched to camera steering. It issued 1,886 more controls including that decision. Replaying the release on the trial's pictures confirmed the first different move at **55 seconds**. The released player timed out at ten minutes. The trial timed out at ten minutes. The release next received frame 8, with 0 missing decision slots and 0 action errors over the whole game. The trial next received frame 8, with 0 missing decision slots and 0 action errors over the whole game. [Both full clocks, the handoff and camera hashes](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/native-may.json) · [Original trial camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/exhausted-map-may-ubuntu-51203689867.tar.zst)

## The same May picture, two different moves

The two Ubuntu games received the same pictures and chose the same controls until **12.6 seconds**. The next move differed on the very same picture. The doorway player stepped sideways and the edge moved **109 pixels**. Its map reached 17 positions. The earlier reader recorded 11. The earlier reader timed out. The doorway reader timed out. [Full camera and control comparison](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/may-doorway-fresh-parent.json) [Watch the game cameras](benchmarks/first-person-maze/sloping-doorway/may-doorway-same-opening.mp4#t=0.1)

## Did the faster opening reader recover the missing May turn?

The original May player answered its first picture in 162.7 ms and next received frame 12. Frame 8 was missing. The fresh parent replied in 99.8 ms and next received frame 8. It timed out after ten minutes, with 0 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-may-ubuntu-51202157207.tar.zst) The faster opening reader replied in 73.3 ms and next received frame 8. It timed out after ten minutes, with 0 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/opening-bounds-may-ubuntu-51202162287.tar.zst) [First requests, later controls and both complete game outcomes](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/may-opening-clocks.json)

## Reviewing the doorway change across five native mazes

It added no photographed finish across the five full-game comparisons. The selected notebook has also changed its opening reader. This exact doorway build uses the earlier opening reader. December finished in **4:23.300**. February finished in **3:59.850**. April finished in **1:49.750**. May timed out. June finished in **4:00.350**. [Five outcomes and the selection decision](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/selection-review.json)

## The revised doorway reader on the three original mazes

December finished in **4:23.300**, with 0 controls after the result. Every shared control matched. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/sloping-doorway-december-ubuntu-51201232005.tar.zst) February finished in **3:59.850**, with 0 controls after the result. The first different shared control came at 176.8 seconds. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/sloping-doorway-february-ubuntu-51201232005.tar.zst) April finished in **1:49.750**, with 0 controls after the result. The first different shared control came at 48 seconds. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/sloping-doorway-april-ubuntu-51201232005.tar.zst) [First requests, complete control comparisons and game results](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/three-native-games.json) · [Ubuntu clocks](https://github.com/lucronn/sdcp/actions/runs/51201232005) [Watch the game cameras](benchmarks/first-person-maze/sloping-doorway/april-finish.mp4#t=0.1)

## Why the May player spent nine minutes retracing its steps

On the first May run the player's own map ran out of reachable directions to inspect at **55.2 seconds**. It made another 518 forward moves. The doorway trial closed a previously walked passage at 58.4 seconds. That left 12 uninspected directions outside its eight reachable positions. It made another 461 forward moves. The proposed change switches to the existing camera steering when this map is exhausted. Its first changed control on the recorded May pictures comes at **55.2 seconds**. The selected reader matched all 2,998 controls on those pictures. [Chronological reconstruction and both moves](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/exhausted-map/two-may-maps.json) · [Method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/map_frontiers.py)

## Checking the partly visible doorway in the June maze

The two opening JPEGs matched. Every shared control matched. The released player finished in **4:00.350**, then sent 0 controls. Its map counted 131 forward intervals and 76 distinct positions. The organizer recorded 0 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-june-ubuntu-51200876551.tar.zst) [Watch the released player's finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/june-finish.mp4) The revised player finished in **4:00.350**, then sent 0 controls. Its map counted 131 forward intervals and 76 distinct positions. The organizer recorded 0 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/sloping-doorway-june-ubuntu-51200881098.tar.zst) [Watch the revised player's finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/june-finish.mp4) [Both full game clocks and controls](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/june-native-games.json) [Watch the game cameras](benchmarks/first-person-maze/doorway-floor-crop/june-finish.mp4#t=0.1)

## Two passages the May player actually crossed

The May player stepped right twice. On the first camera the near edge shifted **109 pixels**. On the second it shifted **108 pixels**. After each forward control, the far wall grew in all five measured columns. The player recorded 17 distinct positions on its map, up from 11. Both games timed out after ten minutes. [Camera measurements and video frames](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/may-two-doorways.json) · [Full attempts](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/may-native-games.json) [Watch the game cameras](benchmarks/first-person-maze/sloping-doorway/may-two-doorways.mp4#t=0.1)

## Checking the partly visible doorway in the May maze

The two opening JPEGs matched. The first differing control on their shared clock came at 0.8 seconds. The released player timed out after ten minutes. Its map counted 538 forward intervals and 11 distinct positions. The organizer recorded 1 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-may-ubuntu-51197675747.tar.zst) The revised player timed out after ten minutes. Its map counted 484 forward intervals and 17 distinct positions. The organizer recorded 0 missing slots and 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/sloping-doorway-may-ubuntu-51200871356.tar.zst) [Both full game clocks and controls](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/may-native-games.json)

## Checking the sloping-doorway notebook against the stock games

On native Ubuntu, the sloping-doorway notebook passed 695 tests, both organizer save layouts, and all four stock games. Each of the 596 controls and each of the 596 camera pictures matched the released notebook. The packaged source also reproduced all 2,991 river decisions and 2,093 minefield decisions across seven boards. [Restored measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/compatibility.json) · [Native organizer](https://github.com/lucronn/sdcp/actions/runs/51201236953)

## Timing every decision with the faster opening reader

On the December game, total CPU for all 2,999 decisions went from **891.1 to 834.2 ms** (6.4% less). The 95th percentile went from 2.279 to 2.271 ms. [Five pairs](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/whole-december.json) On the February game, total CPU for all 2,999 decisions went from **376.4 to 351.2 ms** (6.7% less). The 95th percentile went from 1.152 to 1.098 ms. [Five pairs](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/whole-february.json) On the April game, total CPU for all 2,999 decisions went from **403.5 to 392.9 ms** (2.6% less). The 95th percentile went from 1.015 to 0.956 ms. [Five pairs](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/whole-april.json) Each pair replayed identical camera pictures on the Mac. [Whole-game method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor_range_timing.py)

## Selecting the faster opening reader after the three full games

The opening reader is now the selected notebook. Its public package rebuilt byte for byte and passed 695 tests. December finished in **4:23.300**. February finished in **3:23.300**. April finished in **1:52.150**. [Matched first requests and both full game clocks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/three-native-games.json) · [Selection record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/selected.json) · [Download the notebook](https://github.com/lucronn/sdcp/releases/tag/faster-first-maze-picture)

## Verifying the notebook used for the faster opening reader

The packaged source rebuilt the exact notebook used in all three live games. It passed 695 tests, reproduced 5,084 earlier river and minefield controls, and matched all 596 stock controls and their pictures. [Package and three game outcomes](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/tested-package.json) · [Recorded clocks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/three-native-games.json)

## Three full games with the faster opening reader

December finished in **4:23.300**, with 0 controls after the result. The first reply on the matching request went from 97.6 to 86.6 ms. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/opening-bounds-december-ubuntu-51199585873.tar.zst) February finished in **3:23.300**, with 0 controls after the result. The first reply on the matching request went from 97.8 to 119.3 ms. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/opening-bounds-february-ubuntu-51199585873.tar.zst) April finished in **1:52.150**, with 0 controls after the result. The first reply on the matching request went from 118.0 to 73.0 ms. The second decisions arrived on frames 8 and 8. The revised player missed 0 slots and had 0 action errors. [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/opening-bounds-april-ubuntu-51199585873.tar.zst) [First requests, complete control comparisons and game results](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/three-native-games.json) · [Ubuntu clocks](https://github.com/lucronn/sdcp/actions/runs/51199585873) [Watch the game cameras](benchmarks/first-person-maze/opening-bounds/april-finish.mp4#t=0.1)

## Measuring the first maze decision on native Ubuntu

December went from 81.2 to 50.7 ms of first-decision CPU across ten fresh-process pairs (37.6% less). February went from 59.3 to 35.7 ms of first-decision CPU across ten fresh-process pairs (39.8% less). April went from 59.0 to 35.0 ms of first-decision CPU across ten fresh-process pairs (40.7% less). Both save layouts, the four stock games and the 695-test candidate suite passed. [All native samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/ubuntu.json) · [Runner](https://github.com/lucronn/sdcp/actions/runs/51199096583)

## Reading the space beside the May doorway

In the May game, the released notebook turned left at 12.8 seconds. On exactly that picture the revised notebook asks for a three-frame step to the right. The wall recedes across 22 consecutive columns, leaving open floor across 315 of the 600 camera columns. [Original picture and measured edge](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/may-edge.jpg) December kept every one of its 2,999 recorded decisions. February's first change came at 176.8 seconds. April's first change came at 48 seconds. [All four original recordings and choices](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/sloping-doorway/earlier-cameras.json)

## Selecting one notebook for the December, February and April mazes

The combined notebook is the selected release. Its public source rebuilt it byte for byte and passed 693 tests. December finished in **4:23.300**. February finished in **3:23.300**. April finished in **1:52.150**. [Full selection record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/selected.json) · [May transfer](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/may-first-attempts.json) · [Download the selected notebook](https://github.com/lucronn/sdcp/releases/tag/three-first-person-mazes)

## One notebook on three full native maze clocks

December finished in **4:23.300** and sent 0 controls afterward. The organizer recorded 2,999 decisions, 0 missing slots and 0 action errors. [Original December camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-december-ubuntu-51197306519.tar.zst) [Watch the December finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/december-finish.mp4) On Mac, the two December width estimates differed by 5 floating-point steps. [A second Ubuntu host reproduced every native field exactly](https://github.com/lucronn/sdcp/actions/runs/51200014541). February finished in **3:23.300** and sent 0 controls afterward. The organizer recorded 2,999 decisions, 0 missing slots and 0 action errors. [Original February camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-february-ubuntu-51197306519.tar.zst) [Watch the February finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/february-finish.mp4) April finished in **1:52.150** and sent 0 controls afterward. The organizer recorded 2,999 decisions, 0 missing slots and 0 action errors. [Original April camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-april-ubuntu-51197306519.tar.zst) [Watch the April finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/april-finish.mp4) [All three comparisons](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/three-native-courses.json) · [Native games](https://github.com/lucronn/sdcp/actions/runs/51197306519) [Watch the game cameras](benchmarks/first-person-maze/doorway-floor-crop/april-finish.mp4#t=0.1)

## First attempts on the unopened May maze

Lower-crop player timed out after ten minutes, with 0 green camera frames. It answered 2,998 decisions, missed 1 slots and recorded 0 action errors. [Original lower-crop player camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/floor-crop-may-ubuntu-51197671059.tar.zst) Combined player timed out after ten minutes, with 0 green camera frames. It answered 2,998 decisions, missed 1 slots and recorded 0 action errors. [Original combined player camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/doorway-floor-crop-may-ubuntu-51197675747.tar.zst) Every shared control matched. [Opening pictures and complete controls](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/may-first-attempts.json)

## Checking the combined maze notebook against the stock games

On native Ubuntu, the combined notebook passed 693 tests, both organizer save layouts, and all four stock games. Each of the 596 controls and each of the 596 camera pictures matched the released notebook. The packaged source also reproduced all 2,991 river decisions and 2,093 minefield decisions across seven boards. [Restored measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/compatibility.json) · [Native organizer](https://github.com/lucronn/sdcp/actions/runs/51197680020)

## Timing both camera readers on the actual April route

April used **12.2% less decision CPU** for the same 2,999 moves and waits. The 95th percentile went from 0.783 to 0.876 ms. It missed the registered limits. [Five paired measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/same-route-april.json) Both modes used the same notebook, images and recorded route. [Method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/crop_on_same_route.py)

## Timing the first real reply on six April starts

All six 15-second organizer attempts ran. 3 of the three pairs received identical opening pictures and returned identical first moves. On those matched pairs the median first reply went from **64.9 to 54.2 ms**. Time inside the player went from 62.6 to 51.8 ms. The old notebook received the next scheduled decision in 3 of 3 attempts and the revised one in 3 of 3. The revised first reply was faster in 2 of 3 pairs. In pair 2 it went from 56.2 to 106.6 ms. [Each request, reply and later control](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/first-reply-april.json) · [Six original organizer recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/six-april-opening-clocks.tar.zst)

## Finding the maze borders on the first picture

December's first decision used **31.3 → 19.5 ms** of median CPU (37.8% less) across ten fresh-process pairs. All 2,999 prospective decisions matched the preceding notebook. [Samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/december-first.json) February's first decision used **29.5 → 16.7 ms** of median CPU (43.4% less) across ten fresh-process pairs. All 2,998 prospective decisions matched the preceding notebook. [Samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/february-first.json) April's first decision used **35.3 → 19.6 ms** of median CPU (44.4% less) across ten fresh-process pairs. All 2,999 prospective decisions matched the preceding notebook. [Samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/april-first.json) The compared players received the same original camera. The separate organizer clocks measure when the reply actually returns. [See exactly which opening pixels were checked](benchmarks/first-person-maze/opening-bounds/first-picture.jpg) · [Pixel counts and bounds](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/opening-bounds/first-picture.json)

## Timing the two April opening requests

Original survey returned its first move in **65.5 ms**. 1.4 ms prepared the request, 1.6 ms reached the player, 61.8 ms ran the player and 0.6 ms returned the reply. The next delivered decision was frame 8. Distant-wall revision returned its first move in **70.8 ms**. 1.8 ms prepared the request, 1.8 ms reached the player, 66.7 ms ran the player and 0.5 ms returned the reply. The next delivered decision was frame 8. Both cameras reproduced the disputed forward walk. The earlier player turned left and the revised one turned right at 36.2 seconds, before their camera pictures diverged. [Rejoined clocks and cameras](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/timed-distant-april.json) · [Both original recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/clocked-april-round-trips.tar.zst)

## Selecting the notebook that reads a smaller maze picture

The selected contest notebook finished December in **4:12.300** and February in **3:23.500** on Ubuntu. It sent no input after either finish. Reading the lower playfield kept every decision in the original-camera replays. On Mac, total decision CPU fell 30.7% in December and 19.3% in February. On Ubuntu, total decision CPU fell 43.8% in December and 49.0% in February. The public source rebuilt the notebook byte for byte and passed 685 tests. [Download the selected notebook](https://github.com/lucronn/sdcp/releases/tag/exact-maze-floor-crop) · [Selection record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/selected.json)

## Playing both original mazes with a smaller floor view

December finished in **4:12.300** and sent 0 controls after the result. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. Compared with the selected native notebook, 2,998 of 2,998 shared controls and 11,992 of 11,992 shared pictures were identical. February finished in **3:23.500** and sent 0 controls after the result. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. Compared with the selected native notebook, 2,998 of 2,998 shared controls and 11,992 of 11,992 shared pictures were identical. [Watch the February finish](benchmarks/first-person-maze/floor-crop/ubuntu-february-finish.mp4) · [Watch the December finish](benchmarks/first-person-maze/floor-crop/ubuntu-december-finish.mp4) · [Runner](https://github.com/lucronn/sdcp/actions/runs/51195902856) · [Scores and replay checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/ubuntu-original-courses.json) · [Original December camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/floor-crop-december-ubuntu-51195902856.tar.zst) · [Original February camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/floor-crop-february-ubuntu-51195902856.tar.zst)

## Timing the combined player on the same two winning routes

December used **25.9% less decision CPU** for the same 2,999 moves and waits. The 95th percentile went from 1.621 to 1.051 ms. It met the registered limits. [Five paired measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/same-route-december.json) February used **20.2% less decision CPU** for the same 2,998 moves and waits. The 95th percentile went from 0.027 to 0.019 ms. It met the registered limits. [Five paired measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/same-route-february.json) Both modes used the same notebook, images and recorded route. [Method](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/crop_on_same_route.py)

## Running the combined maze player on three earlier cameras

April's Ubuntu camera first changed the decision at 10.6 seconds. The recorded notebook chose to turn left for 9 frames. The combined player chose to turn right for 9 frames. All 2,999 decisions on the December Mac camera were unchanged. All 2,998 decisions on the February Mac camera were unchanged. After the first changed decision the rest of that recording still follows the original player. [Original choices and camera hashes](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/doorway-floor-crop/earlier-cameras.json)

## Checking the exact lower playfield crops on native Ubuntu

December used **43.8% less decision CPU**. The 95th percentile moved from 5.362 to 2.649 ms, with all 2,998 actions unchanged. February used **49.0% less decision CPU**. The 95th percentile moved from 6.118 to 2.587 ms, with all 2,998 actions unchanged. The 685-test suite, both organizer save layouts and the four stock games passed on Ubuntu. [Native scores and samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/ubuntu.json) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/51195169480)

## Two first attempts at the unopened March maze

Earlier notebook finished in **1:19.450**, with 2,988 recorded decisions, 11 missed slots and 0 action errors. [Original earlier notebook camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/march-first-native-wall.tar.zst) Doorway notebook finished in **1:19.450**, with 2,993 recorded decisions, 6 missed slots and 0 action errors. [Original doorway notebook camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/march-first-doorway.tar.zst) The two first attempts matched on 2,982 of 2,982 shared controls and 11,928 of 11,928 shared frames. The doorway notebook used 0 sideways controls. [Scores and original camera checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/march-first-attempts.json)

## Checking the released maze notebook on native April

The selected notebook timed out after ten minutes. Its camera saw green in 0 frames. It recorded 2 walks across 2 estimated locations. All 2,999 recorded decisions reproduced, with 0 missed slots and 0 action errors. [Full measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/selected-ubuntu-april.json) · [Original game camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/returning-width-april-ubuntu-51193374504.tar.zst) · [Native runner](https://github.com/lucronn/sdcp/actions/runs/51193374504)

## From the blocked April doorway to the finish screen

Both notebooks faced the same wall. At 50.2 seconds the earlier one turned left. The revised one stepped right and saw a way through. The second excerpt shows the green exit and the game's printed time of **1:51.950**. The earlier notebook kept walking until the ten-minute limit. Both excerpts play at the organizer's original 20 frames per second. [Camera and timing record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/doorway-and-finish.json) · [Both native runs](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/candidate-ubuntu-april.json) [Watch the game cameras](benchmarks/first-person-maze/center-doorway/april-doorway-and-finish.mp4#t=0.1)

## Center-doorway player finishes the March maze in 1:19.450

The game printed **1:19.450** after the player reached green. The first green patch appeared at 63.3 seconds on the organizer clock, and the results screen arrived at 64.5 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,993 of 2,999 decisions and recorded 0 action errors. [Watch the finish](benchmarks/first-person-maze/full-doorway-j-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-doorway-j-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/march-first-doorway.tar.zst)

## Nearer-wall player finishes the March maze in 1:19.450

The game printed **1:19.450** after the player reached green. The first green patch appeared at 63.3 seconds on the organizer clock, and the results screen arrived at 64.5 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,988 of 2,999 decisions and recorded 0 action errors. [Watch the finish](benchmarks/first-person-maze/full-native-wall-j-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-native-wall-j-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/march-first-native-wall.tar.zst)

## Measuring the maze floor reader on native Ubuntu

December used **14.5% less decision CPU**. The 95th percentile moved from 5.493 to 4.575 ms, with all 2,998 actions unchanged. February used **14.2% less decision CPU**. The 95th percentile moved from 4.115 to 3.453 ms, with all 2,998 actions unchanged. The 684-test suite, both organizer save layouts and the four stock games passed on Ubuntu. The locally measured February camera missed the preregistered target, so the selected notebook stays in place. [Native scores and samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-range/ubuntu.json) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/51194215000)

## Stepping sideways at the April doorway

The doorway notebook finished in **1:51.950**. Its camera saw green in 124 frames. It recorded 36 walks across 30 estimated locations. All 2,999 recorded decisions reproduced, with 0 missed slots and 0 action errors. The first 1,004 camera frames matched the earlier game. At 50.2 seconds it stepped right for three frames. The camera showed 108 more pixels of open passage, and its next forward move brought the end wall 109 pixels closer to the bottom of the picture. [Full measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/candidate-ubuntu-april.json) · [Original game camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/center-doorway-april-ubuntu-51193333687.tar.zst) · [Native runner](https://github.com/lucronn/sdcp/actions/runs/51193333687) [Watch the game cameras](benchmarks/first-person-maze/center-doorway/april-doorway.mp4#t=0.1)

## The part of a maze picture the notebook actually reads

The contest still supplies the original JPEG. Once the reader has located the maze, it asks for the lower playfield, returning **41,760 pixels** from a 175,200-pixel thumbnail. This nine-second replay shows six of the 81 real crop requests on the winning February camera. All 81 returned exactly the corresponding full-thumbnail pixels and all 2,998 decisions replayed unchanged. Across five paired Mac replays, total decision CPU fell 30.7% on December and 19.3% on February. [Original frames and crop coordinates](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/february-floor-film.json) [Watch the game cameras](benchmarks/first-person-maze/floor-crop/february-floor.mp4#t=0.1)

## Reading only the known lower playfield in the maze

December returned 211 bounded crops. Every cropped pixel matched the full thumbnail. Median decision CPU across five alternating pairs went from 1242.8 to 861.5 ms for the whole game. The 95th percentile went from 4.138 to 2.452 ms. [All December samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/december-mac.json) February returned 81 bounded crops. Every cropped pixel matched the full thumbnail. Median decision CPU across five alternating pairs went from 604.9 to 487.9 ms for the whole game. The 95th percentile went from 0.106 to 0.112 ms. [All February samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-crop/february-mac.json) Both Mac games met the fixed CPU and tail targets. All 5,997 recorded decisions and 334 depth readings matched the selected notebook.

## Checking a faster way to read the maze floor

December used **15.2% less decision CPU** across five paired replays. The 95th percentile moved from 1.998 to 1.704 ms. February used **3.5% less decision CPU** across five paired replays. The 95th percentile moved from 0.024 to 0.035 ms. All 5,997 recorded controls and all 334 depth readings stayed identical. February missed the 10% CPU reduction and 5% tail limit, so the current release stays selected. [December samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-range/december-mac.json) · [February samples](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/floor-range/february-mac.json)

## Why the April maze player kept revisiting the same ground

The April notebook last reached a new estimated location at **4:37**. It walked each of its 68 known connections at least six times. All 2,999 original decisions replayed. In six of the 140 directions it marked closed, the camera showed an opening across at least half the view. At 50.2 seconds the revised notebook takes one short step to the right where the original turned away. [Two original pictures](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/original-closed-directions.jpg) · [All six measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/original-closures.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/nearer-wall-april-ubuntu-51190294478.tar.zst) · [First changed decision](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/center-doorway/original-choice.json)

## Following the native April maze for ten minutes

April had 0 green camera frames and timed out. The organizer delivered 2,999 of 2,999 decisions and recorded 0 action errors. During the original three-minute window, 899 of 899 shared controls and 3596 of 3596 shared camera frames matched the first short game. [Runner](https://github.com/lucronn/sdcp/actions/runs/51190294478) · [Scores and replay checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/nearer-wall/full-april-ubuntu.json) · [Original April camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/nearer-wall-april-ubuntu-51190294478.tar.zst)

## Selecting the notebook that finished both original mazes

The selected notebook finished December **4:12.300**, February **3:23.500** on native Ubuntu. It rebuilt from the publicly downloaded source, passed 683 installed tests, matched 596 controls and pictures across the four stock games, and passed both organizer save layouts. [Download the selected notebook](https://github.com/lucronn/sdcp/releases/tag/first-person-maze-pair) · [Native practice cameras](https://github.com/lucronn/sdcp/actions/runs/51189217801) · [Selection record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/returning-width/selected.json)

## Comparing both maze players on an unopened November layout

The August winner finished in **3:31.750**, with 2,998 delivered decisions and 0 action errors. The December winner finished in **3:31.550**, with 2,999 delivered decisions and 0 action errors. The original opening pictures matched. [Both first attempts](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/november-first-comparison.json)

## Playing both original ten-minute mazes on Ubuntu

December finished in **4:12.300** and sent 0 controls after the result. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. February finished in **3:23.500** and sent 0 controls after the result. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. [Watch the February finish](benchmarks/first-person-maze/returning-width/ubuntu-february-finish.mp4) · [Watch the December finish](benchmarks/first-person-maze/returning-width/ubuntu-december-finish.mp4) · [Runner](https://github.com/lucronn/sdcp/actions/runs/51189217801) · [Scores and replay checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/returning-width/ubuntu-original-courses.json) · [Original December camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/returning-width-december-ubuntu-51189217801.tar.zst) · [Original February camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/returning-width-february-ubuntu-51189217801.tar.zst)

December matched within two pixels in 449 of 600 wall-edge columns across the two hosts. February matched within two pixels in 491 of 600 wall-edge columns across the two hosts. The first pictures arrived at 0.05 seconds, before either notebook could act. [Original opening measurements](benchmarks/first-person-maze/returning-width/native-opening-comparison.json) · [Stock and save checks](https://github.com/lucronn/sdcp/actions/runs/51189222453)

## Turn-release player finishes the November maze in 3:31.750

The game printed **3:31.750** after the player reached green. The first green patch appeared at 193.35 seconds on the organizer clock, and the results screen arrived at 196.8 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. [Watch the finish](benchmarks/first-person-maze/full-settled-i-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-settled-i-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/november-first-settled.tar.zst)

## Returning-width player finishes the November maze in 3:31.550

The game printed **3:31.550** after the player reached green. The first green patch appeared at 193.15 seconds on the organizer clock, and the results screen arrived at 196.6 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,999 of 2,999 decisions and recorded 0 action errors. [Watch the finish](benchmarks/first-person-maze/full-return-i-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-return-i-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/november-first-return.tar.zst)

## Download the notebook that finished December and February

The same notebook finished both original mazes. Its public source download rebuilt the notebook byte for byte and passed all 683 tests. On Ubuntu its four stock games kept all 596 controls and pictures, and both organizer save layouts passed. [Download the contest notebook and source](https://github.com/lucronn/sdcp/releases/tag/first-person-maze-pair) · [Watch both finishes](https://github.com/lucronn/sdcp/blob/794560997ef93b550c5e0010b14ca6e095be745f/benchmarks/first-person-maze/returning-width/both-original-mazes.mp4) · [Download verification](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/returning-width/download.json)

## Checking a walk against a nearer wall on native Ubuntu

April delivered 899 of 899 decisions and recorded 0 action errors. Its map recorded 74 walks, compared with 2 on the first Ubuntu run. Its camera had 0 green frames and no verified finish. October delivered 1199 of 1199 decisions and recorded 0 action errors. Its map recorded 27 walks, compared with 47 on the first Ubuntu run. Its camera had 0 green frames and no verified finish. [Runner](https://github.com/lucronn/sdcp/actions/runs/51188406264) · [Scores and camera verification](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/nearer-wall/ubuntu-practice.json) · [Both original recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/nearer-wall-april-october-51188406264.tar.zst)

The earlier and revised Ubuntu runs began with byte-identical pictures on each course. The revised notebook also passed all 677 tests and both save layouts on Ubuntu. All 596 stock-game controls and 596 pictures matched the selected river notebook. [Native stock check](benchmarks/first-person-maze/nearer-wall/native-stock.json) · [Runner](https://github.com/lucronn/sdcp/actions/runs/51188626669)

## One notebook finishes both original mazes

The previous notebook timed out on both ten-minute layouts. This one took one extra look at each opening to measure how wide the passage was. It finished December in **3:19.250** and February in **1:34.950**. The two game cameras and the routes it estimated play side by side. Across both runs, the organizer delivered 5,997 of 5,998 decisions and recorded zero action errors. The player waited on all 4,678 decisions after the finishes. [Watch both runs in 21 seconds](benchmarks/first-person-maze/returning-width/both-original-mazes.mp4#t=0.1) · [Verify the scores and original camera archives](benchmarks/first-person-maze/returning-width/both-original-mazes.json) · [Native Ubuntu retest](https://github.com/lucronn/sdcp/actions/runs/51189217801)

## Revisiting the photographed walls on both original mazes

December used 1 additional looks and established a width from the returning sides. The route estimated 105 steps. The game printed **3:19.250**. [Original camera and score](https://github.com/lucronn/sdcp/issues/144#issuecomment-7970528794) February used 1 additional looks and established a width from the returning sides. The route estimated 41 steps. The game printed **1:34.950**. [Original camera and score](https://github.com/lucronn/sdcp/issues/144#issuecomment-7970536252) [Both complete route records](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/return-view-full-courses.json)

## Nearer-wall mac player finishes the April maze in 2:00.550

The game printed **2:00.550** after the player reached green. The first green patch appeared at 100.95 seconds on the organizer clock, and the results screen arrived at 105.6 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 899 of 899 decisions and recorded 0 action errors. [Watch the finish](benchmarks/first-person-maze/native-wall-c-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/native-wall-c-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/nearer-wall-april-mac.tar.zst)

## Return-view player finishes the February maze in 1:34.950

The game printed **1:34.950** after the player reached green. The first green patch appeared at 74.2 seconds on the organizer clock, and the results screen arrived at 80 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,998 of 2,999 decisions and recorded 0 action errors. [Watch the finish](benchmarks/first-person-maze/full-return-b-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-return-b-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/recheck-pictured-width-february.tar.zst)

## Return-view player finishes the December maze in 3:19.250

The game printed **3:19.250** after the player reached green. The first green patch appeared at 183.1 seconds on the organizer clock, and the results screen arrived at 184.3 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 2,999 of 2,999 decisions and recorded 0 action errors. [Watch the finish](benchmarks/first-person-maze/full-return-a-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-return-a-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/recheck-pictured-width-december.tar.zst)

## Measuring a step the distant wall barely shows

On Ubuntu, the April player walked the same stretch twice. The before-and-after game pictures outside the timer matched exactly between the two walks. Each time the distant wall grew by just one pixel, from 26 to 27. A nearer wall grew from 77 to 95 pixels. In October the same check found a nearer wall growing from 72 to 81 pixels. The revised reader recognized both walks and counted none of the 471 recorded turns as a forward step. [Watch the 10-second replay](benchmarks/first-person-maze/nearer-wall/ubuntu-walks.mp4#t=0.1) · [Measurements](benchmarks/first-person-maze/nearer-wall/measurements.json) · [Native Ubuntu test](https://github.com/lucronn/sdcp/actions/runs/51188406264)

## Checking the later width measurement on both original mazes

On December the turn-release control estimated 3 forward steps in its first minute and the revised notebook estimated 12. The revised ten-minute game had no verified finish. On February the turn-release control estimated 23 forward steps in its first minute and the revised notebook estimated 23. The revised ten-minute game had no verified finish. [Full scores and photographed arrivals](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/returning-width-original-courses.json) · [Original openings and controls](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/turn-release-original-openings.tar.zst) · [December distance measurement](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/measuring-the-walk.mp4)

## Calibrated player on the full February maze

The ten-minute camera contained 0 green sightings and no verified finish.  The organizer delivered 2,999 of 2,999 decisions and recorded 0 action errors. [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-rotation-b-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/returning-passage-february.tar.zst)

## Checking the August fix on the October maze

The revised player finished October in **3:17.900**. It sent 0 controls on the result screen. The earlier side-wall notebook finished this layout in 3:18.900. The same revised notebook finished August in 2:40.700 and waited on all 2,269 remaining decisions. [Both October camera comparisons](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/turn-release-october-transfer.json) · [Full October result](https://github.com/lucronn/sdcp/issues/144#issuecomment-7970292321) · [Watch the August finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-settled-f-finish.mp4)

## Turn-release player finishes the October maze in 3:17.900

The game printed **3:17.900** after the player reached green. The first green patch appeared at 181.85 seconds on the organizer clock, and the results screen arrived at 182.95 seconds. The full camera download reproduced the finish and both printed times. The player sent 0 further forward controls on the results screen. The organizer delivered 1,198 of 1,199 decisions and recorded 0 action errors. [Watch the finish](benchmarks/first-person-maze/settled-h-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/settled-h-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/turn-release-october.tar.zst)

## Playing the first-person maze on native Ubuntu

April delivered 899 of 899 decisions and recorded 0 action errors. Its camera had 0 green frames and no verified finish. October delivered 1199 of 1199 decisions and recorded 0 action errors. Its camera had 0 green frames and no verified finish. [Runner](https://github.com/lucronn/sdcp/actions/runs/51184992210) · [Scores and camera verification](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/ubuntu-practice.json) · [Both original recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/ubuntu-april-october-51184992210.tar.zst)

The April course used the same seed on Mac and Ubuntu, yet the very first cameras differed before either player moved. The Mac faced a red wall 111 pixels high. Ubuntu faced a corridor with a gray end wall 24 pixels high. The two wall edges differed by at least eight pixels in 154 of 600 columns. In October all 600 opening wall edges agreed within two pixels. These camera checks describe the opening view only. [See the two April starts](benchmarks/first-person-maze/april-before-input.png) · [Measurements from the original cameras](benchmarks/first-person-maze/original-cross-host-openings.json)

## Calibrated player on the full December maze

The ten-minute camera contained 0 green sightings and no verified finish.  The organizer delivered 2,995 of 2,999 decisions and recorded 0 action errors. [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-rotation-a-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/returning-passage-december.tar.zst)

## Download the maze player that stops at the finish

The April player finished in **2:00.550** and waited on all 372 remaining turns. The publicly downloaded source rebuilt the exact notebook and passed 673 tests. The four stock games matched 596 controls and pictures on Ubuntu, and both notebook save layouts passed. [Download the candidate and source](https://github.com/lucronn/sdcp/releases/tag/pictured-maze-finish) · [Watch the April finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/result-aware-april.mp4) · [Check the public download](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/result-screen/download.json)

## Waiting for a turn to finish on the August maze

The original player issued 2 movement commands while a prior key was still held during mapped navigation. The revision did this 0 times. It waited on a held key at 1 decisions and compared 11 pairs of pictures after delayed movement. The earlier route recorded 31 accepted steps and the revised route recorded 78. The game printed 2:40:700 on the result. The organizer delivered 2,994 of 2,999 decisions, with 0 action errors. [Original cameras and outcome](https://github.com/lucronn/sdcp/issues/144#issuecomment-7970105117) · [Both route reports](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/august-turn-release.json)

The August winner waited on all **2,269** turns after the result appeared. It passed 677 tests and both save layouts on Ubuntu. All 596 stock-game controls and 596 pictures matched the selected river release. [Ubuntu verification](https://github.com/lucronn/sdcp/actions/runs/51184302050) · [Stock reports](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/turn-release/native-stock.json)

## Both maze notebooks pass the Ubuntu stock games

Side-wall player passed 671 tests and both notebook save layouts. It matched 596 of 596 controls and 596 pictures across the four stock games. [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51180129044) Result-aware player passed 673 tests and both notebook save layouts. It matched 596 of 596 controls and 596 pictures across the four stock games. [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51181845622) [Side-wall report](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/remembered-walls/native-stock.json) · [Result-aware report](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/result-screen/native-stock.json)

## Release-aware player finishes the August maze in 2:40.700

The game printed **2:40.700** after the player reached green. The first green patch appeared at 144.65 seconds on the organizer clock, and the results screen arrived at 145.75 seconds. The full camera download reproduced the finish and both printed times. It waited on all 2,269 remaining decisions. The organizer delivered 2,994 of 2,999 decisions and recorded 0 action errors. [Watch the camera and route together](benchmarks/first-person-maze/august-camera-and-map.mp4#t=0.1) · [Watch the finish](benchmarks/first-person-maze/full-settled-f-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-settled-f-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/august-after-turn-release.tar.zst)

The 19-second replay pairs the game camera with the route the player estimated as it walked. It recorded 78 walks. On the same August layout its earlier winning time was 3:25.500, 44.8 seconds slower. [Replay verification](benchmarks/first-person-maze/august-route-replay.json)

## Original player on the full February maze

The ten-minute camera contained 0 green sightings and no verified finish.  The organizer delivered 2,985 of 2,999 decisions and recorded 0 action errors. [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-b-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/original-full-february.tar.zst)

## Measuring a walk from five pixels of wall growth

In the December maze the earlier player measured its walking speed after three movement frames. In the original image the far wall had grown from 24 to 25 pixels. The revision waited until all seven sampled columns reached 29 pixels. That took 21 movement frames. The original pictures and input receipts reproduced both measurements after download. [Watch the measurement](benchmarks/first-person-maze/measuring-the-walk.mp4) · [Read the native pixel counts](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/december-walking-scale.json) · [Original images and control receipts](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/december-walking-scale.tar.zst)

## Checking post-win controls in a live April maze game

Earlier player had 0 green frames and no verified finish. It missed 16 decisions and recorded 0 action errors. Result-aware player finished in **2:00.550** on the game clock and sent **0** further movement commands. It missed 0 decisions and recorded 0 action errors. After replaying the completed round, a different real opening camera made the same player turn to find the floor. [Watch the revised finish](benchmarks/first-person-maze/result-aware-april.mp4#t=0.1) · [Both scorecards](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/live-result-screen.json) · [Both complete recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/wait-after-winning-april.tar.zst)

## Original player on the full December maze

The ten-minute camera contained 0 green sightings and no verified finish.  The organizer delivered 2,989 of 2,999 decisions and recorded 0 action errors. [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-a-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/original-full-december.tar.zst)

## Side-wall player finishes the October maze in 3:18.900

The game printed **3:18.900** after the player reached green. The first green patch appeared at 182.85 seconds on the organizer clock, and the results screen arrived at 183.95 seconds. The full camera download reproduced the finish and both printed times. The player sent 2,078 further forward controls on the results screen. The organizer delivered 2,996 of 2,999 decisions and recorded 0 action errors. [Watch the finish](benchmarks/first-person-maze/full-remembered-h-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-h-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-remembered-october.tar.zst)

Across three practice builds, the game printed **2:38.750** on April, **3:25.500** on August and **3:18.900** on October. [See the three original finish screens together](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/three-maze-finishes.jpg)

## The full October maze with remembered side walls

The ten-minute October game delivered 11,984 pictures. The player answered 2,996 of 2,999 turns and recorded 0 action errors. The camera showed green in 22 frames. Arrival requires a finish check. The first minute shared 170 matching decisions and 122 matching pictures with its earlier short run. [Game record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-october.json) · [Original game and notebook](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-remembered-october.tar.zst)

## Side-wall player on the full August maze

The ten-minute camera contained 0 green sightings and no verified finish.  The organizer delivered 2,990 of 2,999 decisions and recorded 0 action errors. [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-f-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-remembered-august.tar.zst)

At 66.0 seconds the player started walking while the organizer still reported the right-turn key held. The camera was still rotating. The revised player waits on that recorded frame and passed 677 source tests. [Replay the disputed decision](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/settled-build.json) · [Follow the full August retest](https://github.com/lucronn/sdcp/issues/144#issuecomment-7969707935)

## The full August maze with remembered side walls

The ten-minute August game delivered 11,960 pictures. The player answered 2,990 of 2,999 turns and recorded 0 action errors. The camera never showed the green exit. The first minute shared 165 matching decisions and 114 matching pictures with its earlier short run. [Game record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-remembered-august.json) · [Original game and notebook](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-remembered-august.tar.zst)

## Floor-seeking player finishes the August maze in 3:25.500

The game printed **3:25.500** after the player reached green. The first green patch appeared at 189.5 seconds on the organizer clock, and the results screen arrived at 190.55 seconds. The full camera download reproduced the finish and both printed times. The player sent 2,045 further forward controls on the results screen. The organizer delivered 2,996 of 2,999 decisions and recorded 0 action errors. [Watch the finish](benchmarks/first-person-maze/full-lookout-f-finish.mp4#t=0.1) · [Recorded result](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-lookout-f-finish.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-first-look-august.tar.zst)

## Ten minutes after looking for a passage in August

The ten-minute August game delivered 11,984 pictures. The player answered 2,996 of 2,999 turns and recorded 0 action errors. The camera showed green in 21 frames. Arrival requires a finish check. The first minute shared 134 matching decisions and 414 matching pictures with its earlier short run. [Game record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-first-look-august.json) · [Original game and notebook](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-first-look-august.tar.zst)

## First verified first-person maze finish

The five-column player found the green exit in the April maze. The game printed **2:38.750** for both its time and its new high score. On the organizer clock, green first appeared at 139.2 seconds. The finish screen appeared at 143.8 seconds. A fresh download reproduced the green approach, three consecutive result frames and the printed time. The ten-minute recording had two missed decisions and zero action errors.

The original notebook sent 2,281 more forward commands after winning. The result-screen revision reproduced all 716 decisions before the finish and waited on all 2,281 remaining turns in the same recorded game. The combined notebook rebuilt and passed 673 tests. [Watch the finish](benchmarks/first-person-maze/first-finish-april.mp4#t=0.1) · [Score and replay](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/first-maze-finish.json) · [Full original camera](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-strip-april.tar.zst)

## Scoring a finished maze recording once per distinct picture

On April, 11,988 delivered frames contained 2,868 distinct JPEGs. Reusing the verified color count for each identical image reduced median referee CPU from **31.7 to 7.6 seconds** across two runs per version. The score, first green frame, controls and missed decisions all matched. The August control with 1,188 distinct images also matched. [Measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/review-cpu.json) · [Timing harness](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/review_timing.py)

## Ten minutes following distant walls in April

The ten-minute April game delivered 11,988 pictures. The player answered 2,997 of 2,999 turns and recorded 0 action errors. The camera showed green in 92 frames and the completion card displayed **2:38.750**. [Verified finish](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/first-maze-finish.json) The first minute shared 142 matching decisions and 130 matching pictures with its earlier short run. [Game record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-strip-april.json) · [Original game and notebook](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-strip-april.tar.zst)

## Reaching the same October maze junction 22.4 seconds earlier

The two players followed the same first 22 steps. The camera matched at 19 arrivals. On step 21, the earlier player arrived at **57 seconds** and the player that remembered the side walls arrived at **34.6 seconds**.

In one minute, the players recorded 22 and 34 forward steps. The revised player passed over 22 side checks, missed 0 decisions, and recorded 0 action errors. Neither camera showed the green exit. Five alternating replay pairs put the earlier player at 465 ms of decision CPU and the revised player at 448 ms for their respective minutes. [Watch the two arrivals](benchmarks/first-person-maze/october-junction.mp4#t=0.1) · [Pictures, decisions and timings](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/remembering-walls-october.json) · [Both full first-minute recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/remembered-october.tar.zst)

## Ten minutes in the July maze

The ten-minute July game delivered 11,996 pictures. The player answered 2,999 of 2,999 turns and recorded 0 action errors. The camera never showed the green exit. The first minute shared 299 matching decisions and 1,196 matching pictures with its earlier short run. [Game record](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/full-survey-july.json) · [Original game and notebook](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/full-survey-july.tar.zst)

## Reaching the same August maze junction 11 seconds earlier

The two players followed the same first 22 steps. The camera matched at 16 arrivals. On step 21, the earlier player arrived at **57.4 seconds** and the player that remembered the side walls arrived at **46.4 seconds**.

In one minute, the players recorded 22 and 28 forward steps. The revised player passed over 15 side checks, missed 1 decision, and recorded 0 action errors. Neither camera showed the green exit. Five alternating replay pairs put the earlier player at 376 ms of decision CPU and the revised player at 421 ms for their respective minutes. [Watch the two arrivals](benchmarks/first-person-maze/remembering-the-wall.mp4#t=0.1) · [Pictures, decisions and timings](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/remembering-walls-august.json) · [Both full first-minute recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/remembered-august.tar.zst)

## Testing the August maze change on an unopened September course

Earlier player answered 297 of 299 turns and recorded 0 action errors. The first photographed approach began at 8.8 seconds. Its camera never showed the exit. Revised player answered 299 of 299 turns and recorded 0 action errors. The first photographed approach began at 7.6 seconds. Its camera never showed the exit. [Matched pictures and moves](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/first-look-september.json) · [Original recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/first-look-september.tar.zst)

## Turning away from the wall in the August maze

The earlier player spent its whole minute facing a wall. The game gave the revised player the same opening. Turning brought the floor into view after one second. It walked at 7.8 seconds. The same wall grew from 110 to 126 pixels. The player answered 297 of 299 decisions, missed 2 and recorded 0 action errors. Its camera never showed the exit. [Watch the two players](benchmarks/first-person-maze/turning-away-from-a-wall.mp4#t=0.1) · [Both camera checks](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/first-look-august.json) · [Original recordings](https://github.com/lucronn/sdcp/releases/download/first-person-maze-practice/first-look-august.tar.zst)

## Following a distant wall out of an April dead end

At 52.2 seconds the older maze player lost its place. Looking at five columns of the original picture showed that it had moved. The same far wall grew from 24 to 27 pixels. The new player kept its route and walked farther. At 58.4 seconds a second walk grew the wall from 32 to 35 pixels.

April went from 18 to 22 forward movements recognized in one minute. August opened facing a wall and both players stood still. Each revised run answered 299 of 299 decisions, recorded zero action errors and never saw the exit. [Photographs and results](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/original-strip-games.json) · [Original recordings](https://github.com/lucronn/sdcp/releases/tag/first-person-maze-practice)

## Checking maze movement on three layouts

The player measured walking distance from the two side walls. April went from 0 to 18 accepted forward steps. The revision answered 299 of 299 decisions. July went from 20 to 12 accepted forward steps. The revision answered 299 of 299 decisions. August went from 0 to 0 accepted forward steps. The revision answered 299 of 299 decisions. The three revised cameras contained no green exit. The step counts describe the player's own route estimate.

The earlier survey also played the full ten-minute April clock. It answered 2,999 of 2,999 decisions and recorded 0 action errors. The first minute shared 299 identical decisions and 1,196 identical pictures. Its camera never showed the exit. [All recorded results](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/optical-games.json) · [Three-resolution measurements](https://github.com/lucronn/sdcp/blob/main/benchmarks/first-person-maze/wall-widths.json) · [Original games and notebooks](https://github.com/lucronn/sdcp/releases/tag/first-person-maze-practice)

At 27.4 seconds in the two original July games, both notebooks walked for six frames. The photographed wall grew from 46 to 51 pixels across five columns. At 28.0 seconds the earlier notebook turned left and the revised one turned right. The actual cameras diverged 0.3 seconds later. Repeating the older April trial reproduced the missed 0.4-second slot and its 45 right turns. [Five-column measurement and April repeat](benchmarks/first-person-maze/distant-walk-july-check.json)

## Selecting the connected-log river player

The combined notebook is now the selected release. It filled **3 of 5 bays** on the July river. Each native Ubuntu crossing preserved all 149 controls and 596 pictures. The four stock games kept all 596 controls and pictures, both save layouts passed, and the released source rebuilt the notebook and passed 649 tests. [Download the release](https://github.com/lucronn/sdcp/releases/tag/connected-river-logs) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51173870103) · [First July game and native reports](https://github.com/lucronn/sdcp/tree/main/benchmarks/moving-lanes/transfer/packed-onward)

## The faster river reader plays its own full July game

The combined notebook filled **3 of 5 bays** on its first full July practice game. The camera confirmed the landings at 33.6, 173, 229 seconds. It answered 2,991 of 2,999 decisions, missed 8 and recorded 0 action errors. A second score from the publicly downloaded game and notebook reproduced these results. [Full scorecard](https://github.com/lucronn/sdcp/blob/main/benchmarks/moving-lanes/transfer/packed-onward/first-live-july.json) · [Original game](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/full-packed-onward-july.tar.zst)

## Measuring a quarter turn in a first-person maze

The player turned until three familiar views came back. On both the April maze and an unopened July maze, a full turn took **36 input frames**. That gave it a nine-frame quarter turn to check a side passage, walk through it and turn back. It recorded **11 estimated positions on April and 15 on July**. Both runs answered all 299 decisions. Neither found the green exit in one minute. [Watch the measured turn and the route it draws](benchmarks/first-person-maze/measuring-a-turn.mp4#t=0.1) · [Both original camera checks](benchmarks/first-person-maze/survey-results.json)

On April, a late first reply made the opening picture repeat. The next player turned 45 times and never started walking. July ran all 299 decisions and yielded 21 estimated positions. Neither run showed the exit. [First-attempt results and the three-resolution camera check](benchmarks/first-person-maze/#a-distant-wall-and-a-missed-frame)

## Three frogs home on the July river

At 90 seconds, both players had one frog home. On the full clock, the earlier player lost at 1:52. The revision chose a log that connected to the next lane and got frogs home at **2:53 and 3:49**, for **3 of 5**. Its game ended at 4:09. The revised run missed two of 2,999 decision slots and had zero action errors. [Watch the 12-second side-by-side](benchmarks/moving-lanes/transfer/onward-logs/the-next-log.mp4#t=0.1) · [Both full scorecards](benchmarks/moving-lanes/transfer/onward-logs/full-july.json) · [Original ten-minute games](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/full-onward-july.tar.zst)

## The maze player stops turning in circles

On April, its longest stretch without walking fell from **50 to 11 seconds**. Three original photographs show it moving toward the same wall after the turn. On a fresh June maze every move matched the previous player. Neither found the exit. A separate change cut median decision CPU by **50% on April and 47% on June** on Mac, preserving all 598 moves. [See the step](benchmarks/first-person-maze/walking-again.jpg) · [Both games and measurements](benchmarks/first-person-maze/#walking-again-after-a-repeated-turn)

## Turning at the pictured side passage

On February, both notebooks opened on the same JPEG. The first changed shared move came at 2.2 seconds (w to ArrowRight). The earlier player answered 299 of 299 decisions and the revision answered 299. Neither saw a green exit in the delivered frames.

On April, both notebooks opened on the same JPEG. The first changed shared move came at 1.4 seconds (ArrowRight to skip). The earlier player answered 299 of 299 decisions and the revision answered 299. Neither saw a green exit in the delivered frames. [Matched cameras and complete results](benchmarks/first-person-maze/side-passage-results.json) · [Two opening photographs](benchmarks/first-person-maze/two-openings.jpg)

The April trial stopped walking at 10 seconds. It then turned right **125 times** while waiting for a clearer view. Its clearest view missed its walking threshold by 1.7 percentage points. [The actual picture](benchmarks/first-person-maze/april-best-view.jpg) · [Replay of all 299 moves](benchmarks/first-person-maze/april-turn-loop.json)

## The faster river reader is the selected release

The new notebook is available after all four Ubuntu jobs passed. It returned the same **1,346 moves** on three river recordings with **25.3–28.4% less decision CPU**. The two native crossing pairs each preserved all 149 decisions and 596 pictures. All 596 stock-game decisions and pictures matched. Both save layouts passed, the released source rebuilt the notebook exactly, and all 647 tests passed. [Download the notebook and verified source](https://github.com/lucronn/sdcp/releases/tag/packed-lane-motion) · [Watch the motion reader](benchmarks/moving-lanes/transfer/packed-motion/river-motion.mp4#t=2.5) · [Source, samples and controls](benchmarks/moving-lanes/transfer/packed-motion/)

## The first turn in a first-person maze

Both notebooks start from the same photograph. The released player never turns its head. The trial walks to the end of the corridor and turns right at **7.4 seconds**, using the height of the wall above the floor. Neither player found the green exit in a minute. The trial missed one decision. [Watch their first ten seconds](benchmarks/first-person-maze/first-turn.mp4#t=0.1) · [Compare all controls and both original games](benchmarks/first-person-maze/)

On a second layout the trial walked past a side opening visible on the right. Both notebooks answered all 299 decisions and neither saw the green exit. The next trial turns toward that opening and checks the next picture before steering again. [Two photographed layouts](benchmarks/first-person-maze/two-openings.jpg) · [February first attempts](benchmarks/first-person-maze/february.json)

## The same 1,346 moves with 25–28% less CPU on Ubuntu

The faster reader repeated every move on three original river games. Ubuntu measured **25.3% less decision CPU on May, 28.4% on July and 28.0% on August** across five pairs per game. It gave the same answer on all 9,045 measurements of moving cars and logs. The 95th-percentile decision time also fell on each course. [Watch how it reads a log](benchmarks/moving-lanes/transfer/packed-motion/river-motion.mp4#t=2.5) · [Ubuntu measurements and raw samples](benchmarks/moving-lanes/transfer/packed-motion/ubuntu-timing.json)

I also put the five-bay release in an unfamiliar first-person maze. In a minute it answered **299 of 299 turns**, moved 62 times and never turned its head. It never caught sight of the green exit. The new visual steering trial uses the boundary between wall and floor to choose when to look around. [Opening photograph](benchmarks/first-person-maze/opening.jpg) · [Maze study and frozen experiment](benchmarks/first-person-maze/)

## Reading the same river with 18–33% less decision CPU

The latest experiment compares the movement of logs and cars using packed pixel strips. On three original 90-second recordings, full decision CPU fell **25.7% on May**, **32.6% on July** and **18.1% on August**. It returned all **1,346 original moves** and the same **9,045 motion readings**. Each game was measured five times per version on an Apple M4. [Watch the lane measurement](benchmarks/moving-lanes/transfer/packed-motion/river-motion.mp4#t=2.5) · [Timing samples, source and tests](benchmarks/moving-lanes/transfer/packed-motion/)

The five-bay notebook is now the selected release. It won its own first May game at **86.4 seconds**, crossed both native Ubuntu layouts at **9.25 seconds**, and matched all 596 short stock-game controls and pictures. Both save layouts passed, and its released source rebuilt the notebook and passed 644 tests. [Download the selected release](https://github.com/lucronn/sdcp/releases/tag/five-bay-crossing) · [Original qualification records](benchmarks/moving-lanes/transfer/open-bays/combined/)

The separate log-choice experiment filled **5 of 5 on May, 1 of 5 on July and 3 of 5 on unseen August**. The earlier player filled the same bays on each course. On August they made the same move on all 448 shared turns. [Six live games and originals](benchmarks/moving-lanes/transfer/onward-logs/)

## The same picture, two different finishes

Both players got four frogs home on the March course. At **85.8 seconds** the earlier player went up and the revised player went left. The revised player filled the last bay at **116.8 seconds**. The earlier game ended at **130.65 seconds** with one bay empty. The two cameras match for the first 1,720 pictures. [Watch the 13-second comparison](benchmarks/moving-lanes/transfer/open-bays/full-clock/the-fifth-frog.mp4#t=0.1) · [Jump to the fifth landing](benchmarks/moving-lanes/transfer/open-bays/full-clock/the-fifth-frog.mp4#t=9) · [Originals and scorecard](benchmarks/moving-lanes/transfer/open-bays/full-clock/)

The faster build also won its own first live May game, filling the fifth bay at **86.4 seconds** and answering **449 of 449** turns. Its first game took 11.4 seconds longer than the earlier May win. Their first different move came at 12.8 seconds. [Live scorecard](benchmarks/moving-lanes/transfer/open-bays/combined/first-live-may.json) · [Fifth frog home](benchmarks/moving-lanes/transfer/open-bays/combined/fifth-home.jpg)

On July the new revision stepped back at **47.4 seconds** and tried different logs. Both live players still got **one of five** frogs home. At 43.6 seconds the frog was near the left edge and the last pair of overlapping logs was leaving on the right. The next 231 decisions showed no overlap wide enough for a forward hop. [See the two original pictures](benchmarks/moving-lanes/transfer/onward-logs/last-july-overlap.jpg) · [Live games and measurements](benchmarks/moving-lanes/transfer/onward-logs/)

## Five frogs home in 75 seconds

On the May course the previous player filled three bays. The revised player steered toward the two empty bays on the left and filled all five. The camera showed **You Win! at 75.0 seconds**. It received 448 of 449 turns. The fifth frog’s trip is visible through all eleven rows. [Watch the 12-second side-by-side](benchmarks/moving-lanes/transfer/open-bays/five-frogs-home.mp4#t=0.1) · [Jump to the win](benchmarks/moving-lanes/transfer/open-bays/five-frogs-home.mp4#t=11) · [Pictures, inputs and first attempts](benchmarks/moving-lanes/transfer/open-bays/)

Giving the previous player ten minutes on March explained why its four-bay game stopped. With only the leftmost bay empty, the last frog rode a log to the right edge. The camera showed Game Over at **130.65 seconds**. [Watch the last log](benchmarks/moving-lanes/transfer/river-edges/full-clock/the-last-log.mp4#t=6) · [Full ten-minute record](benchmarks/moving-lanes/transfer/river-edges/full-clock/)

On unseen July traffic, both notebooks filled **1 of 5** at **33.6 seconds**. The second frog reached the river, where each player waited on 174 of 181 decisions on the same lane. [Fresh-course finish](benchmarks/moving-lanes/transfer/open-bays/fresh-course-finish.jpg) · [Both first attempts](benchmarks/moving-lanes/transfer/open-bays/july.json)

I replayed both July games to find out why. Both rows of logs moved right together. Across **175 decisions** in each game, the frog never saw a safe hop straight ahead. The next test is whether it can choose a better log one lane earlier. [Measurements on the original pictures](benchmarks/moving-lanes/transfer/open-bays/july-platforms.json)

Putting the faster color reader into the winning notebook cut decision CPU from **7.47 to 4.37 seconds** on the May recording. It made the same 448 moves. [All ten runs and the combined notebook patch](benchmarks/moving-lanes/transfer/open-bays/combined/)

## The same 1,347 moves with 25–40% less decision CPU

I changed how the contest notebook compares the colors in a lane. Across three Frogger recordings it made every original move and read every open bay the same way. CPU time for 449 decisions fell from **7.2 to 5.4 seconds** on March, **7.4 to 4.4** on May and **7.6 to 5.1** on June. The games still ran on the same 90-second clock. [Measurements and source patch](benchmarks/moving-lanes/transfer/color-reads/) · [Watch the June game used in the comparison](benchmarks/moving-lanes/transfer/river-edges/two-on-unseen-traffic.mp4#t=0.1)

## Three frogs home on the course that stopped the player

Logs covered most of the top river lane in the opening picture. The earlier player mistook wood for water and finished with zero frogs home. Checking the water at both edges let the revision land **3 of 5** at **12.0, 32.8 and 42.4 seconds**. On the earlier four-frog course it repeated every one of its 449 moves. [Watch the 15-second comparison](benchmarks/moving-lanes/transfer/river-edges/reading-the-water.mp4#t=0.1) · [Jump to the third landing](benchmarks/moving-lanes/transfer/river-edges/reading-the-water.mp4#t=13.8) · [Pictures, forecasts and scorecards](benchmarks/moving-lanes/transfer/river-edges/)

I froze the notebook before a third course. Different traffic put the broad logs in a middle river lane. The earlier player got **0 of 5** and the revision got **2 of 5** at **38.6 and 54.4 seconds**. Both answered every turn. [Watch the 10-second fresh-course replay](benchmarks/moving-lanes/transfer/river-edges/two-on-unseen-traffic.mp4#t=0.1) · [See the second frog home](benchmarks/moving-lanes/transfer/river-edges/two-on-unseen-traffic.mp4#t=9.9) · [Both first attempts](benchmarks/moving-lanes/transfer/river-edges/paired-results.json)

I selected the river-edge notebook after it crossed both Ubuntu layouts in **9.25 seconds**, matched the prior release on all 596 standard-game inputs and pictures, and passed both save layouts. Its released source rebuilt the exact notebook and passed 641 tests. [Download the selected notebook and native games](https://github.com/lucronn/sdcp/releases/tag/river-edge-crossing) · [Qualification scorecards](benchmarks/moving-lanes/transfer/river-edges/native-results.json)

## Where the ten-minute Linux games stop

The responsive-minefield notebook finished Off Line on both hosts. The other three games ran out of wall time. On ARM64 the notebook answered **9,410 of 9,410** turns reached during play. On x86-64 it answered **8,117 of 8,118**. Both notebook save layouts passed on each machine. [Four game clocks and the original Linux outputs](benchmarks/pictured-minefield/responsive-grid/stock-clock/) · [GitHub run](https://github.com/lucronn/sdcp/actions/runs/51144657538)

## Four frogs home on the same traffic

Both players got the first frog home at **26.8 seconds**. The earlier player spent the rest of the 90-second game on the starting bank. The revision could tell the frog on the bank from the one parked at the bridge. It filled three more bays, finishing with **4 of 5** at **79.8 seconds**. Both players answered all 449 turns. [Watch the 15-second side-by-side](benchmarks/moving-lanes/transfer/multiple-frogs/four-frogs-home.mp4#t=0.1) · [See the fourth landing](benchmarks/moving-lanes/transfer/multiple-frogs/four-frogs-home.mp4#t=13.7) · [Compare the scorecards](benchmarks/moving-lanes/transfer/multiple-frogs/)

On fresh traffic, both players reached river lane four and finished with **0 of 5**. They returned the same moves on every turn they shared. Getting the first frog across that river is still the obstacle. [Fresh game-over picture](benchmarks/moving-lanes/transfer/multiple-frogs/fresh-game-over.jpg) · [Four original games and both notebooks](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/multiple-frogs-90s.tar.zst)

On Ubuntu, the four-frog notebook matched the selected Minesweeper release on all **596 decisions and pictures** in the four standard short games. It also passed both notebook save layouts and all 639 tests. [Ubuntu results](benchmarks/moving-lanes/transfer/multiple-frogs/native-stock.json) · [Original Linux games and save files](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/four-frog-stock-ubuntu.tar.zst)

## A frog reaches the bridge on a fresh course

On the first course the player crossed four traffic lanes and reached the middle pavement at **28.75 game seconds**. I froze the notebook before the next course. With different traffic, it crossed the road in **12.35 seconds** and got one frog home at **26.8 seconds**. The camera shows the first frog in the bridge opening and the next frog on the starting bank. The earlier notebook reached the first traffic lane. [Watch the full crossing](benchmarks/moving-lanes/transfer/fresh-bridge-arrival.mp4#t=0.1) · [Jump to the bridge](benchmarks/moving-lanes/transfer/fresh-bridge-arrival.mp4#t=16.8) · [Original games and frame-by-frame review](benchmarks/moving-lanes/transfer/)

## The released notebook finishes the 17-square board

On the same 459-pixel Ubuntu board, the previous release stopped after opening **17 of 80 safe squares**. The new release opened all 80, placed all 20 flags and won in **51.7 seconds**. On the fresh 447-pixel board both players stopped at 70 safe squares and made the same 299 moves. Five earlier recordings matched through all 1,495 moves. Both notebook saves, 628 source tests and all 596 inputs and pictures across the four short standard games passed. [Download the notebook and original games](https://github.com/lucronn/sdcp/releases/tag/combined-minefield-reader) · [Winning board](benchmarks/pictured-minefield/responsive-grid/remaining-flags/combined-qualification/linux-459-win.jpg) · [Both comparisons and checks](benchmarks/pictured-minefield/responsive-grid/remaining-flags/combined-qualification/)

## Across traffic and water in 8.85 seconds

The released player stayed on the starting bank whenever it was visible. The candidate used consecutive game pictures to time its hops and reached the far bank in **8.85 seconds**. Both players answered every one of the 149 turns. A second viewport and different instructions produced the same crossing on the same traffic pattern. [Watch the 11-second comparison](benchmarks/moving-lanes/crossing-the-lanes.mp4#t=0.3) · [See the landing](benchmarks/moving-lanes/crossing-the-lanes.mp4#t=9) · [Original games and scorecards](benchmarks/moving-lanes/)

The same early player crossed in **9.25 seconds on Ubuntu** at both screen sizes. Its comparison release stayed on the bank. Across four other games the two players returned the same controls and saw the same pictures on **596 of 596 turns**. Both notebook save layouts passed. [Linux scorecards](benchmarks/moving-lanes/native-results.json) · [Download the original Linux games](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/monochrome-ubuntu-originals.tar.zst)

On a separately written Frogger game, the released player and that same candidate made all 149 moves identically. After adjusting how it reads moving cars and how long it waits between hops, the next player reached the **fourth traffic lane in 1.75 seconds**. The recording confirms no landing on the middle pavement or at the bridge. [Fourth-lane picture](benchmarks/moving-lanes/transfer/fourth-lane.jpg) · [Four first attempts and scoring method](benchmarks/moving-lanes/transfer/)

## Checking for the start screen after the game starts

In three Breakout games the player resized the screen on 142 of 149 turns to check a start screen it had already dismissed. Skipping that resize used **14% less decision CPU in Breakout** and **5% less in falling blocks** on the recordings. I kept the released notebook because the target was 15% in each game. In a fresh Breakout game both players returned nine balls, cleared 14 bricks and made the same 149 moves. [Timings and original games](benchmarks/worded-game-starts/active-play/) · [Fresh court score](benchmarks/worded-game-starts/active-play/fresh.json)

## Four wins and every turn on six boards

The selected notebook won **four of six** Ubuntu Minesweeper games and answered **all 1,794 turns**. On the two other boards it hit a mine on the first click and stopped with 17 safe squares open. Across the five setups also tested on the old release, the win count rose from two to four. The narrow and wide control use the same seed. Both notebook saves passed, and all 596 controls and pictures matched across the four short standard contest games. [Download the notebook and originals](https://github.com/lucronn/sdcp/releases/tag/cached-minefield-tiles) · [Six game pairs and short stock checks](benchmarks/pictured-minefield/responsive-grid/remaining-flags/unchanged-squares/qualification-results.json) · [Watch the tile reader](benchmarks/pictured-minefield/responsive-grid/remaining-flags/unchanged-squares/reading-one-changed-square.mp4#t=0.4)

## Seven safe squares from the flag counter

On the 459-pixel Ubuntu board, the previous release stopped after 17 safe squares. The combined candidate started from the same picture, opened all 80 safe squares, flagged all 20 mines and won at **51.7 seconds**. Each answered 299 of 299 turns. [Original Linux run](https://github.com/lucronn/sdcp/actions/runs/51148025147) · [Paired measurements](benchmarks/pictured-minefield/responsive-grid/remaining-flags/combined-qualification/linux-459.json) · [Winning picture](benchmarks/pictured-minefield/responsive-grid/remaining-flags/combined-qualification/linux-459-win.jpg)

On a Mac practice board, the earlier player stopped at **73 of 80** safe squares. The visible numbers identified 18 mines. Only one pair of covered squares could contain the last two. The new reader opened **all seven remaining safe squares**. It then pressed the flag button and stopped with only three flags on the board. Pressing the button moved its icon down one pixel. Both notebooks received all 299 turns. [Original game measurements](benchmarks/pictured-minefield/responsive-grid/remaining-flags/counted-endgame/mac-game.json) · [The button before and after the press](benchmarks/pictured-minefield/responsive-grid/remaining-flags/pressed-flag/pressed-button.png)

The next player recognized the pressed flag button and placed the last **17 flags**. On the same Mac board the game displayed **YOU WIN! at 51.7 seconds**. The organizer recorded all 299 replies and all 1,200 frames. [Watch the 18-second comparison](benchmarks/pictured-minefield/responsive-grid/remaining-flags/pressed-flag/seven-squares-and-the-last-flag.mp4#t=0.2) · [Jump to the win](benchmarks/pictured-minefield/responsive-grid/remaining-flags/pressed-flag/seven-squares-and-the-last-flag.mp4#t=14.8) · [Game measurements](benchmarks/pictured-minefield/responsive-grid/remaining-flags/pressed-flag/mac-game.json)

On a second Mac board neither player had seen, both won at **45.7 seconds** and made the same 299 moves. [Fresh game measurements](benchmarks/pictured-minefield/responsive-grid/remaining-flags/pressed-flag/mac-fresh.json) · [Final picture](benchmarks/pictured-minefield/responsive-grid/remaining-flags/pressed-flag/mac-fresh-win.jpg)

The two winning recordings also ran through the faster square reader. Across seven timed pairs per game, CPU spent choosing the same 598 moves fell from **909 to 379 ms** on one board and **782 to 334 ms** on the other. On a fresh game both players stopped at 78 of 80. Three different mine layouts still fit the visible clues. [Timing samples and fresh game](benchmarks/pictured-minefield/responsive-grid/remaining-flags/combined-reader/) · [The last five squares](benchmarks/pictured-minefield/responsive-grid/remaining-flags/combined-reader/fresh-finish.jpg)

## Reading one changed square

At 47.2 seconds, the Minesweeper player saw a new flag in the bottom-left corner. The old reader checked all 100 squares again. The new reader checked one. Over the whole recorded game that cut **8,700 square reads to 561**. In seven paired replays on my Mac, CPU time spent choosing moves fell from **1.26 seconds to 0.71 seconds**. Both players made the same 298 moves. [Watch the 17-second comparison](benchmarks/pictured-minefield/responsive-grid/remaining-flags/unchanged-squares/reading-one-changed-square.mp4#t=0.4) · [Jump to the one-square move](benchmarks/pictured-minefield/responsive-grid/remaining-flags/unchanged-squares/reading-one-changed-square.mp4#t=11) · [Original timings and classifier calls](benchmarks/pictured-minefield/responsive-grid/remaining-flags/unchanged-squares/)

In the live Linux game, median reply time on 84 matching turns where the picture changed fell from **24.0 to 11.9 milliseconds**. Both players won at 51.7 game seconds and received all 299 turns. On a fresh board they made the same 299 moves and stopped after 17 safe squares. [Both native results](benchmarks/pictured-minefield/responsive-grid/remaining-flags/unchanged-squares/linux-games.json) · [Download the four original games and tested notebook](https://github.com/lucronn/sdcp/releases/download/first-numbered-grid/unchanged-squares-study.tar.zst)

A separate experiment also skipped rereading an identical opening picture. On Ubuntu it won the same game, but the combined changes saved **18.4%** of the CPU used before the first numbered board appeared. I had set a 20% target. The earlier tile reader subsequently passed its six-layout release check. [Opening timings](benchmarks/pictured-minefield/responsive-grid/remaining-flags/repeat-opening/native-wide.json) · [Tile-reader release checks](benchmarks/pictured-minefield/responsive-grid/remaining-flags/unchanged-squares/qualification.md)

## The second-player release on all four ten-minute games

The downloaded notebook completed **1 of 4** standard ten-minute games on six-core Debian. The organizer applied **9,914 of 11,996** scheduled replies. Off Line reached 600 seconds. Blarglike reached 304.3 seconds. Cavebots reached 600 seconds. Asteroid Capitalist reached 501.4 seconds. [Originals, measurements and comparison](benchmarks/three-in-a-row/assigned-mark/stock-clock/) · [Downloaded notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-second-player)

## The flag count that saved the last corner

The previous notebook opened all 80 safe squares, then clicked a mine. The new player noticed that the clues promised three safe squares when the flag counter allowed only two. It marked 18 mines from their neighbors and used two hints. The second hint flagged the exact square that ended the previous game. **The game displayed YOU WIN! at 48.3 seconds.** [Watch the 17-second side-by-side](benchmarks/pictured-minefield/responsive-grid/remaining-flags/flagging-the-last-corner.mp4#t=0.2) · [Jump to the last flag](benchmarks/pictured-minefield/responsive-grid/remaining-flags/flagging-the-last-corner.mp4#t=14) · [See the original game and decisions](benchmarks/pictured-minefield/responsive-grid/remaining-flags/)

Across five board setups and four distinct layouts, the new player won **four games**. The released player won two. On a board neither had seen, the release hit a mine at 19.9 seconds. The new player won at **42.3 seconds**. On the other fresh board, both clicked the same mine on their first move. I kept the previous release. The new player won the wide board but missed one of its 299 scheduled turns. [Five game pairs](benchmarks/pictured-minefield/responsive-grid/remaining-flags/results.json) · [Fresh win](benchmarks/pictured-minefield/responsive-grid/remaining-flags/fresh/win.jpg) · [Shared first-click loss](benchmarks/pictured-minefield/responsive-grid/remaining-flags/fresh/first-click-loss.jpg)

## Seeing all 100 Minesweeper squares on a narrow screen

On a 375-pixel screen, the released player could see only the upper-left 25 squares. It opened **11 of 80** safe tiles. The first repair found all 100 centers and opened every safe tile. It still missed the flag button at the edge of the screen. With that fixed, the candidate placed all 20 flags and the game displayed **YOU WIN! at 51.7 seconds**. All three runs started from exactly the same picture. [Where each player saw the squares](benchmarks/pictured-minefield/responsive-grid/calibration/centers.png) · [Winning game screen](benchmarks/pictured-minefield/responsive-grid/calibration/win.jpg) · [Measurements and original Linux run](benchmarks/pictured-minefield/responsive-grid/)

On a fresh 413-pixel board the previous notebook opened **32** safe squares. The candidate opened **all 80**, then hit a mine at 27.1 seconds. On the original 900-pixel board both won and all 299 decisions matched. [Watch both narrow boards side by side](benchmarks/pictured-minefield/responsive-grid/playing-the-full-grid.mp4#t=0.2) · [Jump to the fresh board](benchmarks/pictured-minefield/responsive-grid/playing-the-full-grid.mp4#t=11.6) · [The picture before the last click](benchmarks/pictured-minefield/responsive-grid/calibration/last-playable.jpg) · [All six games](benchmarks/pictured-minefield/responsive-grid/results.json)

The released notebook passed **605 source tests**, both Kaggle save layouts and all four short stock games. All 596 stock decisions and their pictures matched the previous release. [Notebook, source and original cameras](https://github.com/lucronn/sdcp/releases/tag/responsive-minefield) · [Stock results](benchmarks/pictured-minefield/responsive-grid/compatibility.json) · [Follow the last-click fix](https://github.com/lucronn/sdcp/issues/141)

## Playing second in tic-tac-toe

The old notebook stayed on the menu when I asked it to play O. The candidate picked O, waited for the computer's X and blocked a win down the middle column at **4.6 seconds**. It finished one draw and stopped when asked to play once. On a smaller screen it played **four consecutive draws in 45 seconds**. With the original X instructions, both notebooks won and made the same 149 decisions. [Watch the side-by-side](benchmarks/three-in-a-row/assigned-mark/playing-as-o.mp4#t=0.4) · [See the first block](benchmarks/three-in-a-row/assigned-mark/playing-as-o.mp4#t=4.5) · [Positions, moves and scores](benchmarks/three-in-a-row/assigned-mark/results.json) · [Experiment](https://github.com/lucronn/sdcp/issues/139)

The released notebook also drew in **9.6 seconds** on a fresh Ubuntu board when the instructions said “You play as circles”. It passed 600 source tests, both notebook saves and all 596 short stock-game comparisons. [Ubuntu board and controls](benchmarks/three-in-a-row/assigned-mark/linux-results.json) · [Download the notebook and original cameras](https://github.com/lucronn/sdcp/releases/tag/pictured-second-player) · [Stock games and saves](benchmarks/three-in-a-row/assigned-mark/compatibility.json)

## Four public games with their names withheld

I hid the game ID, title and genre and ran the released notebook again. Across four public games and two seeds, **all 1,192 moves and decision pictures matched** with the names supplied or withheld. On the fresh Linux seed, both runs scored 171 in the race and 18 in the maze, showed at least 29 seconds on the Cavebots battle clock and earned $450 in the space game. All 16 runs finished their 30 game seconds. [Watch the four games side by side](benchmarks/stock-brief-only/with-and-without-names.mp4#t=0.6) · [Both sets of results](benchmarks/stock-brief-only/) · [Download the practice switch, original pictures and controls](https://github.com/lucronn/sdcp/releases/tag/stock-practice-labels)

## Thirty-four rounds on five screen sizes

The released notebook finished **23 wins, 11 draws and zero losses in five minutes** against the tic-tac-toe computer. The previous release finished one round in the same five games. The 440-pixel board went from one completed round in the last candidate to seven. With single-round instructions, the new notebook won once on each of two screens and then stopped clicking. [Watch the five-minute side-by-side](benchmarks/three-in-a-row/continued-rounds/grid-agreement/five-screen-rounds.mp4#t=0.75) · [Jump to the repaired 440-pixel board](benchmarks/three-in-a-row/continued-rounds/grid-agreement/five-screen-rounds.mp4#t=59.8) · [Five-size results and original recordings](benchmarks/three-in-a-row/continued-rounds/grid-agreement/) · [Seven narrow-screen results](benchmarks/three-in-a-row/continued-rounds/grid-agreement/seven-narrow-results.jpg) · [Single-round results](benchmarks/three-in-a-row/continued-rounds/grid-agreement/original-brief/)

All 592 source tests and both Kaggle save layouts passed. The four stock games matched the previous release on all 596 decisions and decision pictures. [Download the notebook and source](https://github.com/lucronn/sdcp/releases/tag/pictured-round-continuation) · [Stock games and saves](benchmarks/three-in-a-row/continued-rounds/grid-agreement/compatibility.json)

## The board player on four ten-minute games

The `pictured-three-in-a-row` release passed **2 of 4** ten-minute games on six-core Debian. Its parent passed 2 of 4. The organizer applied **11,368 of 11,996** scheduled replies. Blarglike reached 508.05 game seconds and drew 10,160 of 12,000 frames. Asteroid Capitalist reached 567.7 game seconds and drew 11,353 of 12,000 frames. 622 replies were scheduled after a game ended. 6 reachable slots had no applied reply. [Clocks, inputs and original files](benchmarks/three-in-a-row/stock-clock/) · [Tested notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-three-in-a-row)

In each of the 13 complete minutes measured in the maze and the 13 in the asteroid game, Chromium’s graphics process used more than one CPU core. The contestant peaked at 4.3% of one core over those minutes. [Minute-by-minute readings](benchmarks/three-in-a-row/assigned-mark/stock-clock/) · [Registered follow-up on the latest release](https://github.com/lucronn/sdcp/issues/94#issuecomment-7961436621)

## From one finished round to 21 in four minutes

The released tic-tac-toe player finished one round across four screen sizes. A candidate that rereads the on-screen buttons finished **12 wins, 9 draws and 0 losses** in the same four minutes. It played seven rounds on each of the two new screen sizes. On the 440-pixel board it stopped after one win, short of the three-round release target. [Watch the side-by-side replay](benchmarks/three-in-a-row/continued-rounds/scale-check/continued-rounds.mp4#t=0.75) · [Jump to the seven-round narrow game](benchmarks/three-in-a-row/continued-rounds/scale-check/continued-rounds.mp4#t=179.4) · [Seven photographed results](benchmarks/three-in-a-row/continued-rounds/scale-check/seven-rounds.jpg) · [All four comparisons and original game cameras](benchmarks/three-in-a-row/continued-rounds/scale-check/) · [Next five-size test](https://github.com/lucronn/sdcp/actions/runs/51107819452)

## Two first-round tic-tac-toe wins from the game screen

The released notebook stayed on the menu twice. The candidate won twice against the game’s computer opponent. On the wide board it placed four Xs and finished the left column at **5.6 seconds**. On a narrow board it had never seen, it placed three Xs and won diagonally at **4.6 seconds**. Both players received every turn. [Watch the wide game](benchmarks/three-in-a-row/board-play.mp4#t=0.75) · [Watch the narrow game](benchmarks/three-in-a-row/board-play.mp4#t=8.25) · [Pictures, moves and game results](benchmarks/three-in-a-row/) · [Experiment](https://github.com/lucronn/sdcp/issues/136)

I released the candidate after all 583 tests and both notebook saves passed. In the four standard 30-second games it matched the previous notebook on all 596 moves and all four scores. [Download the notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-three-in-a-row) · [Linux comparison](benchmarks/three-in-a-row/compatibility.json)

## The flight clock with and without live decisions

I flew the same 30-second space game with live decisions and with picture-checked playback. With live decisions and playback, the real times were **40.8 → 44.7 seconds** in the first pair and **40.7 → 42.5 seconds** in the reverse order. Playback cut decision CPU time by at least 80% in both orders. Neither run saved the required 3% of real playing time. [Watch the flight](benchmarks/four-color-memory/repeated-views/stock-clock/flight-clock.mp4#t=0.75) · [See both clocks](benchmarks/four-color-memory/repeated-views/stock-clock/flight-clock.mp4#t=11.1) · [Measurements and originals](benchmarks/four-color-memory/repeated-views/stock-clock/)

## Four ten-minute games with the released picture reader

The released contest notebook passed **2 of 4** ten-minute games on six-core Debian. Its parent passed 3 of 4 on the same profile. The organizer applied **11,570 of 11,996** scheduled replies. Blarglike hit the real-time limit at 563.05 game seconds, 36.95 seconds short of ten minutes. 185 replies were scheduled after Blarglike stopped. Asteroid Capitalist hit the real-time limit at 551.9 game seconds, 48.1 seconds short of ten minutes. 241 replies were scheduled after Asteroid Capitalist stopped. The organizer applied every reply due before play stopped. All 426 missing replies fell after the two cutoffs. The host briefly ran on battery during the space game. [Game clocks and original files](benchmarks/four-color-memory/repeated-views/stock-clock/) · [Notebook download](https://github.com/lucronn/sdcp/releases/tag/reused-flash-pictures)

## The released Simon player on four ten-minute games

The race, maze and Cavebots each ran for ten game minutes, drew all 12,000 frames and accepted all 2,999 player replies. **Three of four games passed**, up from two on the previous six-core run. Asteroid Capitalist came up **0.55 game seconds short**. The organizer applied every reply due before it stopped. [Clocks, replies and original files](benchmarks/four-color-memory/sequences/stock-clock/) · [Full-run result](https://github.com/lucronn/sdcp/issues/94#issuecomment-7953674712)

The full run tested the `pictured-flash-sequences` notebook. The newer notebook with the faster Simon reader also has a [full-length result](benchmarks/four-color-memory/repeated-views/stock-clock/). [Full-run notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-flash-sequences) · [Newer notebook and short-game results](benchmarks/four-color-memory/repeated-views/)

## Reading the same Simon board with less CPU

Across three 30-second Simon boards, the player made the same **447 moves** while decoding **228 pictures instead of 372**. CPU time inside its decisions fell **28%**, from 490 to 354 milliseconds across the three boards. When a pad went dark again, the player could reuse its last reading of that exact picture. [Watch the two counters](benchmarks/four-color-memory/repeated-views/repeated-pictures.mp4#t=0.75) · [See the CPU timing](benchmarks/four-color-memory/repeated-views/repeated-pictures.mp4#t=29.8)

On the fresh board, both notebooks completed **seven rounds in 29.2 game seconds** and made the same 149 moves. Both notebooks made the same 596 moves and received the same 596 decision pictures in the four 30-second stock games. I released the new notebook after checking the four pictured outcomes, the installed suite and both Linux notebook save layouts. [Measurements and source](benchmarks/four-color-memory/repeated-views/) · [Download the notebook and originals](https://github.com/lucronn/sdcp/releases/tag/reused-flash-pictures)

## Where the space game lost 107 moves

The last six-core run applied 11,888 of 11,996 scheduled replies. I checked which moves the game clock actually reached. **107 of the 108 missing replies were due after the space game had stopped.** It applied every reply it had time to use. The remaining gap was one move in Cavebots. The maze missed one picture and still applied every move. [See the four games and reproduce the count](benchmarks/four-color-memory/sequences/stock-clock/) · [Follow the full test of the Simon release](https://github.com/lucronn/sdcp/issues/94#issuecomment-7952026918)

## Remembering seven flashes

I gave the contest player three games of Simon. The previous notebook scored 0 on all three boards. The new player repeated a 7-flash sequence on each board in 30 seconds. On the fresh board it had to click red twice before finishing on yellow. [Watch the fresh board](benchmarks/four-color-memory/sequences/sequence-memory.mp4#t=7)

Two blue flashes with a dark interval count as two moves. The click also lights the pad, so the player waits for that light to go out before remembering the next round. I released the sequence player after all 596 stock controls and all 596 stock decision pictures matched. [Watch the repeated color](benchmarks/four-color-memory/sequences/sequence-memory.mp4#t=1) · [Watch the change of color](benchmarks/four-color-memory/sequences/sequence-memory.mp4#t=4) · [Compare all three boards](benchmarks/four-color-memory/sequences/sequence-memory.mp4#t=15) · [Inputs and scorecards](benchmarks/four-color-memory/sequences/)

## The first point in Simon

I gave both players the same instructions and the same flashing board. The released player watched for 30 seconds without clicking. A prototype clicked yellow to start, watched the lights go dark, then repeated the last color it saw. It earned its first point in **2.8 seconds on both runs**. The answer was blue in one game and yellow in the other. [Watch the blue answer](benchmarks/four-color-memory/first-answer.mp4#t=1) · [Watch the yellow answer](benchmarks/four-color-memory/first-answer.mp4#t=7)

The first instructions I wrote said to click the center. The game accepted the click, but all 236 pictures matched a game with no clicks. I corrected the instructions and repeated both games. The prototype stops after one answer. Next I want it to remember two flashes in order. [Original pictures, inputs and score checks](benchmarks/four-color-memory/) · [Track the next round](https://github.com/lucronn/sdcp/issues/133)

## Flying from the player manual

I gave both pilots the game author’s start instructions and controls. In 45 seconds the released pilot cleared **0 gates** on its first flight. The trial cleared **8 gates**. The best score went from **0 to 110**. [Watch the author’s instructions](benchmarks/thrust-flight/control-table/portable/player-manual.mp4#t=2)

On a fresh course, the table listed a controller and a keyboard. The trial picked the keyboard’s up arrow and cleared **8 gates** on its first flight. I released the new notebook after all **596** stock controls and all **596** stock decision pictures matched. [Watch the keyboard row](benchmarks/thrust-flight/control-table/portable/player-manual.mp4#t=10) · [See the three outcomes](benchmarks/thrust-flight/control-table/portable/player-manual.mp4#t=19) · [Scores and original runs](benchmarks/thrust-flight/control-table/portable/)

## Can the racer afford one hit?

Across five practice roads, the old racer crashed **15 times**. The new one finished all five without a crash. On the road that used to beat it five times in two minutes, its best score rose from **117 to 679**. It now checks whether clearing one orange obstacle puts the car on course to hit another. Both drivers scored **165** on the refill road. [Watch the first crash](benchmarks/racing-health/one-contact/one-contact.mp4#t=10)

On a fresh two-minute road, crashes went from **10 to 0** and the best score from **374 to 666**. I released the new driver after the other three games repeated all 447 controls and all 1,788 camera frames. [See the two plans](benchmarks/racing-health/one-contact/one-contact.mp4#t=3) · [Compare all five roads](benchmarks/racing-health/one-contact/one-contact.mp4#t=19) · [Scores and original pictures](benchmarks/racing-health/one-contact/)

## Two obstacles, one health bar

The released racer crashed five times in two minutes on the same road. The trial finished without a crash. Its best score went from **117 to 674**. The trial looks ahead for two separate orange obstacles before deciding to take the first hit. [Watch the first crash](benchmarks/racing-health/successive-obstacles/two-obstacles.mp4#t=8)

On the two fresh roads, scores went from **575 to 578** in two minutes and **126 to 125** in 45 seconds. On the refill course the trial crashed once and its best score fell from 165 to 78. I kept the released driver. [Watch the refill course](benchmarks/racing-health/successive-obstacles/two-obstacles.mp4#t=15) · [Compare all five roads](benchmarks/racing-health/successive-obstacles/two-obstacles.mp4#t=19) · [Scorecards and original runs](benchmarks/racing-health/successive-obstacles/)

## Back to the scoring stripe

The racer earns points on the green stripe. At 17.6 seconds both drivers had just collected the same blue refill. The old driver turned down. The trial steered back to the stripe **0.40 seconds sooner**. Its 30-second score went from **156 to 165**. [Watch the turn](benchmarks/racing-health/steering-timeline/after-the-refill.mp4#t=3)

Both drivers scored **176 and 166** on the two fresh courses and **169** on stock. [Compare all four scores](benchmarks/racing-health/steering-timeline/after-the-refill.mp4#t=16) · [Inspect the moves and pictures](benchmarks/racing-health/steering-timeline/)

In two-minute races, A went from **660 to 670**. Both drivers finished the fresh course at 86 after five game overs each. I released the new steering after all 447 moves in the three other stock games matched. [Longer races and stock checks](benchmarks/racing-health/steering-timeline/wider-results.json) · [Get the released notebook](https://github.com/lucronn/sdcp/releases/download/steering-after-a-refill/sdcp-contest.ipynb)

## Three layouts for the same racer

I changed the practice date and thought I’d changed the road. The game had other ideas. The July and September footage shows the same obstacles in the same places. The practice runner can now change the obstacle layout itself. [See the two stock starts](benchmarks/racing-health/course-seeds/three-layouts.mp4#t=2)

The released driver scored **169** on stock, **156** on the first new layout and **167** on the second. I ran the first layout again from a ZIP. All **149 moves and 149 pictures** matched, right down to the 156. [Watch the three finishes](benchmarks/racing-health/course-seeds/three-layouts.mp4#t=16) · [Run your own course](benchmarks/racing-health/course-seeds/) · [Originals and practice download](https://github.com/lucronn/sdcp/releases/tag/distinct-racing-layouts)

The downloadable runner also checks later pictures when the first few obstacles are sparse. A fresh Linux worker repeated both new courses with **298 of 298 moves and pictures matching**. [Opening measurements](benchmarks/racing-health/course-seeds/readbacks.json)

## Should the racer hug the center?

The racing game pays for time on the green stripe. I gave the car seven pixels of room to dodge obstacles before steering back to the middle. Three seconds in, the two drivers saw the same road. The trial went left. In the July run it spent **1.1 seconds less on green** and scored **517**. The released driver scored **524**. [Watch the first different move](benchmarks/racing-health/scoring-width/using-the-stripe.mp4#t=2)

September repeated the same obstacle course under a different gateway seed. Both cars scored **524**. Both drivers also finished eight generated roads. The trial scored **6,490** across them. The release scored **6,502** and keeps the keys. [See the finish](benchmarks/racing-health/scoring-width/using-the-stripe.mp4#t=19) · [Scorecards and original footage](benchmarks/racing-health/scoring-width/) · [Registered comparison](https://github.com/lucronn/sdcp/issues/127)

## The race scored 169. I reported 119.

The scoreboard kept counting. My reader stopped at 21.6 seconds. I recovered the final picture from the Linux race and checked it against the original recording. It says **169**. Earlier in the same race, my reader saw **56** and called it **66**. [Watch the misread](benchmarks/racing-health/linux-scoreboard/reading-the-score.mp4#t=5.3) · [See the finish](benchmarks/racing-health/linux-scoreboard/reading-the-score.mp4#t=17)

I added examples of how Linux draws the digits. Across two thirty-second races the old reader got **114 of 294** printed scores right. The updated reader got **294 of 294**, including every score in the recording I held back. The driver made the same moves. [Scorecards and practice download](benchmarks/racing-health/linux-scoreboard/) · [Original pictures](https://github.com/lucronn/sdcp/releases/tag/linux-racing-scoreboard)

## Four games in stock order

I ran the same four games with the released notebook and the new table reader, once with detailed timing and once under ordinary practice settings. The organizer received **2,354 of 2,384 scheduled replies**. 1,860 controls matched the previous complete run. I kept the previous release. [Watch the four games](benchmarks/thrust-flight/control-table/circuit/four-games-in-stock-order.mp4)

Both notebooks used the same maze player. In the timed maze the released notebook answered 130 turns and reached 9 points. The trial answered 149 and reached 20 points. At 3.2 seconds they chose the same move on identical pictures. The reply took 197 ms for the release and 20 ms for the trial. Only the trial received the turn at 3.4 seconds. [See the timed maze](benchmarks/thrust-flight/control-table/circuit/four-games-in-stock-order.mp4#t=6)

All four runs received the turn that went missing in the original test. The first trial’s 186 ms delay is still unexplained. [Jump to the fourth-game clocks](benchmarks/thrust-flight/control-table/circuit/four-games-in-stock-order.mp4#t=16) · [Results and original records](benchmarks/thrust-flight/control-table/circuit/) · [Registered comparison](https://github.com/lucronn/sdcp/issues/125)

On a fresh x86-64 Linux worker, **both notebooks answered all 596 turns**. Every control, every decision picture and all four game outcomes matched between the two runs. [Linux scorecards and downloads](https://github.com/lucronn/sdcp/releases/tag/stock-linux-table-pair) · [Hosted run](https://github.com/lucronn/sdcp/actions/runs/51020240504)

## Flying from the manual

With instructions written as sentences, the released pilot cleared eight gates. When I gave it the game author’s control table, it spent all 45 seconds on the start screen. The trial read the table and cleared **eight gates** on the same course. [Watch the two pilots](benchmarks/thrust-flight/control-table/flying-from-the-manual.mp4) · [Author’s original instructions](https://github.com/Abolfazl-Arzandi/flying-game/blob/8647c8d1567e2b1c863d1526d1c7769865765e32/README.md#controls)

On a fresh course I reversed the columns and listed the up arrow first. The released pilot stayed on the menu. The trial used the up arrow and cleared **eight gates**. I kept the previous release. The trial missed one scheduled turn in Asteroid Capitalist. [Jump to the reversed table](benchmarks/thrust-flight/control-table/flying-from-the-manual.mp4#t=10) · [Pictures, inputs and stock scorecards](benchmarks/thrust-flight/control-table/) · [Registered comparison](https://github.com/lucronn/sdcp/issues/124)

The missed turn followed a 186 ms reply. When I replayed the fourth game on its own, both notebooks answered all 149 turns and finished at $540. [Original and repeat clocks](benchmarks/thrust-flight/control-table/clock/results.json)

## Steering before the next gate

The released pilot cleared five gates in October, then flew straight into the sixth. I changed when it lets go of the climb key. The new pilot cleared **eight gates** in the same 45 seconds. On a March course it had never flown, it went from **zero to eight**. [Watch the pilots side by side](benchmarks/thrust-flight/gate-approach/flying-the-approach.mp4) · [Jump to March](benchmarks/thrust-flight/gate-approach/flying-the-approach.mp4#t=12)

One picture before the October crash, the old pilot was 62 pixels above the opening. The new one was already 20 pixels inside. [Pause before impact](benchmarks/thrust-flight/gate-approach/flying-the-approach.mp4#t=6) · [Camera records and scores](benchmarks/thrust-flight/gate-approach/) · [Registered test](https://github.com/lucronn/sdcp/issues/123)

The new pilot cleared eight gates and stayed airborne for the full 45 seconds on all six courses. I released the new steering after all 447 moves in the three other stock games matched. [Full release checks](benchmarks/thrust-flight/gate-approach/qualification/results.json) · [Release and original flights](https://github.com/lucronn/sdcp/releases/tag/visible-gate-approach)

## When the pilot tracked a pillar

The flight reader mistook the bottom of a gate for the plane. Across four recordings it gave 21 wrong positions and missed the plane three more times. The trial found the plane in all **869** pictures the referee could score. Its largest error fell from **201.5 to 5.25 pixels**. [See what each reader tracked](benchmarks/thrust-flight/pillar-reader/tracking-the-plane.mp4) · [Pause on the mistake](benchmarks/thrust-flight/pillar-reader/tracking-the-plane.mp4#t=3)

Better eyesight bought zero extra gates. Both pilots cleared five on October’s course and eight on the previously unplayed February course. The trial changed 22 of 448 decisions across those two comparisons. I kept the released notebook. [Watch February’s flights](benchmarks/thrust-flight/pillar-reader/tracking-the-plane.mp4#t=12) · [Pictures, controls and scores](benchmarks/thrust-flight/pillar-reader/) · [Registered test](https://github.com/lucronn/sdcp/issues/122)

## Three courses on the game clock

The pilot now checks the full screen for the retry prompt in native code. Across 672 decisions per notebook, 95% of replies reached the organizer within **19.23 ms** with the trial reader, compared with **21.07 ms** with the release. The trial answered faster on all three courses. [September, November and December side by side](benchmarks/thrust-flight/retry-read-time/qualification/three-courses.mp4) · [Jump to December](benchmarks/thrust-flight/retry-read-time/qualification/three-courses.mp4#t=10)

The pilots made the same 672 decisions and produced the same 2,688 camera frames. The packaged notebook repeated October’s five gates, crash, restart and extra gate. On the four stock games, all 596 decisions, their camera frames and the four final scores matched the release. [Clocks, recordings and stock scorecards](benchmarks/thrust-flight/retry-read-time/qualification/) · [Registered test](https://github.com/lucronn/sdcp/issues/121) · [Selected notebook](https://github.com/lucronn/sdcp/releases/download/full-frame-flight-reader/sdcp-contest.ipynb)

## Timing the retry prompt

I timed how long the pilot takes to check for “Press Space to retry”. On the same 50 flight pictures, 95% of checks finished within **6.06 ms** with the trial reader, down from **9.59 ms**. A repeat on the same Mac went from 6.12 to 5.51 ms. In two fresh games, the full reply went from 21.24 to 20.36 ms at the same percentile. [Watch both pilots](benchmarks/thrust-flight/retry-read-time/reading-the-retry.mp4) · [Jump to the restart](benchmarks/thrust-flight/retry-read-time/reading-the-retry.mp4#t=3.45)

The readers agreed on all 896 pictures from four courses. On October’s course both pilots made the same 224 moves, cleared five gates, crashed and cleared one more. The trial qualified for further testing. [Measurements and original game records](benchmarks/thrust-flight/retry-read-time/) · [Registered test](https://github.com/lucronn/sdcp/issues/120)

## Another gate after Game Over

Both pilots cleared five gates and crashed at the sixth. The previous pilot stayed on Game Over. The trial waited for the retry prompt to stay readable, pressed Space and cleared a gate on its second flight. I released the delayed retry. [Watch both pilots](benchmarks/thrust-flight/retry-keys/qualification/another-gate.mp4) · [Jump to the new gate](benchmarks/thrust-flight/retry-keys/qualification/another-gate.mp4#t=16.7)

On the September, November and December courses, the trial repeated all 224 controls and all 896 pictures from each original run. The packaged notebook repeated all 224 October controls and 896 original pictures. On the four stock games, it matched all 596 control decisions and decision pictures and all four pictured scores. The source archive and the installed player each passed 540 tests. [Scores and original recordings](benchmarks/thrust-flight/retry-keys/qualification/) · [Registered qualification](https://github.com/lucronn/sdcp/issues/119)

[September complete flight](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/september-flight.mp4) · [November complete flight](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/november-flight.mp4) · [December complete flight](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/december-flight.mp4)

[Download the qualified notebook](https://github.com/lucronn/sdcp/releases/download/delayed-flight-retry/sdcp-contest.ipynb)

## A second flight

Pressing Space a quarter-second after the crash did nothing. Two pilots tried again **2.25 seconds** after the same crash. One held the climb key. One let go. Both got another flight, both went from 0 to 28 points, and both cleared one more gate before time ran out. [Watch the side-by-side](benchmarks/thrust-flight/retry-keys/a-second-flight.mp4) · [See the keyboard reports](benchmarks/thrust-flight/retry-keys/a-second-flight.mp4#t=6.1) · [Watch the new gate](benchmarks/thrust-flight/retry-keys/a-second-flight.mp4#t=13.5)

Both cleared five gates in the first flight and one in the second. I put the simpler version into release qualification. [Full flight with W held](https://github.com/lucronn/sdcp/releases/download/flight-retry-keys/october-held-retry.mp4) · [Full flight with W released](https://github.com/lucronn/sdcp/releases/download/flight-retry-keys/october-neutral-retry.mp4) · [Camera evidence and controls](benchmarks/thrust-flight/retry-keys/) · [Follow qualification](https://github.com/lucronn/sdcp/issues/119)

## The key went through

The plane crashed after five gates. This time it read “Press Space to retry” and pressed Space. The organizer received the key a quarter-second after the crash. All **268 remaining pictures** still said Game Over. I kept the released pilot. [Watch both flights](benchmarks/thrust-flight/pictured-retry/the-key-went-through.mp4) · [Jump to the key receipt](benchmarks/thrust-flight/pictured-retry/the-key-went-through.mp4#t=9.6)

[Full released flight](https://github.com/lucronn/sdcp/releases/download/single-opening-flight/october-released-flight.mp4) · [Full retry trial](https://github.com/lucronn/sdcp/releases/download/pictured-flight-retry/october-retry-trial.mp4) · [Scores, pictures and controls](benchmarks/thrust-flight/pictured-retry/) · [Registered test](https://github.com/lucronn/sdcp/issues/118)

## Ten pixels below the rim

I tried aiming closer to the middle of the screen so the plane would have room to reach the next gate. On October’s course it aimed **42 pixels higher** at the first opening and crashed at **10.95 seconds**. The released pilot cleared five gates and lasted 31.2 seconds. I kept it. [Watch both flights](benchmarks/thrust-flight/single-opening/ten-pixels.mp4) · [See the first different move](benchmarks/thrust-flight/single-opening/ten-pixels.mp4#t=1.65) · [Pause one frame before impact](benchmarks/thrust-flight/single-opening/ten-pixels.mp4#t=9.8)

The trial had 170 more decisions after Game Over. The screen said “Press Space to retry.” It never pressed Space. [Scorecards, original pictures and controls](benchmarks/thrust-flight/single-opening/) · [Registered comparison](https://github.com/lucronn/sdcp/issues/117) · [Full released flight](https://github.com/lucronn/sdcp/releases/download/single-opening-flight/october-released-flight.mp4) · [Full trial flight](https://github.com/lucronn/sdcp/releases/download/single-opening-flight/october-trial-flight.mp4)

## One game at a time in the mine

The first August comparison missed two turns. I ran the same notebooks one at a time. In ten minutes on August’s map the trial dug **94 blocks** and bought **10 buildings**. The released player dug 72 and bought 3. On July’s map the trial dug 19 blocks to the release’s 16. Each bought 3 buildings. [Watch the side-by-side](benchmarks/cavebots/scouting-order/confirmation/one-game-at-a-time.mp4) · [See the totals](benchmarks/cavebots/scouting-order/confirmation/one-game-at-a-time.mp4#t=29.5)

The four new games answered every scheduled turn. The two players stayed in battle for the same time on each map (599 seconds in August and 89 in July). I released the scouting change. [Download the tested notebook](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/sdcp-contest.ipynb) · [See the two earlier gaps on the new game clock](benchmarks/cavebots/scouting-order/confirmation/one-game-at-a-time.mp4#t=13) · [Scorecards and original files](benchmarks/cavebots/scouting-order/confirmation/) · [Registered test](https://github.com/lucronn/sdcp/issues/116)

Full games at their original speed. [August released](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/serial-august-released.mp4) · [August trial](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/serial-august-trial.mp4) · [July released](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/serial-july-released.mp4) · [July trial](https://github.com/lucronn/sdcp/releases/download/serial-cave-mining/serial-july-trial.mp4)

## Four ten-minute games in the mine

The short scouting trial bought its second generator 28.2 seconds sooner. I gave each player ten minutes on each of two maps. On the August map the trial dug **94 blocks** and bought **10 buildings**. The released player dug 71 and bought three. On the November map both dug 104 and bought 15. [Watch the games side by side](benchmarks/cavebots/scouting-order/the-full-shift.mp4) · [See the final counts](benchmarks/cavebots/scouting-order/the-full-shift.mp4#t=29.6)

All four games ended with the base still on screen. The August baseline missed two of its 2,999 scheduled turns, so the comparison fell short of the release criteria. I kept the released notebook. [See the camera gap](benchmarks/cavebots/scouting-order/the-full-shift.mp4#t=12.8) · [Scorecards and original files](benchmarks/cavebots/scouting-order/#the-ten-minute-games)

Watch the full games at their original speed. [August released](https://github.com/lucronn/sdcp/releases/download/mine-scouting-full-games/cavebots-august-released-full-game.mp4) · [August trial](https://github.com/lucronn/sdcp/releases/download/mine-scouting-full-games/cavebots-august-scouting-trial-full-game.mp4) · [November released](https://github.com/lucronn/sdcp/releases/download/mine-scouting-full-games/cavebots-november-released-full-game.mp4) · [November trial](https://github.com/lucronn/sdcp/releases/download/mine-scouting-full-games/cavebots-november-scouting-trial-full-game.mp4)

## A second generator 28 seconds sooner

Both Cavebots players had already seen the words “Contains Generator bot.” The released player went to inspect one more robot. The trial started digging. On the August map it paid for its second generator at **29.0 seconds**, down from **57.2**, and dug 18 blocks to the release’s 17. [Watch both games](benchmarks/cavebots/scouting-order/mine-or-scout.mp4) · [See the tooltip](benchmarks/cavebots/scouting-order/mine-or-scout.mp4#t=1.5) · [Compare the two payments](benchmarks/cavebots/scouting-order/mine-or-scout.mp4#t=13)

On the November map both drivers made the same 449 moves, dug 19 blocks and paid for four buildings. Each of the four 90-second runs showed 89 seconds of continuous battle. That earned the trial a ten-minute comparison. [Original pictures, receipts and scores](benchmarks/cavebots/scouting-order/) · [Registered test](https://github.com/lucronn/sdcp/issues/115)

## Two ways to stay on the racing stripe

I made the car more willing to move up or down and gave both drivers one minute on the same track. The released driver scored **349**. The trial scored **345** and showed up off the scoring stripe in **nine pictures instead of five**. I kept the released driver. [Watch the race](benchmarks/racing-health/vertical-detours/staying-on-the-stripe.mp4) · [See their first different move](benchmarks/racing-health/vertical-detours/staying-on-the-stripe.mp4#t=4) · [See both final scores](benchmarks/racing-health/vertical-detours/staying-on-the-stripe.mp4#t=23.5)

At 11.4 seconds, both cars had 63 points and saw the same picture. The trial queued one frame of Up. The released driver waited. Both answered all 299 turns. The points come from the game screen. The organizer saved zero for both practice runs. [Original pictures and controls](benchmarks/racing-health/vertical-detours/) · [Test registered before play](https://github.com/lucronn/sdcp/issues/114)

## The same maze in two Linux displays

On x86-64, the same 30-second maze took **72 seconds headless and 51 seconds in a virtual display**. Running them in reverse order gave the same 29% saving. On ARM64 both modes took about 58 seconds. [Watch the two Linux displays](benchmarks/maze-control-clock/display/maze-displays.mp4) · [Jump to ARM64](benchmarks/maze-control-clock/display/maze-displays.mp4#t=14.333) · [See the four comparisons](benchmarks/maze-control-clock/display/maze-displays.mp4#t=25.867)

All eight games drew 600 frames and reached a visible score of 20. Each pair made the same 149 moves. Neither host met the 40-second target for a ten-minute run. The ordinary practice command repeated the x86-64 result on a fresh worker, taking **48.7 seconds** in a window versus **71.5** headless. [How to run it](benchmarks/maze-control-clock/display/#run-the-practice-command-in-a-window) · [Download the updated runner](https://github.com/lucronn/sdcp/releases/download/maze-display-evidence/windowed-practice-source.tar.gz) · [Original game files, controls and scorecards](benchmarks/maze-control-clock/display/) · [Registered test](https://github.com/lucronn/sdcp/issues/94#issuecomment-7936790539)

## The sixth gate

On the October course I let go of the climb key **0.4 seconds earlier** on the approach to gate six. The plane got 28 pixels lower. In the last picture, its center was still 34 pixels above the opening. Both pilots hit the same gate at **31.2 seconds**. [Watch the flights side by side](benchmarks/thrust-flight/release-timing/letting-go.mp4) · [See the last picture before impact](benchmarks/thrust-flight/release-timing/letting-go.mp4#t=15)

Both pilots cleared **8, 5 and 8 gates** on the September, October and November courses. I kept the current pilot. Each flight had 45 seconds and answered all 224 turns. [See the three results](benchmarks/thrust-flight/release-timing/letting-go.mp4#t=30.1) · [Original pictures, controls and measurements](benchmarks/thrust-flight/release-timing/) · [Registered comparison](https://github.com/lucronn/sdcp/issues/113)

## Flying through the gaps

The previous notebook crashed at the first gate on all three courses. The new player cleared **8, 5 and 8 gates**. It starts lining up with the next opening while its wings are still inside the first one. [Watch the three courses](benchmarks/thrust-flight/flying-the-gaps.mp4) · [See one gate crossing](benchmarks/thrust-flight/flying-the-gaps.mp4#t=27) · [See the results](benchmarks/thrust-flight/flying-the-gaps.mp4#t=32)

The packaged notebook repeated all 224 controls and all 896 camera pictures on October’s course. Across the four standard games, all 596 controls and decision pictures matched, as did all four scores. Both source suites passed 535 tests. I released the new notebook. [Download it](https://github.com/lucronn/sdcp/releases/download/thrust-flight-evidence/sdcp-contest.ipynb) · [Measurements and game files](benchmarks/thrust-flight/) · [Registered test](https://github.com/lucronn/sdcp/issues/112)

## Ten minutes in the mine

I gave both notebooks ten minutes on the same map. The previous notebook lost its base in **1:34** and spent the rest of the run looking at the defeat screen. The revision excavated **72 blocks**, paid for two generators and a smelter, and was still playing after **9:59**. [Watch both games](benchmarks/mining-endurance/ten-minutes.mp4) · [Jump to the defeat screen and final frame](benchmarks/mining-endurance/ten-minutes.mp4#t=30.05) · [See the counts](benchmarks/mining-endurance/ten-minutes.mp4#t=35.05)

Both answered all 2,999 turns. The revision’s time is how long its first battle was visible before practice ended. The organizer saved a score of zero for both. [Original pictures and score files](benchmarks/mining-endurance/) · [Registered comparison](https://github.com/lucronn/sdcp/issues/111)

## Two generators from rewritten instructions

I told the mining agent to “point at” a construction site. The previous notebook entered the game and bought nothing. The revision excavated **12 blocks and bought two generators** in 30 seconds. It did the same when I wrote “rest the pointer,” on both Mac and Linux. [Watch both players](benchmarks/pictured-mining/mining.mp4) · [See the first purchase](benchmarks/pictured-mining/mining.mp4#t=14.9) · [Watch the Linux run](benchmarks/pictured-mining/mining.mp4#t=19.9) · [See all three results](benchmarks/pictured-mining/mining.mp4#t=34.8)

The first generator took the stone balance from six to zero. Both notebooks survived the same 29 observable seconds. The revised notebook kept all 596 original decisions in the four standard games. [Original pictures and test results](benchmarks/pictured-mining/) · [Download the notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-mining-controls) · [Registered comparison](https://github.com/lucronn/sdcp/issues/110)

## Playing the maze without choosing the moves

I gave the maze player the answers. On ARM64 it spent **0.035 seconds** on its decisions instead of **1.46 seconds**. Playing 30 seconds of the maze still took **50.4 seconds**. On x86-64 the biggest saving was **0.4 seconds** in a 77.7-second run. [Watch the comparison](benchmarks/maze-control-clock/maze-clock.mp4) · [Jump to ARM64](benchmarks/maze-control-clock/maze-clock.mp4#t=18.6) · [See all four timings](benchmarks/maze-control-clock/maze-clock.mp4#t=31.1)

I checked every move and camera picture. The organizer gave both seeds the same route, so this measures repeated trips through one maze. Most of the wait came after the player had already answered. [Ten runs and original evidence](benchmarks/maze-control-clock/) · [Linux contest readiness](https://github.com/lucronn/sdcp/issues/94)

## The $40 between decisions

My pilot picked up $40 at 59.75 seconds. The camera saw the new balance twice. The practice scorer checked once and wrote down **$870**. I let it read the last two pictures after the flight. It now records **$910**. [Watch the flight](benchmarks/flight-closing/last-pickup.mp4) · [Jump to the pickup](benchmarks/flight-closing/last-pickup.mp4#t=7.8) · [See the results](benchmarks/flight-closing/last-pickup.mp4#t=11.4)

The repeat matched all 299 controls and all 1,196 game pictures. The two fresh flights still scored **$590** and **$500**. The contestant notebook is byte-identical. [Original pictures and measurements](benchmarks/flight-closing/) · [Download the updated practice runner](https://github.com/lucronn/sdcp/releases/tag/flight-closing-receipts) · [Registered test](https://github.com/lucronn/sdcp/issues/109)

## Flying past the shield

The released pilot went for a white shield and lost a ship at **26.4 seconds**. I taught the trial to pass up the shield when a line of blue streaks was crossing its path. Its eighth ship lasted until **28.0 seconds**. Both finished on seven ships and $590. [Watch the flights](benchmarks/flight-crossing/wave-crossing.mp4) · [Jump to the first loss](benchmarks/flight-crossing/wave-crossing.mp4#t=7.1) · [See the fresh-course results](benchmarks/flight-crossing/wave-crossing.mp4#t=34)

Across two fresh Mac flights the scorer confirmed **$1,830** for the release and **$1,890** for the trial. They finished with **12 and 9 ships**, respectively. The release test required 3% more game dollars and at least as many ships. I kept the released notebook. The camera also caught a last-moment $40 pickup the scorer missed. [All ten flights and the final pictures](benchmarks/flight-crossing/) · [Registered test](https://github.com/lucronn/sdcp/issues/108)

## Flying after the instructions change

I rewrote the controls for the same space game. On Mac the previous notebook earned **$40** in each 30-second flight. The revision earned **$540** with the first wording and **$590** with the second. On Linux, the previous player spent all 30 seconds looking at the Play button. The revision clicked it and earned **$560**. [Watch both players](benchmarks/flight-briefs/anonymous-flight.mp4) · [Jump to the Linux flight](benchmarks/flight-briefs/anonymous-flight.mp4#t=29.8) · [See the three results](benchmarks/flight-briefs/anonymous-flight.mp4#t=60)

Hiding the name in the organizer's metadata had made no difference on its own. The fragile part was the wording. The revised notebook checks the written controls alongside the visible menu or life icons. These are earnings shown in local practice. [Scorecards and original pictures](benchmarks/flight-briefs/) · [Registered comparison](https://github.com/lucronn/sdcp/issues/107)

I released this notebook after it matched all 596 controls and decision pictures in the four standard games. The packaged file reproduced the $590 flight. [Download the notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-flight-briefs) · [Release checks](benchmarks/flight-briefs/selection.json)

## One notebook, four public games

I gave the released notebook 30 seconds in each of the four public contest games. It scored **169** on the road, reached **floor 4** in the dungeon, bought **two generators** in the cave, and earned **$540** in one flight. The replay puts the four games on the same clock. [Watch all four games](benchmarks/four-games/released-notebook/four-games.mp4) · [See the first generator purchase](benchmarks/four-games/released-notebook/four-games.mp4#t=13.2) · [Jump to the results](benchmarks/four-games/released-notebook/four-games.mp4#t=30)

All **596 decisions** reproduced the same pictures and controls as the release test. These are local practice results. The organizer’s score file recorded zero for all four. [Scores, original pictures and organizer files](benchmarks/four-games/released-notebook/)

## Reading the Linux flag

Linux drew a flag one pixel higher than my reader expected. I changed the player to compare the flag on the board with the one on the game's own button. On the board where it stalled at 11 squares, it opened **all 80** and won in **51.7 seconds**. On four more unseen Linux boards it won **one**, up from zero. The other three still stalled. [Watch all five boards](benchmarks/pictured-minefield/pennant-portability/linux-flags.mp4) · [Jump to the fresh win](benchmarks/pictured-minefield/pennant-portability/linux-flags.mp4#t=13.1) · [Measurements and original games](benchmarks/pictured-minefield/pennant-portability/) · [Registered comparison](https://github.com/lucronn/sdcp/issues/106)

I selected this notebook after it matched the previous release on all **596 controls and pictures** in the four standard games. A fresh Linux runner rebuilt it from the source package, won F again, and matched all 299 controls and pictures. [Download the contest notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-minefield-flags) · [Standard games](benchmarks/pictured-minefield/pennant-portability/stock.json) · [Packaged-repeat check](benchmarks/pictured-minefield/pennant-portability/installed-repeat.json)

## The same flag on two computers

The same notebook won the same Minesweeper board on Mac in **51.7 seconds** and stopped at **11 of 80 safe squares** on Linux. Linux drew the flag one pixel above my cutoff. Across four unseen Linux boards the release and the candidate opened 11, 69, 1 and 0 squares each. All eight games delivered every scheduled reply. The public release stays in place. [Watch Mac and Linux side by side](benchmarks/pictured-minefield/pennant/four-linux-boards.mp4) · [Jump to the Mac win](benchmarks/pictured-minefield/pennant/four-linux-boards.mp4#t=5.2) · [Four Linux pairs and original records](benchmarks/pictured-minefield/pennant/) · [Registered study](https://github.com/lucronn/sdcp/issues/105)

## The last flag

The Minesweeper player opened all 80 safe squares in 26.5 seconds. The game had nothing to say. I replayed that board and had a diagnostic mark the 17 mines still missing flags. At **46.7 seconds** the game finally said **YOU WIN!** The practice organizer recorded a zero for both runs. [Watch them side by side](benchmarks/pictured-minefield/flag-finish/last-flag.mp4) · [Jump to the last flag](benchmarks/pictured-minefield/flag-finish/last-flag.mp4#t=25) · [Final game picture](benchmarks/pictured-minefield/flag-finish/first/finish.jpg) · [Measurements and original runs](benchmarks/pictured-minefield/flag-finish/) · [Registered test](https://github.com/lucronn/sdcp/issues/104)

## Two flags and a safe square

I taught the Minesweeper player to use the little question-mark button when the clues ran out. Each press marks one mine. On the first unseen board it opened **80 of 80 safe squares in 26.5 seconds**. The previous player stopped at 7. On the second board it opened **5**, up from 1. After three hints, the remaining clues still left every covered square in doubt or known to be a mine. [Watch both boards](benchmarks/pictured-minefield/visible-help/visible-help.mp4) · [Jump to the board it cleared](benchmarks/pictured-minefield/visible-help/visible-help.mp4#t=8) · [Original pictures and move checks](benchmarks/pictured-minefield/visible-help/) · [Registered comparison](https://github.com/lucronn/sdcp/issues/103)

I released the new notebook after it matched all **596 controls and game pictures** across the four standard games. A fresh game with the packaged file cleared the first minefield again and matched all 299 controls. Replaying the five original games on native x86-64 Linux and Mac reproduced all **1,495 decisions** on each. [Download the notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-minefield-help) · [Four-game regression](benchmarks/pictured-minefield/visible-help/stock.json) · [Installed repeat](benchmarks/pictured-minefield/visible-help/installed-repeat.json) · [Linux verification](https://github.com/lucronn/sdcp/actions/runs/50938530747)

## When the corner gives you a two

I gave the released player and a trial the same Minesweeper boards. The release opened zero squares. On the calibration board, the trial opened **69 of 80 safe squares**. On both unseen starts it opened **one**. Both corners showed a 2. Two of the three neighbors were mines, and the clue couldn’t say which two. The trial stopped. The release test required a win. I kept the existing player. [Watch all three boards](benchmarks/pictured-minefield/minefield.mp4) · [Jump to the unseen corner](benchmarks/pictured-minefield/minefield.mp4#t=13.6) · [Six original games and the move checks](benchmarks/pictured-minefield/) · [Registered test](https://github.com/lucronn/sdcp/issues/102)

## The four-game clock on two Linux machines

I ran four games on two Linux machines. **Only Off Line finished its full ten minutes on both.** The other three hit the organizer’s time limit on each machine. A minute of Blarglike took **139 real seconds on x86-64 and 113 on ARM64**. The hosts delivered 8,616 and 9,456 of 11,996 scheduled replies, respectively. Both runs recorded zero notebook callback errors. [All eight runs and original organizer files](benchmarks/submission-output/public-roster/hosted-linux/) · [Test registered before play](https://github.com/lucronn/sdcp/issues/94#issuecomment-7929963608)

![Real seconds needed for one game minute on each of the three measured hosts](benchmarks/submission-output/public-roster/hosted-linux/clocks.png)

## The card release on a Linux browser

I ran both downloadable notebooks on three card shuffles in the same Linux browser. Both notebooks found all five pairs on all three shuffles and clicked the same cards in the same order. The new release finished **1.4 seconds sooner** on each repeat. On the unseen shuffle it finished in **41.9 seconds**, down from 43.5. Replaying the original pictures reproduced all 1,794 decisions. [Watch all three comparisons](benchmarks/card-pairs/print-motion/linux/linux-shuffles.mp4) · [Jump to the unseen shuffle](benchmarks/card-pairs/print-motion/linux/linux-shuffles.mp4#t=27.1) · [Six scorecards and the original pictures](benchmarks/card-pairs/print-motion/linux/) · [Registered comparison](https://github.com/lucronn/sdcp/issues/91#issuecomment-7930026330)

## Recognizing a pair while the cards are moving

My card player turned over the same squares and finished **1.4 seconds sooner on each of two fresh shuffles**. The old grader gave it three pairs out of five on the second board. The pictures showed all five. I changed how the grader compares two prints while a card is still flipping, then checked it against the pictures of all 30 attempted pairs across both notebooks. It credited all 20 matches and rejected all 10 wrong guesses. I released the revised notebook after it reproduced all **596 controls and pictures** in four other games. [Watch both shuffles](benchmarks/card-pairs/print-motion/fresh-shuffles.mp4) · [Jump to the matching trains](benchmarks/card-pairs/print-motion/fresh-shuffles.mp4#t=19.35) · [Every attempt and both scorecards](benchmarks/card-pairs/print-motion/) · [Registered test](https://github.com/lucronn/sdcp/issues/101)

## Waiting for a card it remembers

The first trial saw a truck and flipped the wrong card. I changed the player to wait when its early picture matched none of the cards it remembered. That brought the original shuffle down from the released player’s **38.1 seconds to 36.9** with the same 14 clicks. On two new shuffles it chose the same 14 squares in the same order as the release and returned to the chooser **0.8 and 1.4 seconds sooner**. The scorer verified two pairs on the first and four on the second. The release test required all five on at least one fresh board. I kept the released notebook. [Watch the three comparisons](benchmarks/card-pairs/first-reveal/known-choice/remembered-cards.mp4) · [Jump to the truck](benchmarks/card-pairs/first-reveal/known-choice/remembered-cards.mp4#t=5.8) · [See the four pairs the scorer missed](benchmarks/card-pairs/first-reveal/known-choice/uncredited-prints.png) · [Original game pictures and scorecards](benchmarks/card-pairs/first-reveal/known-choice/) · [Registered release test](https://github.com/lucronn/sdcp/issues/100)

## The truck it had already seen

I let the notebook pick its second card 0.2 seconds sooner. On both shuffles it needed **two extra clicks** and took **3.4 seconds longer** to get back to the deck chooser. On the first board it flipped a new card instead of picking the matching truck it had already seen. All 1,196 moves replayed exactly. I kept the released notebook. [Watch both shuffles](benchmarks/card-pairs/first-reveal/card-turns.mp4) · [See the truck at both decision times](benchmarks/card-pairs/first-reveal/truck.png) · [Original games and results](benchmarks/card-pairs/first-reveal/) · [Registered test](https://github.com/lucronn/sdcp/issues/99)

## Waiting for the last Tetris shift

I let the screen catch up before sending the last sideways move. On two fresh boards, the player that could see the next piece went from **2 cleared rows to 11**. The released player cleared **4**. Timing alone improved the first board and lost two rows on the second. All twelve games answered every turn. [Watch the four players on both boards](benchmarks/worded-game-starts/block-court/horizontal-steps/fresh-boards.mp4) · [Jump to the second board](benchmarks/worded-game-starts/block-court/horizontal-steps/fresh-boards.mp4#t=20) · [All twelve games and final counters](benchmarks/worded-game-starts/block-court/horizontal-steps/) · [Release checks](https://github.com/lucronn/sdcp/issues/98)

Both notebooks cleared eight rows on the older three-minute board and removed 13 bricks in Breakout. Across the four standard games, all **596 controls and screen images** matched. I selected the new notebook after the installed copy reproduced all 299 turns on the original Tetris board. [Watch the older board](benchmarks/worded-game-starts/block-court/horizontal-steps/plain-board.mp4) · [Download the tested notebook](https://github.com/lucronn/sdcp/releases/download/pictured-tetris-input-timing/sdcp-contest.ipynb) · [Installed repeat](benchmarks/worded-game-starts/block-court/horizontal-steps/qualification/installed.json)

## The sixth left press

My Tetris player needed five moves to reach column 3. The game acknowledged all five, but the screen had only shown four. The player pressed left again. It reached column 3, sailed into column 2, then spent the rest of the drop steering back and forth. I replayed all **299 decisions** to check where the extra press came from. [Watch the 18-second replay](benchmarks/worded-game-starts/block-court/horizontal-steps/sixth-press.mp4) · [See the extra press](benchmarks/worded-game-starts/block-court/horizontal-steps/sixth-press.mp4#t=6) · [Original pictures and input record](benchmarks/worded-game-starts/block-court/horizontal-steps/)

## Reading the next Tetris piece

I taught the contest notebook to read the next piece beside the board. It called **17 pieces correctly**. In the first game, both players made the same 214 moves before the release rotated and the trial went right. Three seconds later the release cleared a row. The trial didn’t. The second game was identical down to the last move. The release won **four rows to three** across the two boards, so I kept it. [Watch both boards](benchmarks/worded-game-starts/block-court/preview/two-boards.mp4) · [Jump to the first different move](benchmarks/worded-game-starts/block-court/preview/two-boards.mp4#t=21.5) · [Final screens and all four original games](benchmarks/worded-game-starts/block-court/preview/)

## Measuring the downloaded racing notebook on the Linux contest clock

I ran the downloaded notebook through four public games on Linux. It served **11,888 of 11,996 scheduled replies** with zero callback errors or input timeouts. Three games reached ten minutes. Two met every condition. Blarglike finished one picture short and Asteroid Capitalist stopped **21.3 game seconds early**. Both notebook saves produced the expected file. [All four results and the clock comparison](benchmarks/racing-health/car-ink-bounds/stock-linux/) · [Original organizer files and CPU samples](benchmarks/racing-health/car-ink-bounds/stock-linux/linux-originals.tar.gz)

I measured the browser and notebook separately. In the last game, Chrome's software graphics process averaged **1.53 CPU cores**, and the notebook averaged **0.013**. The observer covered 99.6% of that game's wall time. [Measurements](benchmarks/racing-health/car-ink-bounds/stock-linux/results.json) · [Registered run](https://github.com/lucronn/sdcp/issues/94#issuecomment-7924936059)

![CPU use by the notebook and browser in each of the four public games](benchmarks/racing-health/car-ink-bounds/stock-linux/cpu-cores.png)

## The smaller car search on two fresh courses

On course A the released player reached **351** visible points and the smaller car search reached **351**. On course B they reached **349** and **349**. I selected the smaller car search for the practice notebook. [Four scorecards and original game pictures](benchmarks/racing-health/car-ink-bounds/fresh-races/) · [Watch the measured car search](benchmarks/racing-health/car-ink-bounds/car-search.mp4) · [Registered criteria](https://github.com/lucronn/sdcp/issues/96)

I downloaded the selected notebook and replayed all four races through the organizer’s prediction endpoint. It reproduced **1,196 of 1,196** replies on both Linux and Mac, including turns where keys were already held. [Watch both courses side by side](benchmarks/racing-health/car-ink-bounds/complete-replay/two-fresh-courses.mp4) · [Check the four reply logs](benchmarks/racing-health/car-ink-bounds/complete-replay/) · [Download the tested notebook](https://github.com/lucronn/sdcp/releases/tag/bounded-racing-car-search)

## Running the downloadable notebook through the Linux organizer

I downloaded the selected notebook and ran it in both supported Linux save layouts. Each wrote the expected placeholder. The stock organizer ran one participant for **39.48 of 40 game minutes**, applying **11,840 of 11,996** scheduled replies. 3 of four games met the registered delivery and timing criteria. [Game results and original files](benchmarks/numbered-tiles/portable-digits/browser-regular/stock-run/) · [Registered experiment](https://github.com/lucronn/sdcp/issues/94)

## Two animated 2048 boards on Linux

I ran the downloadable contest notebook on the original 2048 with its animations on. It reached the **2,048 tile on both boards**. The win messages appeared at 9:47.65 and 9:01.85 on the game clocks. The final scores were **22,044** on the board used in the Mac run and **20,548** on a fresh board. The gateway applied all **7,198 replies** on time. I replayed the original pictures and reproduced every decision.

The two replay downloads are **58.9% and 59.1% smaller** than the original gzip archives. Every file matched after decompression. [Watch the 47-second replay](benchmarks/animated-number-merge/linux-release/two-linux-boards.mp4) · [Read the scores and check the pictures](benchmarks/animated-number-merge/linux-release/) · [Download the complete games](https://github.com/lucronn/sdcp/releases/tag/animated-2048-linux-two-boards)

## Repeating the four Linux games on AC power

I repeated the same four ten-minute games on the same six-core Debian guest. The first run reached 500.3 game seconds in Asteroid Capitalist before the clock stopped it. The repeat reached **600 seconds** and applied **11,996 of 11,996** scheduled replies across the four games. 4 of 4 games met the original delivery and timing requirements. [Both original clocks and score files](benchmarks/card-pairs/linux-release/powered-repeat/) · [The first run’s power interruption](benchmarks/card-pairs/linux-release/host-power-events.txt)

## Finding the same car with 58% less CPU

In Off Line, I narrowed the search for the car from the whole bottom half of the picture to the area around its visible pixels. Across two recorded races, both players gave the same steering commands on **898 of 898 turns**. Finding the car used **58% less CPU**. Counting everything the player did on a turn, CPU time fell **6.5%** on one race and **7.6%** on the other.

The 12-second replay draws both search areas on the same game pictures. The timing qualified the change for two fresh races. [Watch the two car readers](benchmarks/racing-health/car-ink-bounds/car-search.mp4) · [Timing table and original measurements](benchmarks/racing-health/car-ink-bounds/) · [Follow the fresh races](https://github.com/lucronn/sdcp/issues/96)

## Two new shuffles for the faster tile reader

Both notebooks solved two fresh Linux puzzles with the same **27 moves on the 3×3** and **94 moves on the 4×4**. I checked every move against the next picture. They finished at the same game times, 6.0 and 19.4 seconds. On the earlier timed recordings, the new reader used **18% and 33% less decision CPU**. I selected it for the practice notebook. [Watch the 4×4](benchmarks/numbered-tiles/exact-cell-reads/fresh-shuffles/same-4x4.mp4) · [Watch the 3×3](benchmarks/numbered-tiles/exact-cell-reads/fresh-shuffles/same-3x3.mp4) · [All four game results and the original pictures](benchmarks/numbered-tiles/exact-cell-reads/fresh-shuffles/)

## Reading the same puzzle tiles with less CPU

On a recorded 4×4 sliding puzzle, 898 of 944 tile readings saw pixels the player had already read. Remembering those readings cut the CPU time for all 59 decisions from **493 ms to 331 ms**, a **33% reduction**. On the 3×3 puzzle it went from **162 ms to 133 ms**, down **18%**. The player made the same 79 clicks and stopped on the same two solved boards in all nine paired Linux runs.

These numbers measure decision time across each recording. Two fresh live games are the next release check. [Watch the original 4×4 game](benchmarks/numbered-tiles/portable-digits/browser-regular/same-4x4.mp4) · [Watch the original 3×3 game](benchmarks/numbered-tiles/portable-digits/browser-regular/same-3x3.mp4) · [Read the timing table and original measurements](benchmarks/numbered-tiles/exact-cell-reads/) · [Follow the live-game check](https://github.com/lucronn/sdcp/issues/95)

## Reading the numbers on two new Linux puzzles

The first portable notebook solved **0 of 2** fresh sliding puzzles on Linux. After I added the digits from the font the game actually drew, the revised notebook solved **2 of 2**. The 3×3 finished at 4.8 game seconds with 21 confirmed moves, and the 4×4 finished at 12.2 game seconds with 58 confirmed moves. I selected the updated practice notebook. [Watch the 4×4 comparison](benchmarks/numbered-tiles/portable-digits/browser-regular/same-4x4.mp4) · [Watch the 3×3 comparison](benchmarks/numbered-tiles/portable-digits/browser-regular/same-3x3.mp4) · [All four games and the release decision](benchmarks/numbered-tiles/portable-digits/browser-regular/)

I downloaded the public notebook and replayed the two games through Kaggle’s SDK on my Mac. All **81 replies** matched, including the 79 clicks and both stops. [Download this notebook](https://github.com/lucronn/sdcp/releases/download/browser-digit-reference/sdcp-contest.ipynb) · [Check every reply](benchmarks/numbered-tiles/portable-digits/browser-regular/delivery/)

## Two fresh Linux puzzles with the fonts missing

I took the optional fonts away and gave both notebooks the same two new shuffles. The previous notebook solved **0 of 2**. The notebook carrying its own digit shapes solved **0 of 2**. On the 3×3 board it made 0 confirmed moves in 350 observations and ended unsolved. On the 4×4 board it made 0 confirmed moves in 350 observations and ended unsolved. The previously installed practice notebook remains selected. [Watch the 4×4 comparison](benchmarks/numbered-tiles/portable-digits/same-4x4.mp4) · [Watch the 3×3 comparison](benchmarks/numbered-tiles/portable-digits/same-3x3.mp4) · [Original screens, moves and full Linux results](benchmarks/numbered-tiles/portable-digits/#two-fresh-puzzles)

## The fourth Linux game hit the clock

The selected notebook played 38m 20.3s of the scheduled 40 game minutes on Debian ARM64. The organizer applied **11,497 of 11,996 scheduled replies** from one participant in 46m 08s. Both notebook save layouts wrote the expected placeholder. Asteroid Capitalist reached 500.3 of 600 game seconds before the organizer’s 840-second allowance expired. Its log lists 2,501 steps and its cadence counter records 2,500 applied replies. The browser drew 10,005 of 12,000 frames, with zero recorded input timeouts or browser relaunches. The Mac hosting the guest entered low-power sleep for 54m 44s during this game and resumed on AC power. This first run cannot isolate the notebook’s contribution to the slowdown. The stock roster missed the registered criteria. See the game-specific reasons in the scorecard. [Four game results](benchmarks/card-pairs/linux-release/README.md#the-stock-organizers-full-schedule) · [Organizer Parquet](benchmarks/card-pairs/linux-release/stock/gateway/submission.parquet) · [Clock and delivery checks](benchmarks/card-pairs/linux-release/stock-results.json)

The same notebook's card test credited five pairs on one shuffle and four on the other. [Watch the November comparison](benchmarks/card-pairs/linux-release/same-shuffle.mp4) · [See the December pair the scorer missed](benchmarks/card-pairs/linux-release/trial-fresh/replay.mp4#t=24.2)

## Reading the first board twelve milliseconds sooner

I reused a grayscale lookup the racer already had. On a Linux machine without the optional fonts, the first 4×4 puzzle took **59 ms to read**, down from **71 ms**. The 3×3 went from **50 ms to 44 ms**. Both notebooks read all 32 archived boards correctly.

The larger board used 15.07% less CPU. The smaller saved 13.53%. I had set the cutoff at 15% on both, so this version stays on the bench. [See all 18 paired reads](benchmarks/numbered-tiles/first-read/first-read-times.png) · [Linux and Mac measurements](benchmarks/numbered-tiles/first-read/#first-linux-result) · [Registered experiment](https://github.com/lucronn/sdcp/issues/93)

## Reading 32 boards without system fonts

My puzzle player could read all 32 archived boards on a normal Linux machine. When its fonts went missing, so did all 32 boards. Carrying 21,810 bytes of digit references inside the notebook brought the count back to **32 of 32**, including eight reserved pictures. Neither player returned an incorrect board. [See the same puzzle and both readings](benchmarks/numbered-tiles/portable-digits/linux-board.png) · [All results and the two font profiles](benchmarks/numbered-tiles/portable-digits/) · [Hosted Linux check](https://github.com/lucronn/sdcp/actions/runs/50844550806)

## Two shuffles in a Linux browser

I replayed two one-minute practice shuffles in a fresh Debian 13 ARM64 browser. The previous notebook found 2 of 5 pairs in November and 1 of 5 in December. The same scorer credited the new player with 5 of 5 by 32.4 s and 4 of 5 by 33.4 s, respectively. [Watch the 15-second comparison](benchmarks/card-pairs/linux-release/same-shuffle.mp4) · [November, previous](benchmarks/card-pairs/linux-release/parent-known/replay.mp4) · [November, selected](benchmarks/card-pairs/linux-release/trial-known/replay.mp4) · [December, previous](benchmarks/card-pairs/linux-release/parent-fresh/replay.mp4) · [December, selected](benchmarks/card-pairs/linux-release/trial-fresh/replay.mp4)

The December player made the same 299 moves as on the Mac. The Linux scorer missed the bus. [See the two orange cards and the empty squares](benchmarks/card-pairs/linux-release/linux-buses.png) · [Watch from the second click](benchmarks/card-pairs/linux-release/trial-fresh/replay.mp4#t=24.2)

The organizer received 1,196 of 1,196 scheduled replies. With Debian’s DejaVu fonts installed, all 491 source tests passed. [Linux and Mac scorecards](benchmarks/card-pairs/linux-release/README.md) · [First Linux test run](benchmarks/card-pairs/linux-release/initial-suite.txt) · [Tracked experiment](https://github.com/lucronn/sdcp/issues/91)

## Remembering a match between decisions

My old player found **two of five pairs** and spent the rest of the minute looking at six face-down cards. The revised player cleared the same shuffle in **32.4 seconds**. It used two pictures 50 milliseconds apart to remember a match that disappeared between decisions. [Watch both players for 15 seconds](benchmarks/card-pairs/brief-faces/same-shuffle.mp4) · [Original minute](benchmarks/card-pairs/brief-faces/parent-known/replay.mp4) · [Revised minute](benchmarks/card-pairs/brief-faces/trial-known/replay.mp4#t=30.4)

On the separately seeded shuffle the previous player found **1 of five** and the revision found **5 of five**. Its fifth match cleared at **33.4 seconds**. I selected the revision for the Mac contest notebook. [Original fresh game](benchmarks/card-pairs/brief-faces/parent-fresh/replay.mp4) · [Revised fresh game](benchmarks/card-pairs/brief-faces/trial-fresh/replay.mp4) · [Scores and release decision](benchmarks/card-pairs/brief-faces/) · [Trial record](https://github.com/lucronn/sdcp/issues/90)

## A fresh shuffle for the faster card reader

On a new shuffle the notebook cleared **2 of five pairs**. The last match I could verify was at **21.6 seconds**. Both frozen notebooks reproduced all **299 controls** from those game pictures. [Watch the original game](benchmarks/card-pairs/color-borders/live/fresh-shuffle.mp4) · [Jump to the last verified match](benchmarks/card-pairs/color-borders/live/fresh-shuffle.mp4#t=20.1)

The four regular games matched on **596 of 596 controls** and **596 of 596 pictures**. I kept the previous notebook. The trial needed all five matches to ship. [Decision and test results](benchmarks/card-pairs/color-borders/live/results.json) · [Trial record](https://github.com/lucronn/sdcp/issues/89)

## Four games with one notebook

One notebook played **40 game minutes** across four games on the Mac. The organizer applied **11,996 of 11,996 scheduled replies**. Every scheduled turn received a reply. 5,598 replies sent controls and 6,398 deliberately skipped a turn. The public kit returned no raw score in any game and wrote four zeroes to its score file. [Four-game results and registered criteria](benchmarks/submission-output/public-roster/staircase-notebook/) · [Original score file](benchmarks/submission-output/public-roster/staircase-notebook/mac/gateway/submission.parquet) · [Experiment record](https://github.com/lucronn/sdcp/issues/88)

## Finding the same card borders faster

My memory-game player needed five pictures to find the cards. Reading their borders took almost 100 ms. I gave it the border calculation from Breakout. On the first shuffle, choosing all 299 moves went from **248 ms of CPU to 137 ms**. The game still lasted a minute. [Watch the five pictures and the results](benchmarks/card-pairs/color-borders/five-border-scans.mp4)

The paired CPU savings were **45%, 36% and 11%** on three card games. Two of five trials on the smaller window were slower. Across four card games and two Breakout games, both notebooks made the same **1,494 moves**. [Timings and original game records](benchmarks/card-pairs/color-borders/) · [Fresh-shuffle qualification](https://github.com/lucronn/sdcp/issues/89)

## Keeping one battery in reach

On floor 25 the maze player had seven charge. Both moves gave the three pictured flowers the same catch estimates. The original player went down and lost its last route to a battery. The revision went left. The routes met again 0.8 seconds later. Both players ran out of charge at **2:49.4** on the same game frame. [Watch both original games](benchmarks/maze-refill-tie/two-routes.mp4) · [Open the decision](benchmarks/maze-refill-tie/october.mp4#t=166.4)

Both players finished with **700 points**. The trial missed its registered October target. I kept the installed notebook. The October trial answered all 2,999 scheduled turns. [Full trial at the high score](benchmarks/maze-refill-tie/october.mp4#t=166) · [Original control camera](benchmarks/maze-refill-tie/october-control.mp4) · [Game records and selection criteria](benchmarks/maze-refill-tie/) · [Experiment record](https://github.com/lucronn/sdcp/issues/87)

## One move to the stairs

The two notebooks gave the same first **1,910 replies**. With two charge on floor 30, the previous player went down toward a battery three moves away. The revision went left onto the stairs. At **6:22.6** the screen showed floor 31 and **1,302 points**. [Watch the 12-second comparison](benchmarks/maze-last-return/one-move-to-the-stairs.mp4) · [See the decision in the full game](benchmarks/maze-last-return/full-december.mp4#t=382) · [Check the score and original game pictures](benchmarks/maze-last-return/)

The ten-minute best went from **1,260 to 1,302**. The candidate answered all **2,999** scheduled turns. [Jump to the best score](benchmarks/maze-last-return/full-december.mp4#t=382.4) · [Follow the experiment](https://github.com/lucronn/sdcp/issues/86)

The five clean ten-minute games scored **1,302** on December 11, **957** on September 14, **1,911** on June 8, **1,566** on December 21 and **700** on October 3. The four short games matched 596 of 596 consecutive pictures and replies. The rebuilt December run matched its first 1,949 of 1,949. Selected after the registered games. [Watch the rebuilt repeat](benchmarks/maze-last-return/rebuilt-repeat.mp4#t=382) · [Five-game result](benchmarks/maze-last-return/cohort.json) · [Notebook decision](benchmarks/maze-last-return/selection.json)

## Eight charge and a battery nine moves away

My maze player ran out of charge on two boards. In one room it had **eight charge and a battery six moves away**. In the other, the battery was **nine moves away**. The second room had an actual battery problem. I taught the player to remember the difference on its next attempt. [Watch the 27-second comparison](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/eight-charge.mp4) · [Watch the final moves to 1,260](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/the-last-few-moves.mp4) · [Compare the two entrances](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/two-entrances.jpg)

On December 11 the first fix changed a left turn and scored **1,216**. The second reached **1,260** at **6:22.2**. It kept September at **957** and scored **700** on a fresh October board, against the installed player's **700**. I selected the second notebook. [See the score on screen](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/supply-shortage/december-peak.jpg) · [All five boards and game recordings](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/) · [Notebook and source](https://github.com/lucronn/sdcp/releases/tag/maze-entry-shortage) · [Experiment record](https://github.com/lucronn/sdcp/issues/85)

A separate retry test checks why the player walked away from the stairs on the 1,260-point picture. [Source and seven archive comparisons](benchmarks/maze-last-return/) · [Next live experiment](https://github.com/lucronn/sdcp/issues/86)

[Jump to 957 in the full September game](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/supply-shortage/full-september-supply-rule.mp4#t=569.4) · [Jump to 1,260 in the full December game](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/supply-shortage/full-december-supply-rule.mp4#t=382) · [Compare the three recorded pairs](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/route-delays.json)

[Full December first trial](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/full-december-left-turn.mp4) · [Full December second trial](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/supply-shortage/full-december-supply-rule.mp4) · [Full September second trial](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/supply-shortage/full-september-supply-rule.mp4) · [Control opening](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/december-control-opening.mp4) · [First clean repeat](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/left-turn-repeat.mp4) · [Second clean repeat](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/supply-shortage/supply-rule-repeat.mp4) · [Repeat with a missed turn](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/repeat-with-one-missed-picture.mp4) · [Wall limit at 9:40.6](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/unfinished-cameras/december-wall-limit.mp4) · [Incomplete observation grid at 6:30.0](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/unfinished-cameras/shortage-repeat-missed-turn.mp4) · [Incomplete observation grid at 10:00.0](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/unfinished-cameras/shortage-september-missed-turn.mp4)

## The second right arrow

My maze player remembered going right twice. Its corridor planner also wanted to go right twice. This agreement prompted it to wait. I let it send the second arrow once both readings checked out. On the December 11 board it reached the same **1,216 points 14 seconds sooner**. [Watch the 24-second comparison](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/the-second-arrow.mp4) · [Watch the full game](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/full-december.mp4)

On September 14 it reached **957 points 19.2 seconds sooner**. December 21 saved eight seconds. June 8 finished its best run at exactly the same time. Across all four boards, every completed attempt followed the same sequence of squares, food and charge. I kept the selected notebook. The December target is still 1,260. [All four scores and timings](benchmarks/practice-score-references/flower-retries/exit-charge/second-arrow/) · [Follow the remaining 44 points](https://github.com/lucronn/sdcp/issues/85)

## Past floor seven with two charge left

My maze player kept arriving on floor seven with seven charge. The nearest battery was nine steps away. Two floors earlier it had found a better route, so I let it use that memory on its next visit. It matched all **40 moves**, took seven extra seconds and arrived on seven with **13 charge**. It reached floor eight with two left. There was a flower beside the door. [Watch the two players](benchmarks/practice-score-references/flower-retries/exit-charge/what-went-upstairs.mp4) · [See the original floor-eight picture](benchmarks/practice-score-references/flower-retries/exit-charge/first-floor-eight.jpg)

In ten minutes the installed player scored **84** and reached floor seven. The trial scored **957** and reached **floor 29**, clearing the 902-point practice reference. It ran out of charge on seven once. The installed player did it eight times. [Full trial](benchmarks/practice-score-references/flower-retries/exit-charge/full-trial.mp4) · [Game evidence and source](benchmarks/practice-score-references/flower-retries/exit-charge/) · [Experiment record](https://github.com/lucronn/sdcp/issues/84)

I selected the notebook after the separate board tied at 216 and all four regular games matched. Of three earlier boards I played again, one tied, one gained 145 points, and December 11 lost 44. [Download the notebook](https://github.com/lucronn/sdcp/releases/tag/maze-crossing-routes) · [Earlier results](benchmarks/practice-score-references/flower-retries/exit-charge/retention.json) · [December 11 follow-up](https://github.com/lucronn/sdcp/issues/85)

## A flower on the last move

My maze player had five moves of charge left. On the first visit it had seen where three flowers went. On the second, it used those pictures to turn right. Two seconds later, my installed player was out of charge. The trial caught a flower on its last move and had eleven charge to spend. [Watch the two players side by side](benchmarks/practice-score-references/flower-retries/the-flower-on-the-last-move.mp4) · [See both screens at the catch](benchmarks/practice-score-references/flower-retries/one-move-left.jpg)

The trial caught a second flower and picked up a battery. That left it with 15 charge. The next battery was 22 steps away. Its ten-minute best rose from **84 to 98**, but both players ran out of charge eight times on floor seven. I kept the installed notebook. [Full ten-minute trial](benchmarks/practice-score-references/flower-retries/full-trial.mp4) · [First 2:15 of the installed player](benchmarks/practice-score-references/flower-retries/selected-opening.mp4) · [Scorecards and original game evidence](benchmarks/practice-score-references/flower-retries/) · [Experiment record](https://github.com/lucronn/sdcp/issues/84)

## Eight attempts ended on floor seven

My maze player answered all **2,999 turns** in ten minutes. It also ran out of charge on the same floor eight times. Its best score was **84** against a practice reference of **902**. The ninth attempt was still on floor six when the clock ran out. [Watch the games and the eight attempts](benchmarks/practice-score-references/practice-score-replay.mp4) · [See floor seven with zero charge](benchmarks/practice-score-references/floor-seven.jpg) · [Read the scorecard](benchmarks/practice-score-references/september-maze.json)

The local score file had written zero for all four public games. I added a practice report that keeps that original answer beside what the game screen showed. In the archived ten-minute flight the player earned **$10,540 across five lives**, but its best life earned **$3,150** against a **$5,760** reference. Counting the money both ways makes the gap visible. [Four-game results and original recordings](benchmarks/practice-score-references/) · [Experiment record](https://github.com/lucronn/sdcp/issues/83)

## Giving the Breakout paddle its missing move

The game accepted my right-arrow press. The paddle hadn't moved yet. One decision later it was 28 pixels to the right. My notebook had been measuring the wrong move. On the widest board from the last test, fixing the timing took the player from **2 returns to 14 in 30 seconds**. It kept all three spare paddles. [Watch the three players](benchmarks/worded-game-starts/paddle-walls/command-clock/the-next-paddle-move.mp4) · [See the original three pictures](benchmarks/worded-game-starts/paddle-walls/command-clock/one-command.jpg)

On a fresh, larger court both earlier players made two registered returns. The revision made five. Across all five courts the three notebooks made 4, 18 and 55 returns. I selected the new notebook on my Mac after it repeated the fresh court with all 596 pictures and 149 controls matching. [All five scorecards and game archives](benchmarks/worded-game-starts/paddle-walls/command-clock/) · [Download the notebook](https://github.com/lucronn/sdcp/releases/tag/paddle-command-clock) · [Experiment record](https://github.com/lucronn/sdcp/issues/82)

## Finding the paddle inside the court

On four 30-second Breakout boards my installed player got **3–5 bricks** off the wall at once. The revision got **12–16**. It learned where the side walls ended and what the paddle looked like when it touched one. This also stopped it from trying to move a seam in the wallpaper. [Watch all four games side by side](benchmarks/worded-game-starts/paddle-walls/finding-the-paddle.mp4) · [See the seam it picked](benchmarks/worded-game-starts/paddle-walls/which-paddle.jpg) · [Compare every run](benchmarks/worded-game-starts/paddle-walls/)

The test I registered counted **16 returns against two**. I wanted four on every board. The widest one produced two, so the new notebook is a research build. A second check found 14 more returns across the four games. It also located two misses on the widest board, where the paddle fell short by 67 and 42 pixels. [Scorecards](benchmarks/worded-game-starts/paddle-walls/enclosed-paddle/outcomes.json) · [Replay audit](benchmarks/worded-game-starts/paddle-walls/component-audit.json) · [Download the research notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-paddle-walls) · [Experiment record](https://github.com/lucronn/sdcp/issues/82)

## Two returns and three misses in Breakout

My last Breakout clip showed the first brick breaking. I went back to see whether the paddle could send the ball back. It did, at **10.50 and 12.10 seconds**. The other three balls went past. The full-speed replay shows all five, including the quiet stretch back on the start screen. [Play the full run](benchmarks/worded-game-starts/block-court/breakout/can-it-return-the-ball.mp4) · [See the five encounters](benchmarks/worded-game-starts/block-court/breakout/) · [Check the original game pictures](benchmarks/worded-game-starts/block-court/breakout/game.tar.gz)

The earlier keyboard-start trial and the notebook I selected on my Mac saw the same five encounters on this seed. Each answered all 149 decisions. [Compare the two scorecards](benchmarks/worded-game-starts/block-court/breakout/contacts.json)

## Steering a falling piece

I gave each Tetris player four games of 30 seconds. The first knew how to press Space. Gravity landed **eight pieces** and cleared no rows. The revision read the board, steered the pieces and landed **22**, clearing **two rows**. It answered all **596 scheduled decisions**. On the independent fourth board it landed six pieces to the original’s two. [Watch the four comparisons](benchmarks/worded-game-starts/block-court/steering-the-next-piece.mp4) · [Check the pictures and all the runs](benchmarks/worded-game-starts/block-court/) · [Experiment record](https://github.com/lucronn/sdcp/issues/81)

The tricky bit was counting the squares. On one board the orange piece fell a single row and my reader decided the court was now nine columns wide. Checking the competing grids against the piece fixed that. On the original board the row counter changed from zero to one at **24.45 seconds**. [See the two frames](benchmarks/worded-game-starts/block-court/square-pitch/first-row.jpg) · [Check the competing grids](benchmarks/worded-game-starts/block-court/grid-evidence.json) On the same saved pictures, reading the board and choosing controls used **92% less CPU on A and 90% less on B**. [All timing passes](benchmarks/worded-game-starts/block-court/reader-cpu.json)

I selected the revision on my Mac after it kept the Breakout brick hit, matched all 596 decisions and pictures and all four scores on the regular games, and repeated the fourth Tetris board from the installed notebook. [Qualification](benchmarks/worded-game-starts/block-court/selection.json) · [Download the selected notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-tetris-court)

## Starting Tetris and Breakout

I gave two players the same instructions and 30 seconds in each game. The old player stayed on both title screens. The revision pressed Space once. Its first Tetris piece landed at **12.6 seconds**, courtesy of gravity. In Breakout the ball was moving at **3.45 seconds**, and a brick was gone by **4.65 seconds**. [Watch both games side by side](benchmarks/worded-game-starts/starting-two-games.mp4) · [Check the four original runs](benchmarks/worded-game-starts/) · [Experiment record](https://github.com/lucronn/sdcp/issues/80)

I kept the previous notebook installed. The revision answered **148 of 149** scheduled Tetris decisions. You can see the missing pictures at game time 12.2 seconds in the replay. [Measurements](benchmarks/worded-game-starts/results.json) · [Selection record](benchmarks/worded-game-starts/selection.json)

## Driving the race after the instructions change

I took the game name out of the contest packet and rewrote the driving instructions. The original player scored **5**. The revised player checked for the road and the car and scored **169** in the same 30 seconds. With a second wording and a wider window, the original player spent the race admiring the start screen. The revised one scored **171**. Same game, same fixed course. [Watch the 30-second comparison](benchmarks/racing-health/pictured-road/reading-the-road.mp4) · [Original pictures and all four scorecards](benchmarks/racing-health/pictured-road/) · [Experiment record](https://github.com/lucronn/sdcp/issues/79)

I swapped the two controls sentences on both opening pictures. The old player started for one sentence and skipped for the other, regardless of window size or objective. The revision started on all eight combinations. It also declined racing controls on 32 pictures from four other games. [First-decision comparison](benchmarks/racing-health/pictured-road/opening-installed.json) · [Revised replies](benchmarks/racing-health/pictured-road/opening-trial.json) · [Unrelated picture checks](benchmarks/racing-health/pictured-road/other-games.json)

I selected the revision on my Mac after all 596 regular-game decisions and pictures matched. The installed notebook repeated the wider race with the same 171 points. [Four-game qualification](benchmarks/racing-health/pictured-road/public-games.json) · [Installed repeat](benchmarks/racing-health/pictured-road/selected-check.json) · [Download the notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-racing-road)

## Fewer trips between warehouse crates

My warehouse player counted the cost of pushing a crate. Walking across the room was apparently free. I made it count the walk, too. The known board went from 36 walking steps to 32 and finished in **10.4 seconds instead of 11.2**. On the fresh board both players won in **7.2 seconds**. Across ten more warehouse openings, the new player planned **70 fewer walking steps** with the same 109 pushes. [Watch the players side by side](benchmarks/crate-pushing/walking-cost/walking-between-crates.mp4) · [Original games, planned routes and measured times](benchmarks/crate-pushing/walking-cost/) · [Experiment record](https://github.com/lucronn/sdcp/issues/78)

I played the layout with the largest predicted saving. The old player walked 41 squares. The new one walked 17. Both made the same 16 pushes, and the win appeared in **6.8 seconds instead of 11.6**. I selected the notebook on my Mac after all 596 decisions and pictures matched across the four regular contest games. [Check the live demonstration](benchmarks/crate-pushing/walking-cost/demonstration.json) · [Download the selected notebook](https://github.com/lucronn/sdcp/releases/tag/warehouse-walking-distance)

## Turning a corner in 400 milliseconds

I asked the racing game to go right and up. It acknowledged both arrows and went up. I reversed the list and it went right. All **25 readable paired presses** followed the last arrow. Giving the car one arrow after the other worked. It reached the same corner in **400 ms** when I sent both steps in one reply and **500 ms** when I waited for the next reply. Six of eight direction-and-order comparisons had enough repeats. [Watch the three ways to take a corner](benchmarks/racing-health/paired-arrows/turning-a-corner.mp4) · [Original pictures, input receipts and exclusions](benchmarks/racing-health/paired-arrows/) · [Experiment record](https://github.com/lucronn/sdcp/issues/77)

My installed player already queued turns this way in **10 of its 68 steering commands** during a fresh one-minute race. It finished with 349 on screen. [See the ten turns and the finish picture](benchmarks/racing-health/paired-arrows/installed-race/)

## A new warehouse in 11.2 seconds

Last time, the player parked every crate and the game still wanted two more rows. I fixed the win check and gave the same frozen player a warehouse it had never seen. The installed player reached one of four goals in a minute. The planner parked all four in **11.2 seconds**, with **36 walking moves and 18 pushes**. Its final Left arrow brought up the win message. [Watch the two players](benchmarks/crate-pushing/goal-check/two-warehouses.mp4) · [Four scorecards, game sources and original pictures](benchmarks/crate-pushing/goal-check/) · [Experiment record](https://github.com/lucronn/sdcp/issues/76)

I selected it on my Mac after all **596 pictures and controls** matched across the four published contest games. [Check the four games](benchmarks/crate-pushing/goal-check/public-games.json) · [Download the tested notebook](https://github.com/lucronn/sdcp/releases/download/warehouse-goals-player/sdcp-contest.ipynb)

## Pushing seven crates into place

My installed player got three of seven crates onto their goals in a minute. I gave the next player a way to plan its pushes from the board it could see. It won in **7.8 seconds**, with 26 steps and 12 pushes. A smaller window gave the same result. On a puzzle it had never seen, it parked **all four crates in 7.2 seconds**. The game checks for six occupied rows before declaring victory. Four crates had done all they could. I kept the previous player installed. [Watch both players](benchmarks/crate-pushing/pushing-crates.mp4) · [Scores and original pictures from all six games](benchmarks/crate-pushing/) · [Experiment record](https://github.com/lucronn/sdcp/issues/75)

## The rock that walked away

My miner tried to dig its own robot. Three color samples looked like rock for one frame. Checking the picture from 50 milliseconds earlier stopped the click. In a fresh two-minute game it asked for **21 digs instead of 23** and still finished **19 digs and one building**. The other board stayed at **20 digs and four buildings**. The robot gets to keep its job. So does the installed player. [Watch the side-by-side](benchmarks/cavebots/neighboring-rocks/free-rock/the-rock-that-walked-away.mp4) · [Original game pictures and scores](benchmarks/cavebots/neighboring-rocks/free-rock/) · [Experiment criteria](https://github.com/lucronn/sdcp/issues/74)

## The dig between two decisions

My Cavebots player asked for 46 digs in two games. Its recorder could prove 11 of them. Checking the picture that arrived 50 milliseconds before each decision brought that to **39 verified digs**. In a live repeat, all 599 pictures and moves matched. Each of the five digs the old recorder had counted showed up **0.2 seconds sooner** in the new one. The updated recorder is running on my Mac. [Watch the 14-second replay](benchmarks/cavebots/neighboring-rocks/between-two-decisions.mp4) · [See the stone counter, receipts and all 28 recovered digs](benchmarks/cavebots/neighboring-rocks/) · [Download the original games](https://github.com/lucronn/sdcp/releases/tag/cave-dig-history)

## Reading the same card picture once

In three card games, 419 of the 897 pictures sent to my agent were exact repeats. I taught it to read those once and still make a decision every turn. It made the same 897 moves and used **30% to 40% less CPU** to choose them. On a fresh shuffle it cleared all five pairs in **38.8 seconds**. The first score check missed two orange buses. I kept the original reading and the pictures that settled it. The faster notebook is now selected on my Mac. [Watch the 15-second replay](benchmarks/card-pairs/picture-reuse/reading-the-same-picture.mp4) · [Timings and five pairs](benchmarks/card-pairs/picture-reuse/) · [Download the notebook and original game](https://github.com/lucronn/sdcp/releases/tag/card-picture-reuse)

## Five pairs in a smaller window

I gave the old notebook and the challenger the same shuffle in a smaller window. The old one studied the deck chooser for a minute. The challenger picked a deck in **0.8 seconds** and cleared **all five pairs in 38.2 seconds**. I installed that notebook on my Mac. The first thumbnail check counted four, so I published the original pictures of all five. [Watch both players](benchmarks/card-pairs/deck-choice/playing/smaller-board/same-shuffle.mp4) · [See the five pairs](benchmarks/card-pairs/deck-choice/playing/smaller-board/five-pairs.jpg) · [Scorecards, original runs and installation](benchmarks/card-pairs/deck-choice/playing/smaller-board/)

## Getting the hand out of the way

My first player picked a deck, then stared at its own hand for a minute. I moved the pointer to the margin so it could see all ten cards. Then two matching buses fell through the next row. Waiting for the row to clear got it from **zero of five pairs to all five in 31.2 seconds**. On a fresh shuffle it found all five in **38.2 seconds**. [Watch the 15-second comparison](benchmarks/card-pairs/deck-choice/playing/clearing-the-hand.mp4) · [Every pair and the attempts that stopped early](benchmarks/card-pairs/deck-choice/playing/) · [Experiment record](https://github.com/lucronn/sdcp/issues/71)

## Learning when two cats are different

My first card player tried the same two cats **26 times**. The game turned them face down every time it had a chance to answer. I taught the player to remember a rejected pair, then checked whether the game would let it turn over another card. On the original board it went from **two of eight pairs to eight**. On a fresh shuffle it went from **six to eight**, with all 16 cards face up by **29.65 seconds**. [Watch both players on the same clock](benchmarks/card-pairs/rejections/same-two-cats.mp4) · [Scores, original pictures and every rejected guess](benchmarks/card-pairs/rejections/) · [Experiment record](https://github.com/lucronn/sdcp/issues/71)

## Six deck choices and no opening click

I gave the installed player and the card-memory repair one minute to pick any deck and find five pairs. Both answered all **299 turns**. Neither clicked. Every one of the **1,196 pictures** delivered to each player showed the same six choices. I kept the installed notebook. [Watch the minute in seven seconds](benchmarks/card-pairs/deck-choice/choosing-a-deck.mp4) · [Both scorecards and the original screen](benchmarks/card-pairs/deck-choice/) · [Test registered before play](https://github.com/lucronn/sdcp/issues/71#issuecomment-7904472344)

## Remembering a pineapple after the card turns over

At 3.4 seconds my player saw a pineapple. At 17.4 seconds it clicked that square again, while the card was still face down, and made a match. It found **all six fruit pairs in 23.45 seconds**. The old player spent the minute at the menu. On a second game the same trial matched **two of eight emoji pairs**. It spent the rest of the minute trying to convince the game that two different cats were identical. I kept the previous notebook installed. [Watch both games](benchmarks/card-pairs/remembering-a-card.mp4) · [Scorecards, original pictures and click records](benchmarks/card-pairs/) · [Follow the next test](https://github.com/lucronn/sdcp/issues/71)

## Winning 2048 with the same arrows, 6.8 seconds sooner

I gave two players the same board. They chose the same **1,114 arrows** and both won with **22,044 points**. One waited for each animation to finish. The other moved early 34 times when every possible new tile called for the same arrow. Its win message appeared at **9:48.15**, against **9:54.95**. I installed that version on my Mac after both players reproduced every recorded decision. [Watch the side-by-side](benchmarks/animated-number-merge/early-turns/full-board/full-board.mp4) · [Scores and original pictures](benchmarks/animated-number-merge/early-turns/full-board/) · [Download the tested notebook](https://github.com/lucronn/sdcp/releases/download/animated-2048-full-board/sdcp-contest.ipynb)

## The two moves that made 2,048

At **9:46.00**, the notebook pressed Left to join two 512 tiles. Six tenths of a second later it pressed Down, joining two 1,024s. The original game showed **2,048** in the bottom-left square and **22,044 points** at the top. The 11-second replay slows down those last two moves. [Watch the finish](benchmarks/animated-number-merge/early-turns/full-board/two-winning-moves.mp4) · [Three original board readings and the arrows](benchmarks/animated-number-merge/early-turns/full-board/winning-moves.json) · [Final screen](benchmarks/animated-number-merge/early-turns/full-board/early/finish.jpg)

## Nine more arrows in the same six minutes

I gave two 2048 players the same board and six minutes. They chose the same first **675 arrows**. The one that could move during an animation got through those arrows **four seconds sooner** and fit in nine more. It finished at **11,400 points**, up from **11,308**. I checked the pictures after all 22 early arrows. Every one produced a legal move. The trial qualified for a second board. [Watch the side-by-side](benchmarks/animated-number-merge/early-turns/nine-more-arrows.mp4) · [Scores, timings and original games](benchmarks/animated-number-merge/early-turns/#nine-more-arrows-in-the-same-six-minutes) · [Experiment record](https://github.com/lucronn/sdcp/issues/70)

## The grid repair is running on my Mac

On the same starting board, the old player lost track of the grid at **4,736 points**. The repair found it again twice and reached **11,308**. Both answered all 1,799 turns. I installed the repair on my Mac after it reproduced every live control. The early-arrow version has its own independent test to pass. [Three final screens and the selection criteria](benchmarks/animated-number-merge/early-turns/#nine-more-arrows-in-the-same-six-minutes) · [Selected notebook](benchmarks/animated-number-merge/early-turns/selection.json)

## Choosing the next arrow while the tiles are moving

At 35.0 seconds in a saved 2048 game, a new tile could land in six squares. Whether it was a 2 or a 4, the best next move was Right. The live player waited until 35.2 seconds to press it. I found **54 turns** across two games where the screen showed enough to choose **200 ms earlier**. All 54 matched the next arrow the player actually sent. [Watch the 13-second replay](benchmarks/animated-number-merge/early-turns/two-tenths.mp4) · [All 54 decisions and the frozen player](benchmarks/animated-number-merge/early-turns/) · [Live-test registration](https://github.com/lucronn/sdcp/issues/70#issuecomment-7902574172)

## 2048 on a second starting board

At **2:11**, both players saw the same board. The installed player waited. The repair pressed Left and went on to score **11,444 points**. The installed player finished at **4,020**. I kept the existing notebook because the control missed one scheduled turn. The repair answered all 1,799 and restored the grid six times. [Watch the 23-second comparison](benchmarks/animated-number-merge/second-board/second-board.mp4) · [Both scorecards and all four games](benchmarks/animated-number-merge/second-board/) · [Experiment record](https://github.com/lucronn/sdcp/issues/70)

## A move the new tile cannot change

After one slide, the game could put a 2 or a 4 in any of six empty squares. I checked all twelve boards. Every one called for Right. Across two recordings I found **121** cases where the planner could already give one answer, and all 121 matched the next live arrow. The calculation ran on saved games. [Three pictures of the move](benchmarks/animated-number-merge/second-board/animation/twelve-boards.jpg) · [Counts for both recordings](benchmarks/animated-number-merge/second-board/#when-the-new-tile-cannot-change-the-next-move)

## Keeping the 2048 board in view

My 2048 player stopped at **1,872 points** with five squares still empty. It had lost track of the grid during an animation. I let it check the last known grid against two fresh pictures. On the same six-minute starting board the trial reached **11,448 points** and a **1,024 tile**. Both players answered all 1,799 turns. On the exact pictures that had stopped the installed player, the repair found a legal move in 0.4 seconds. [Watch the 16-second comparison](benchmarks/animated-number-merge/grid-recovery.mp4) · [Both scorecards and original pictures](benchmarks/animated-number-merge/) · [Experiment record](https://github.com/lucronn/sdcp/issues/70)

## Reading an unchanged 2048 tile once

A separate trial reused a number only when the tile's dimensions and every pixel matched. It avoided 3,893 repeated reads and made the same decisions on all **1,799 turns**. On the first 300 turns the whole decision used **5.17% less CPU** on my Mac across eight alternating pairs. [Timing samples and implementation](benchmarks/animated-number-merge/#reading-unchanged-tiles) · [Registered test](https://github.com/lucronn/sdcp/issues/70#issuecomment-7901630303)

## Four finishes in the original 2048

In an earlier test, letting the player look further ahead took it from **one win in four games to four wins in four**. Those full games ran on Mac and Linux with animations disabled. I recovered the eight original final screens and checked the archived game records before adding them here. [Eight final screens](benchmarks/animated-number-merge/earlier-finishes.jpg) · [Scores and testing conditions](benchmarks/animated-number-merge/#earlier-games-with-transitions-disabled)

## Two ways around the same maze corner

With 29 charge left, my maze player went left. A trial went down to save two charge on the way to the exit. One went left then down, the other down then left. **0.8 seconds later they were looking at the same picture again.** Later choices mattered more. On the same ten-minute practice maze, the installed player peaked at **352 points** and the trial at **224**. Each answered all 2,999 turns. I kept the installed player. [Watch the 16-second comparison](benchmarks/maze-reserves/exit-budget-trials/two-maze-turns.mp4) · [Original pictures, scorecards and code](benchmarks/maze-reserves/exit-budget-trials/) · [Experiment record](https://github.com/lucronn/sdcp/issues/33)

## Finding a wall after a yellow mark cleared

A yellow mark briefly made one wall look like open floor. On three maze retries the trial recognized the wall after seeing it from two positions and raised its exit budget to 23 charge. I replayed all **2,999 turns**. Every control matched the installed player. [The covered square](benchmarks/maze-reserves/exit-budget-trials/wall-3824.jpg) · [The same square 0.8 seconds later](benchmarks/maze-reserves/exit-budget-trials/wall-3840.jpg) · [Replay evidence](benchmarks/maze-reserves/exit-budget-trials/wall-replay.json)

## Checking shields without making 17,513 image crops

In one flight, the player made 17,513 tiny crops to check whether white objects were shields. I changed it to read the same pixels directly. The shield check made **zero crops**, and both readers made the same choices on **898 recorded turns**. The whole current-picture decision, including opening the JPEG, used **6.5% less CPU on Mac** and **9.0% less on Linux**. I installed it on both machines after all 596 pictures and inputs matched in four games on each. [Watch the 12-second replay](benchmarks/flight-shield-centers/window-reads/checking-a-shield.mp4) · [Original pictures and timings](benchmarks/flight-shield-centers/window-reads/) · [Live response times](benchmarks/flight-shield-centers/window-reads/#live-round-trip-times) · [Experiment record](https://github.com/lucronn/sdcp/issues/69)

## Steering from the center of the ship on two fresh courses

Measuring the ship's center cut its position error by two-thirds. I then let it steer. On two fresh Mac courses the trial earned **$3,260** against **$3,320** (-1.8%) and finished with **7 ships** against **9**. Both players answered all 1,796 turns between them. I kept the installed player. [Watch the 16-second replay](benchmarks/flight-shield-centers/platform-turn/games/navigation.mp4) · [Scorecards and original game pictures](benchmarks/flight-shield-centers/platform-turn/games/) · [Registered comparison](https://github.com/lucronn/sdcp/issues/68#issuecomment-7898720233)

## Finding the center of the ship on Mac and Linux

The brightest part of the ship landed three pixels apart on Mac and Linux. That was enough to change which way the player turned. I tried measuring the middle of the bright patch instead. On a separate flight, average error fell from **1.38 to 0.46 pixels on Mac** and **1.37 to 0.46 on Linux**. I checked 736 frames against the full-size pictures. Both readers found the ship equally often. I then tested the steering change on two fresh courses. [Watch the 12-second comparison](benchmarks/flight-shield-centers/platform-turn/ship-center.mp4) · [Pictures, measurements and code](benchmarks/flight-shield-centers/platform-turn/) · [Both game scorecards](#steering-from-the-center-of-the-ship-on-two-fresh-courses)

## Repeating the shield test on Linux

On the same two seeds, the trial earned **$3,350** on Debian Linux and the installed player earned **$3,530**. They finished with **6** and **5** ships respectively. The public gateway recorded 1,796 of 1,796 expected turns. The Linux comparison missed the release conditions. The installed player stays in place. [Original Mac example and replay](#keeping-sight-of-a-shield-through-a-passing-streak) · [Linux results and original pictures](benchmarks/flight-shield-centers/#repeating-the-shield-test-on-linux) · [Experiment record](https://github.com/lucronn/sdcp/issues/67)

## Trying the shield change on four more flights

The first two Mac seeds gave the shield change a $130 lead. Across four new seeds, the trial earned **$6,760** against **$6,860** (-1.5%) and finished with **12 ships** against **10**. It earned more on 1 of the four seeds, tied on 1 and earned less on 2. [Watch the four comparisons in 28 seconds](benchmarks/flight-shield-centers/confirmation/four-flights.mp4) · [All eight games and original pictures](benchmarks/flight-shield-centers/confirmation/) · [Registered test](https://github.com/lucronn/sdcp/issues/67#issuecomment-7898449830)

## Three pixels changed the first turn

At 3.4 seconds, the same player turned right on Mac and continued down on Linux. Both saw the ship in the same place. What differed was the previous reading of its bright hull. Moving that reading by three pixels reproduced both decisions. On a separate Mac flight, measuring the whole bright patch cut average position error from **1.38 to 0.46 pixels** across **371 pictures**. [Six original ship crops and both decisions](benchmarks/flight-shield-centers/platform-turn/) · [Position measurements](benchmarks/flight-shield-centers/platform-turn/mac-localization.json) · [Experiment record](https://github.com/lucronn/sdcp/issues/68)

## Keeping sight of a shield through a passing streak

A green streak crossed beside a shield. The installed player turned away. I changed it to check the four white pixels still on screen. Across two fresh 90-second flights, the trial earned **$3,420** against **$3,290** and finished with **7 ships** against **4**. The trial passed the Mac comparison and advanced to a Linux repeat. [Watch the 16-second replay](benchmarks/flight-shield-centers/shield-recheck.mp4) · [Both flights and original pictures](benchmarks/flight-shield-centers/) · [Experiment record](https://github.com/lucronn/sdcp/issues/67)

## Reaching 352 maze points 108 seconds sooner

After three attempts, I let the maze player reuse its best chase setting and try a different route through the batteries. It reached **352 points at 7:56.2** on its fourth attempt. The installed player took five attempts and reached 352 at **9:44.4**. Neither beat that score in ten minutes, so I kept the installed player. [Watch the 18-second comparison](benchmarks/maze-reserves/april-17-installed/retry-order/retry-comparison.mp4) · [Attempts, original pictures and scorecards](benchmarks/maze-reserves/april-17-installed/retry-order/) · [Score investigation](https://github.com/lucronn/sdcp/issues/33)

## Trading one food for more charge on floor eight

On floor eight, the new route took **8.8 seconds** instead of **18.4** and saved nine charge. By floor fifteen that advantage was gone. Both players reached floor sixteen with two charge left. The trial had 20 food and scored **320**. The installed player had 22 and scored **352**. Both answered all 2,999 turns in ten minutes. I kept the installed player. [Watch the 18-second comparison](benchmarks/maze-reserves/april-17-installed/room-tradeoff/retry-routes.mp4) · [Original pictures, scorecards and test](benchmarks/maze-reserves/april-17-installed/room-tradeoff/) · [Score investigation](https://github.com/lucronn/sdcp/issues/33)

## One charge short on the April maze

I gave the installed contest notebook ten minutes on the April 17 maze. It matched the archived player on all **2,999 pictures and moves** and tied its **352-point** high. On floor 16 it had two moves of charge left. The nearest battery was three steps away. An earlier choice is worth testing. On the same floor 8 board, one route gained a charge and one food. The other spent eight charge for two food. [Watch the 17-second score replay](benchmarks/maze-reserves/april-17-installed/score-replay.mp4) · [Six attempts and both routes](benchmarks/maze-reserves/april-17-installed/) · [Open score investigation](https://github.com/lucronn/sdcp/issues/33)

## Moving a 141 ms pause out of the maze turn

In the previous Linux game, Python spent **141.3 ms** collecting objects while the player was supposed to make a move. The organizer accepted the right arrow but skipped the next picture. I moved one full collection to startup. On the same picture the reply fell from **164.85 ms to 14.25 ms** and the next picture arrived. The Linux repeat took **15.98 ms** on the same picture and answered **596/596** turns. I installed the updated player on Mac and Linux. [Watch the 11-second timing replay](benchmarks/flood-input-recovery/startup/maze-reply.mp4) · [Turn timing and all four games](benchmarks/flood-input-recovery/startup/) · [Experiment record](https://github.com/lucronn/sdcp/issues/66)

## Recovering when Flood misses a click

I deliberately interrupted the third click on two new *Flood* boards. The old player made two moves and waited. The updated player retried on the next picture, **0.2 seconds of game time later**, and finished in **12 moves** on the small board and **15** on the larger one. I held the update after it answered 595 of 596 turns in a separate Linux practice run. [Watch the 13-second side-by-side](benchmarks/flood-input-recovery/refused-click.mp4) · [Both boards and the missed turn](benchmarks/flood-input-recovery/) · [Open experiment](https://github.com/lucronn/sdcp/issues/66)

## Solving a new Flip board in 15 clicks

The previous contestant waited on the opening picture. The updated player reads the small diagram on each tile to predict which squares a click will flip. On a new random *Flip* board, it lit all 25 squares in **15 physical clicks**. It predicted the effect of 12 tiles it had never clicked on that board. **All 12 predictions matched** the next board. I installed the puzzle reader on Mac and Linux after it answered all 596 public practice turns on each and matched all four previous game outcomes. [Watch the 15-second replay](benchmarks/pictured-toggle-puzzle/tile-diagrams/finish/current-player/fresh-flip.mp4) · [Pictures, predictions and practice results](benchmarks/pictured-toggle-puzzle/tile-diagrams/finish/current-player/) · [Experiment record](https://github.com/lucronn/sdcp/issues/37)

## Letting go of old maze rooms

The maze player predicts where it can catch a moving flower. It keeps forecasts for the eight most recent rooms. In an 18-room replay, the old code held on to all 10 discarded forecasts until Python could clean them up. The fix released all 10 immediately. With Python’s cyclic garbage collector paused for measurement, the forecast code held **43% less memory on Mac and 46% less on Linux**. The player chose the same **4,000 moves** across two recorded games. I installed the change on Mac and Linux after both returned all 596 public-game replies and matched all four game outcomes. [Watch the 14-second maze replay](benchmarks/decision-timing/maze-room-lifetime/room-memory.mp4) · [Memory, CPU and four-game results](benchmarks/decision-timing/maze-room-lifetime/) · [Experiment record](https://github.com/lucronn/sdcp/issues/22)

## Clearing 44 cactus groups on the same course

The installed player waited to see the landing before jumping again. From three pictures of the descent, the new player queued its next jump **0.2 seconds earlier**. On Mac and Linux it cleared **44 cactus groups instead of 29**. On a second course it cleared **50 groups instead of 32** and was still running at the one-minute limit. I installed the new notebook on Mac and Linux after it passed the four public practice games on both. [Watch the 18-second side-by-side](benchmarks/dinosaur-runner/earlier-jump.mp4) · [See the jumps and the test results](benchmarks/dinosaur-runner/) · [Test record](https://github.com/lucronn/sdcp/issues/65)

## Clearing the first 21 cactus groups in Dinosaur

I gave the contest notebook a browser game and the Space key to jump. On Mac and Linux it cleared **21 cactus groups in 30 seconds** and was still running at distance **273**. A copy that pressed start and then waited hit the first cactus at **5.95 seconds**, distance **45**. Both answered all 149 turns. These are distances read from the game screen in local practice. [Watch the 11-second comparison](benchmarks/dinosaur-runner/runner.mp4) · [Runs and original game pictures](benchmarks/dinosaur-runner/) · [Earlier Chrome prototype](benchmarks/dinosaur-runner/chromium-prototype.mp4)

## Building moves for 120 of 1,800 maze cells

I changed the maze player to work out legal moves the first time it needs a cell. Across 128 recorded pictures it prepared moves for **120 cells**, down from **1,800**, and chose the same controls every time. Memory for this calculation fell **36% on Mac** and **38% on Linux**. I kept the installed player. The target was 50% on both machines, and the Mac also spent longer on garbage collection during live play. [Watch the 11-second maze replay](benchmarks/decision-timing/decision-thread-gc/maze-passages/movement-queries.mp4) · [Timings, game results and release criteria](benchmarks/decision-timing/decision-thread-gc/maze-passages/)

## Where 59 milliseconds went on one maze move

The Linux player took **71.7 ms** to choose a right arrow. Python spent **59.3 ms** of that time collecting objects. The next scheduled picture still arrived. On Mac, collection took **0.05 ms** at the same point in the game. I added a practice option that measures this on every move. The earlier Linux run missed the next turn, but its clock can’t tell us how much of that delay was collection. [Original clocks, runs and reproduction steps](benchmarks/decision-timing/decision-thread-gc/)

![Every maze decision on Mac and Linux, with garbage collection time shown in orange](benchmarks/decision-timing/decision-thread-gc/maze-collections.png)

## Two fresh tile puzzles in 26 clicks

On the same two fresh boards, reading each tile’s printed diagram took **26 clicks**. Learning by clicking took **65**. The game’s own move counter agreed, and all **39** first-use predictions across four boards matched what appeared on screen. The new player answered every contest practice turn on both hosts. I kept the release in place because the installed player missed one turn in the Linux comparison. [Watch both players on the same board](benchmarks/pictured-toggle-puzzle/tile-diagrams/finish/same-board.mp4) · [Games, counters and contest checks](benchmarks/pictured-toggle-puzzle/tile-diagrams/finish/)

## Forty game minutes on Linux

One notebook played all four public contest games for ten minutes each on a Debian ARM64 VM. The organizer drew **48,000 frames** and accepted **all 11,996 scheduled replies** in **44m 19s**. The player sent controls 5,622 times and deliberately skipped 6,374 turns. No game restarted or hit its time limit. The public kit returned no raw scores. [Per-game times and original results](benchmarks/submission-output/public-roster/owned-reader/arm-linux/#full-schedule) · [Contest gateway issue](https://github.com/lucronn/sdcp/issues/49)

## Four short games, three minutes saved on Linux

The same notebook played four 30-second games in **3m 20s on a dedicated ARM Linux VM**, down from **6m 19s on the shared x86 VPS desktop**. Cavebots went from 89 wall seconds to 32. Both hosts delivered all 596 scheduled replies and the same number of controls and skips in every game. The two hosts use different processors and software renderers. [Times, setup and original organizer files](benchmarks/submission-output/public-roster/owned-reader/arm-linux/)

![Wall seconds for each 30-second game on the x86 VPS desktop and ARM Linux VM](benchmarks/submission-output/public-roster/owned-reader/arm-linux/roster-times.png)

## Four games through the stock contest gateway

The selected notebook played **all 40 game minutes on Mac**. The organizer applied **11,995 of 11,996 scheduled replies** in 41m 29s. On Linux it applied all 596 replies across four 30-second games, and both notebook save layouts worked. Neither run recorded a refused or dropped control. The public kit returned no raw scores. [Original game files, per-game counts and both saves](benchmarks/submission-output/public-roster/owned-reader/) · [Full-length Linux test](https://github.com/lucronn/sdcp/issues/49)

## Same racing moves, less CPU

I installed a faster racing player on Mac and the Linux VM. Across 449 recorded decisions, it used **12.5% less CPU on Mac and 35.0% less on Linux**. All four fresh races scored 261. The Linux live reply took about one millisecond longer in this run, even though the player used less CPU. Both versions made the same moves across the four public games. [Timings, race pictures and the installed notebook](benchmarks/racing-health/color-planes/owned/)

## Faster masks, slower player

The racer’s new color reader cut Mac decision CPU by **14%** and increased Linux decision CPU by **20%**. Both players made the same moves and tied both fresh races. On Linux, giving each mask its own buffer reversed the slowdown in five follow-up replays. I kept the installed notebook while I test that fix on a different race. [Four races, both timers and the one-buffer experiment](benchmarks/racing-health/color-planes/)

## Which obstacle changed the right turn?

At 16.2 seconds in Off Line, hiding the sparks on my car changed nothing. Hiding one orange square just ahead moved the next right turn **0.15 seconds earlier**. Across the recorded race, 1,319 filtered pixels changed zero steering requests. The fresh Mac races tied **527–527**. On Linux the trial got one extra update, and both drivers made the same moves on all 448 matched pictures. I kept the installed player. [See the exact picture and replay the comparison](benchmarks/racing-health/orange-motion/)

## One racing refill counted fourteen times

My racer counted one blue square as fourteen refills. Counting it once raised the 90-second Off Line score from **519 to 529 on Mac** and **526 to 529 on Linux**. Across eight other courses it took 19 fewer hits, collected eight fewer refills and scored 20 fewer points. I kept the installed player. [Watch both drivers](https://github.com/lucronn/sdcp/raw/refs/heads/main/benchmarks/racing-health/next-refill/refill-race.mp4) · [Pictures and four original races](benchmarks/racing-health/next-refill/)

## One fewer keypress in falling blocks

On the same picture, the installed player pressed Right twice and overshot. Waiting once landed the third piece **2.35 seconds sooner**, with **zero gaps underneath instead of three**. Three minutes later both players had cleared **10 rows**. On the second board the trial cleared **9** to the installed player’s **10**. I kept the installed player. [Watch the recorded moves](https://github.com/lucronn/sdcp/raw/refs/heads/main/benchmarks/falling-blocks/placement/last-column/overshoot.mp4) · [Four games and replay check](benchmarks/falling-blocks/placement/last-column/)

## Reading a car through an orange collision

My racer read 19% health while orange particles covered the car. The visible dark bar gave the same 62% reading during and after the collision. On 152 test pictures that cut average error from **37 to 20 percentage points**. In the actual game the new player changed 44 requests on Mac and 47 on Linux. Both races tied, **441–441** and **439–439**. I kept the installed player. [Collision pictures, races and reproducible test](benchmarks/racing-health/visible-cap/)

## Ten fewer copies of the same maze pictures

My practice runner kept all 60 opening frames using 50 JPEG files. On Mac and the Linux VPS that saved **18.48%** of the maze recording, short of my 20% target. Every picture and move matched across the paired maze and racing games. On temporary copies of 194 older recordings, the same option saved **390.6 MiB** and all 10,927 frames read back correctly. [The eight games, storage measurements and recorder](benchmarks/decision-timing/opening-frame-storage/)

## Picking the falling piece out of a crowded board

My falling-block player spent 21.6 seconds watching a cyan bar drift down. Four yellow squares had landed, the next four were moving, and my reader counted all eight as possible moving cells. Comparing two pictures let it request a rotation in **0.2 seconds**. The bar visibly turned **0.45 seconds** after the wait began. The updated player cleared **10 rows** on that Mac board, up from **6** for the double-tap prototype. The installed player also cleared **10**. [Watch the 14-second side-by-side](https://github.com/lucronn/sdcp/raw/refs/heads/main/benchmarks/falling-blocks/placement/double-descent/reacquire/recovery.mp4) · [Pictures and first input](benchmarks/falling-blocks/placement/double-descent/reacquire/)

The independent VPS board finished **7 rows for the recovery and 7 for the installed player**. I kept the installed notebook on both hosts. I also added a practice seed option after finding that changing the calendar date had repeated the same board. [All three players and both boards](benchmarks/falling-blocks/placement/double-descent/) · [Reproducible practice seeds](benchmarks/falling-blocks/placement/double-descent/practice-seeds/)

## Breakout answers in 7 milliseconds on the VPS

I cut the median time from the game's request to the player's reply from **25.3 to 7.2 ms on Linux** and **16.4 to 4.4 ms on Mac**. I changed how the player finds edges around the ball and paddle. All 596 pictures and all five mouse moves matched the previous game on each machine. The ball came back at 20.6 seconds and the board cleared at 26.8. [Timing chart, original games and replay method](benchmarks/unfamiliar-paddle/edge-latency/)

The faster notebook is now installed on both machines. It matched all four public games on each host. Another live Breakout game through each default link took a median 4.6 ms per reply on Mac and 9.2 ms on Linux. [Release tests](benchmarks/unfamiliar-paddle/edge-latency/qualification.json) · [Repeat games](benchmarks/unfamiliar-paddle/edge-latency/selection.json)

## A mouse-controlled paddle clears Breakout

I gave both players the same Breakout board and told them the paddle follows the mouse. The installed notebook stayed still and lost a life. On both Mac and Linux, the new player got the paddle in place **6.35 seconds before the ball arrived** and cleared the board at **26.8 seconds**. Both players answered all 149 turns on each host. [Watch the paddle move](benchmarks/unfamiliar-paddle/pointer/positioning.mp4) · [Original pictures, moves and test](benchmarks/unfamiliar-paddle/pointer/)

I cut eight mouse moves to **five** by skipping commands the game had already acknowledged. All 596 Breakout pictures stayed identical on each host. The five-move notebook is now the default on my Mac and the VPS. It also matched every control and decision picture in the four public contest games. [Five-move comparison and selection](benchmarks/unfamiliar-paddle/pointer/acknowledged/)

## Less CPU for the same first maze move

I compared the released maze player with its predecessor in eight fresh practice games. On the VPS the CPU it spent reaching the first arrow fell from **291 to 164 ms** in July and **292 to 178 ms** in September. Both still moved at 3.2 game seconds. All 1,192 decisions arrived on Mac and Linux. With the planner held fixed, the board filter produced the same pixels as a full resize on all 45 checks per host. [Side-by-side timings, original pictures and filter control](benchmarks/maze-startup-strip/selected-release/)

## New maze player selected on Mac and VPS

My maze notebook `4c721ba6` went live on both machines. It won **4,872 to 4,134** on June 19 and tied **1,260 to 1,260** on December 11. On the reserved December 21 board, both players scored **1,421** and matched every picture and move. Across the three comparisons all **17,994 scheduled turns** arrived. Both installations then rebuilt the selected notebook and answered all 29 turns in a fresh practice game. Both Kaggle save layouts passed. [Final board and installation receipts](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/food-value/#final-board-on-december-21)

## One win and one tie on independent maze boards

My maze player scored **4,872 to 4,134** on June 19 and tied **1,260 to 1,260** on December 11. Both players took every one of their 11,996 scheduled turns. On June’s floor 53 the challenger went down, picked up food and eventually reached floor 58. On December the two players made the same move on all 2,999 pictures. [Score histories, original screens and the registered comparison](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/food-value/#one-win-and-one-tie-on-independent-boards)

My Mac now replays the first 60 verified moves from these archives in **0.62 and 0.53 seconds**, down from **1.12 and 1.00 seconds**. The full replays reproduced all 11,996 moves. The earlier challenger also reproduced the June 19 winning route. [Timing samples, original images and full-game receipts](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/food-value/opening-storage.md)

## One notebook matched both live maze targets

My new notebook scored **6,402 on April 11** and **1,911 on June 8**. It kept April’s gain and recovered the 1,449 points the previous trial lost in June. The rule compares what one flower and one more floor are worth at low charge. All 5,998 live pictures and controls matched the stronger earlier run on each date. Before those games it matched 23,992 recorded controls across eight exposed boards. [Score screens, recordings and the two newly drawn boards](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/food-value/)

## Two fresh boards split the maze result

My challenger scored **6,402 to 5,551** on April 11, then **462 to 1,911** on June 8. Every one of the **11,996 scheduled moves** arrived. At April's first different move, the challenger turned down, picked up food and survived five more floors. On June it took the stairs for a ten-point gain on its first life. The installed player earned its winning score four lives later. I kept the installed notebook. [Both original junctions, score histories and recordings](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/fresh-boards/)

I also cut the replay opening from **60 screenshots to 16**. On the Mac, the challenger's first 60 moves took **70 ms instead of 215 ms** on April and **72 ms instead of 245 ms** on June. Both notebooks reproduced every recorded move on Mac and Linux. Skipping the stair override reproduced the entire installed June run. It left the challenger's better April move intact. [Opening timings, two-host replays and the exact fork](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/fresh-boards/#replaying-the-games-with-fewer-pictures)

I tested a one-line change that kept the planner’s move below eight charge. It recovered all 2,999 moves on the 1,911-point June recording, but it also changed three established routes. April 24 and June 8 needed opposite choices at six charge. That cutoff stopped before live qualification. [Eight recorded targets and the first different moves](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/low-charge/)

## 4,351 bytes restored three maze replays

My player matched its earlier scores of **4,266**, **3,692** and **9,828** on three more boards, down to the screen and move on all **8,997 turns**. The old recordings each stopped replaying when a board reading went missing. I recovered 123 readings from the matching screens in the new games. Three patches totaling 4,351 bytes let the notebook replay every move from the old records and opening pictures. All six known-board checks have passed. [Score screens, patches and recordings](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/remaining-known/) · [Two fresh boards and their registered play order](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/fresh-boards/)

## Four games, 2,384 scheduled moves

The repaired maze notebook answered every turn across **16 starter-game runs on Mac and Linux**. In Cavebots, both purchases appeared on screen as six stone leaving the inventory. In the maze, a repeated picture used a median **0.07 ms of decision CPU on Mac and 0.12 ms on Linux**. Changed pictures took 5.02 ms and 8.74 ms. Both native builds also passed the same **373 distinct tests**, including three flower-route checks from the older Linux suite. [Four original Linux screens, scores, timings and test receipts](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/four-games/)

## One maze notebook kept all three known-board scores

The repaired player finished at **352**, **10,320** and **1,632** on April 17, April 24 and September 16. It answered all **8,997 scheduled moves**. I rebuilt the notebook and reproduced every decision offline using 60 opening pictures per game, then the saved board and counter readings. That took **74.95 MB of JPEG input**, compared with 4.16 GB in the live games. On September 16 the replay stopped at move 483 when I withheld the partial readings. [Three original score pictures and live results](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/) · [Reproduce the replay measurements](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/replay_measurement.py)

## The April 17 detour recovered 52 points

My earlier maze player took the stairs and scored 300. The new one turned right, picked up food two seconds later and finished at **352**. It matched the installed player's screen and move on every one of the **2,999 turns**. On 2,252 matching changed pictures, its median reply took **7.22 ms**, compared with **8.46 ms** for the installed notebook. [See the two moves and all six lives](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/three-move-detour/)

## The other April maze kept the installed player in place

The trial gained 290 points on April 24 and 128 on September 16, then lost **300 to 352** on April 17. All six games answered **17,994 of 17,994** scheduled turns. I replayed the installed run with the challenger’s adjacent-stair override bypassed. It reproduced all 2,999 moves. The frozen version first disagreed on move 467. The fresh boards are still reserved. [Six games, the three stair choices and the replay test](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/qualification/)

## 685 bytes recovered a full ten-minute replay

My April maze replay used to stop after 679 moves when the screen reader lost sight of the player. Keeping the partial board cost 685 bytes. The frozen player now reproduces **all 2,999 decisions**. Both live games scored 10,320 and saved the same 161 JPEGs. In an offline copy I changed the expected move to “left.” The player waited, and the verifier caught it. [Two games, original pictures and replay code](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/qualification/partial-readings/)

## Two maze wins across four full practice games

My frozen contest player reached **10,320 on April 24** and **1,632 on September 16**, up from 10,030 and 1,504 for the installed version. It took the stairs on September’s floor 10 and did worse on its first life. Later it reached floor 32 with four extra food. The two notebooks answered all **11,996 scheduled turns** across the four games. [Original junction, score curves and four organizer archives](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/qualification/)

## The same player keeps three maze highs

On November 11 my maze player chased a flower and kept one extra food through floor 52. On July 23 it left the flower, took a battery and reached floor 54. The same notebook scored **3,692 in November**, **4,266 in July** and **9,828 on June 15**. July gained 689 points over the installed player. All **8,997** full-game turns arrived. On 2,327 matching changed screens in November, the median reply took 8.2 ms, compared with 10.5 ms for the installed notebook on the same Mac. The four-game checks on Mac and Linux also delivered all **2,384** scheduled turns. [Original pictures, scores and timings](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue/)

## From floor 13 to floor 52 on the first life

I gave the maze player a way to keep its last route to the stairs when a flower looked out of reach. Two versions scored **3,640** on November 11, up from **744** for their experimental parent. Both answered **2,999 of 2,999** turns. The installed player still wins by one food pickup on floor 52, **3,692 to 3,640**. The two trials took different early turns, then produced **1,224 identical pictures and moves** before their first lives ended. [Score curves, original games and comparison](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/)

## Seven steps to the battery, eighteen to the exit

I tested a maze player that turns back after three moves without food. On the November board it collected the battery, then ran out **2.4 seconds later** than its predecessor. Both first lives scored **234** on floor 13. The refill left eight charge for an eighteen-step walk to the stairs. The game delivered **899 of 899 turns**. An earlier choice had nine charge for seven steps to the exit. [Original pictures, controls and comparison](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/late-return/)

## See the two pictures around a missed turn

The practice recorder can now keep the pictures immediately before and after a late reply. I deliberately delayed one Linux maze reply. Three turns went by. The recorder saved the two delivered pictures in **888,756 bytes**, and both matched independent captures. With the selected notebook, eight short Mac and Linux games delivered **232 of 232 turns**. Recording used zero extra JPEG bytes in those games. [See the pictures, code and original runs](benchmarks/decision-timing/decision-grid/gap-pictures/)

## One nutrient decided the second maze comparison

Both players reached floor 84 and answered all **2,999 turns** on June 15. The installed player had 117 nutrients and scored **9,828**. The candidate had 116 and scored **9,744**. On November 11 the installed player also won, **3,692 to 744**. The installed notebook stays selected. [Score curves and four original games](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/) · [First differing moves](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/fork-charge.json)

Would always taking a nearby battery fix the November loss? In twelve recorded games, four other distinct moves away from a nearby battery picked up food within three arrows and reached the next floor. The November player picked up nothing in those three arrows. It still had nine charge with a battery seven steps away. [The five decisions and what followed](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/independent/#would-going-straight-to-the-battery-fix-it)

## More RAM stalled the live desktop

The 1.5 GiB Cavebots worker reached **4:26 of 10:00** and applied 1,297 of 2,999 scheduled decisions. The browser restarted once. I stopped the 2.5 GiB trial when the live desktop stopped answering. It answered in **38 ms** after the worker stopped. Both save files survived the interruption. The full four-game VPS run remains open. [Original run, interrupted attempt and recovery](benchmarks/submission-output/public-roster/render-time/cave-worker/software-reads/guest-ram/)

## Less CPU for the same 128 maze moves

The board reader now resizes only the strips affected by a change in the source pixels. The maze player reproduced **128 of 128 moves** with **38% less CPU on Linux** and **28% less on Mac** in paired replays. On the turn that previously missed a deadline, just 471 of 14,400 strips needed work. [Watch the 26-second replay](https://github.com/lucronn/sdcp/releases/download/maze-reader-replay/maze-reader.mp4) · [See the pictures and measurements](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/)

In a full April practice game it kept the **10,320** score and reproduced all **2,999 pictures and moves**. On changed pictures, median round-trip time went from **9.33 to 7.76 ms**. On exact repeats it went from **2.18 to 2.40 ms**. The four-game circuits on Mac and Linux delivered every one of **2,384** scheduled decisions. [April game and timings](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/april.json) · [All four circuits](benchmarks/maze-bank-stairs/nearby-flower/exact-reader/circuits.json)

## One more step recovered 220 points

The maze player stayed for a nearby flower and took the stairs **1.6 seconds later** with seven extra units of charge. Its October practice score went from **1,980 to 2,200**. On April it kept its **10,320** high, matching all **2,999** pictures and moves from the earlier winner. On Linux it answered **596/596** turns across four games in the ordinary run and **595/596** with profiling. Both maze boards have informed development. The installed contestant stays in place for now. [Two full games and the Linux timings](benchmarks/maze-bank-stairs/nearby-flower/) · [Qualification issue](https://github.com/lucronn/sdcp/issues/35)

## A flower on the first unseen maze

The April winner scored **1,980** against the installed player's **2,200** on a new October board. After 1,343 matching decisions it took the stairs. The installed player stayed for a flower and reached the next floor with seven more charge. On a new February board they tied at **3,905** with every picture and move identical. The candidate answered all **2,384 turns** in its four Mac and Linux circuits. I kept the installed player. [The picture and both comparisons](benchmarks/maze-bank-stairs/qualification/) · [The revised move on three boards](benchmarks/maze-bank-stairs/nearby-flower/)

## One second left for floor 86

The maze player scored **10,320** on the April practice board, up from **10,115**. Both routes reached floor 71 with the same pictures and moves. Taking the stairs cost a flower in that room and bought enough time to reach floor 86 at **9:59**. The game lasted ten minutes. [Score pictures, controls and the full comparison](benchmarks/maze-bank-stairs/) · [April maze issue](https://github.com/lucronn/sdcp/issues/33)

## Taking the stairs bought four moves

The maze player entered floor 54 with six charge instead of two. The nearest battery was ten steps away. Both runs ended at 4,266 points. The new player answered all 2,999 turns. [See the shared picture and both routes](benchmarks/maze-bank-stairs/) · [Maze issue](https://github.com/lucronn/sdcp/issues/35)

## The maze observer reads an identical picture once

The maze supplied 149 pictures in 30 seconds. Twenty-four repeated the preceding picture exactly. Reusing the visual reading cut the observer’s CPU time by **13.4% on Mac and 13.8% on the VPS**. Every counter, board cell and receipt-based terrain correction matched. [Implementation and paired measurements](benchmarks/maze-flower-on-battery-route/current-notebook/route-only/late-reply/request-pairs/repeated-pictures/)

I also caught two turns where the player saw the same picture and chose the same left arrow. Preparing one request took **0.69 ms**. The other took **1,454 ms**. Fresh diagnostics delivered all **2,098 scheduled turns** and saved complete requests for replay. The original stall remains unexplained. [Picture and timings](benchmarks/maze-flower-on-battery-route/current-notebook/route-only/late-reply/request-pairs/same-picture.png) · [Captured requests](benchmarks/maze-flower-on-battery-route/current-notebook/route-only/late-reply/request-pairs/)

## Five more maze floors, four missed turns

At 5:53 on the July practice board, both players had seven charge left. The selected player went left and ran out. The corrected player went down, found three refills and reached floor 54. Its score rose from **3,577 to 4,266**. [See the turn and both scores](benchmarks/maze-flower-on-battery-route/current-notebook/route-only/maze-comparison.png)

I kept the selected notebook. The correction answered **2,995 of 2,999** turns in ten minutes. At 9:58 one reply took 786 ms and four turns went by. The first build answered all 2,999 turns, but a missing image reader caused 2,998 errors and the score stayed at zero. [Scores and original games](benchmarks/maze-flower-on-battery-route/current-notebook/route-only/) · [First build and opening replay](benchmarks/maze-flower-on-battery-route/current-notebook/) · [Maze issue](https://github.com/lucronn/sdcp/issues/35)

I timed a separate game. Its slowest reply took 1.58 seconds. Preparing the request took 1.45 seconds. The player chose its move in 1.49 milliseconds. [Clocks, pictures and the repeat’s 4,320-point score](benchmarks/maze-flower-on-battery-route/current-notebook/route-only/late-reply/)

The ordinary test suite now catches the missing reader before a game starts. I rebuilt the selected, broken and corrected notebooks on both machines. Only the broken notebook failed. [Six test runs and the exact import error](benchmarks/maze-flower-on-battery-route/current-notebook/route-only/package-check/)

## The race runs 300 frames before the player sees the starting screen

I timed the race from starting the practice command to the game confirming the first Space press. Overlapping two startup steps cut the median from 17.63 to 17.01 seconds on Mac and 19.76 to 19.27 on the VPS. All 16 races scored 32 points and answered every turn. I kept the existing launcher because the change missed the 10% target. [See the paired starts](benchmarks/decision-timing/ordinary-practice/race-opening/practice-start/paired-launches.png)

In a separate race on each machine, the organizer ran 300 frames before it gave the player its first picture. That took 14.98 seconds on Mac and 15.12 on the VPS. [Frame counts, code and original games](benchmarks/decision-timing/ordinary-practice/race-opening/practice-start/)

## The first racing reply on the VPS went from 71 ms to 18 ms

I timed how long the player took to press Space on the same racing title screen. Preparing its image readers before play cut the median first reply from 71 to 18 ms on the VPS. Every six-second race scored 32 points. The trial also answered all 596 turns in the four public games on each host. [See the two pairs of VPS races](benchmarks/decision-timing/ordinary-practice/race-opening/paired-starts.png) · [Scores and original game records](benchmarks/decision-timing/ordinary-practice/race-opening/)

The VPS trial also answered all 299 turns in a separate minute of Cavebots, reaching 895 of 895 across the two runs. I kept the existing contest notebook. Adding startup time to the first reply gave 6.59 s for the selected notebook and 11.68 s for the trial. Most of the difference came before the notebook wrote the contestant code to disk. [Turn counts](benchmarks/decision-timing/ordinary-practice/race-opening/delivery.json) · [Startup measurements and selection rule](benchmarks/decision-timing/ordinary-practice/race-opening/#from-the-first-picture-to-the-first-reply) · [Timing investigation](https://github.com/lucronn/sdcp/issues/22)

## Same 5,998 moves, less time choosing a landing

I stopped the falling-block player from scoring the same landings again while a piece drops through empty space. It made all 5,998 recorded moves on two ten-minute boards. The whole decision took 21% and 27% less time on Mac and 10.5% and 19.6% less on the VPS. Both notebooks then cleared ten rows on a fresh three-minute board and answered all 899 turns. [See the board and timing records](benchmarks/falling-blocks/placement/rotation/placement-cost/)

I kept the existing contest notebook. The candidate repeated all 596 Mac moves in the four public games. On the VPS its paired repeats finished 166 to 169 in the race and $550 to $590 in flight. [Both notebooks' scores and the selection](benchmarks/falling-blocks/placement/rotation/placement-cost/qualification.json) · [Experiment on GitHub](https://github.com/lucronn/sdcp/issues/51)

## Four rendering threads were faster in Cavebots

I ran the same 30 seconds of Cavebots four times on the VPS. The default four rendering threads took 57.1 and 69.3 seconds. With two threads, the runs took 74.2 and 74.2 seconds. Chromium's thread names confirmed the switch. I kept the default. The ten-minute VPS target is still open. [See the four stock runs](benchmarks/submission-output/public-roster/render-time/cave-worker/raster-threads/) · [Full roster issue](https://github.com/lucronn/sdcp/issues/49)

## Waiting one turn cleared more rows

I had the falling-block player wait for a block to turn before asking it to turn again. On the same two boards, row clears went from 17 to 32 and from 16 to 34. The earlier player lost both games at 8:16. The revised player was still placing pieces at ten minutes. The replay slows down the first different move, then shows the rest of the game in 20 seconds. [Watch the 31-second comparison](benchmarks/falling-blocks/placement/rotation/rotation-replay.mp4) · [See both boards and verify the controls](benchmarks/falling-blocks/placement/rotation/)

The new player is active on Mac and the VPS. All 596 Mac moves matched the previously selected notebook in the four public practice games. On Linux, the new player matched or improved every registered game result and answered 594 of 596 turns. Both active copies then scored one point in a fresh maze. [Qualification and active notebooks](benchmarks/falling-blocks/placement/rotation/selection.json) · [Four public games on both hosts](benchmarks/falling-blocks/placement/rotation/ordinary.json)

The same notebook finished ten minutes of the official public race on the VPS. It answered 2,985 of 2,999 turns without a browser restart. The organizer supplied no raw score. Playing all four public games for ten minutes each in one VPS session remains open. [Check the organizer’s output](benchmarks/falling-blocks/placement/rotation/stock-race/gateway/) · [Full public roster](https://github.com/lucronn/sdcp/issues/49)

## Cavebots reached 7:28 on the VPS

I ran the same ten-minute game twice. With direct disk reads, the browser restarted twice and the game clock reached 4:08. Letting the host cache the software disk brought it to 7:28 with zero restarts. Host storage reads charged to QEMU fell from 12.05 GiB to 0.67 GiB in this pair. The ten-minute target is still open. [See the chart and both original runs](benchmarks/submission-output/public-roster/render-time/cave-worker/software-reads/)

## Twelve thousand Cavebots frames

On Mac the notebook made all 2,999 decisions in ten game minutes. It bought ten buildings and repeated every control from the earlier run. I checked when the player and renderer were working at the same time. The same calculation on 12,000 frames now takes about 3.5 milliseconds, down from seven seconds. [See the timings and original purchase pictures](benchmarks/submission-output/public-roster/render-time/cave-worker/software-reads/mac-practice.md)

## Six pixels short in Magadeath

I had SDCP jump right and find its way back using a tower ledge. The jump moved the ledge 19 pixels. Four left steps recovered 13 of them. The last two steps made no visible progress, and the round ended with zero points. The independent spectator agreed with all 22 position readings to within one pixel. [Watch the 23-second replay](benchmarks/barnyard-navigation/sideways-jump/tower-return/replay.mp4) · [Check the pictures and controls](benchmarks/barnyard-navigation/sideways-jump/tower-return/)

## Cavebots also stalls on a fresh worker

I put Cavebots first on the VPS and gave it the full ten-minute target. It reached 3:49, up from 12 seconds when it ran third. The browser still went a minute without producing a frame. In the minute before the organizer reported its relaunch, Linux recorded 46 seconds of I/O stalls. Available guest memory dipped to 37 MiB during the run. [See the pressure chart](benchmarks/submission-output/public-roster/render-time/cave-worker/solo-pressure.png) · [Check the original game](benchmarks/submission-output/public-roster/render-time/cave-worker/)

The stock rehearsal can now run any one public game for a chosen duration. I tested disk-backed browser temporary files across four short games. Disk was 3% faster in one pair and 35% slower in the other, so I kept the memory-backed default. The installed VPS command also finished a six-second race with all 29 replies. [Try the command and compare the four games](benchmarks/submission-output/public-roster/render-time/cave-worker/#run-one-stock-game)

## A 63-second gain across four contest games

I ran the stock contest again on the smaller VPS worker. The maze lasted 7:38, up from 4:36. Flight lasted 7:28, up from 4:57. Cavebots went the other way. Its browser relaunched six times across two attempts and its final game clock showed 11.65 seconds. Racing finished all ten minutes on both machines. The net gain across four games was 63 seconds. [Compare all four game clocks](benchmarks/submission-output/public-roster/render-time/#what-happened-over-four-full-length-games) · [Read the original organizer log](benchmarks/submission-output/public-roster/render-time/worker-stock/gateway/process.log)

I added `--profile-rendering` to the regular practice command. In a six-second VPS maze, it measured 13.86 seconds waiting for pictures. The player spent 0.81 seconds deciding while the frames were running. The install passed 301 tests on the VPS and 361 on Mac. [Recheck the game and try the command](benchmarks/submission-output/public-roster/render-time/practice/)

## The same maze in 54 seconds instead of 90

I moved the contest game to a separate four-core worker on the same VPS and left the live desktop running. Thirty game seconds took 89.6 and 90.7 seconds on the desktop guest, and 54.4 and 53.3 on the worker. Each run scored 35. Waiting for frame pictures took about 40 seconds on the worker and 71 on the desktop guest. [See both pairs](benchmarks/submission-output/public-roster/render-time/maze-times.jpg) · [Check the original game clocks](benchmarks/submission-output/public-roster/render-time/)

## Forty game minutes on Mac, twenty-four on the VPS

The same notebook played all four public games for ten minutes apiece on Mac and answered all 11,996 turns. The screens showed 3,537 race points, 9,102 maze points, ten paid cave buildings and $10,540 earned in flight. [See all four games](benchmarks/submission-output/public-roster/four-screens.jpg)

The stock contest gateway on the four-CPU VPS called every game successful. Only the race reached ten minutes. The other three stopped before five, leaving 4,727 scheduled turns unplayed. The games counted 7,265 replies in the 7,269 slots they reached, with zero refusals or drops. The output checker now distinguishes a prediction returned at cutoff from a reply the game applied. All four stock scores lacked a reading. [Game clocks and original files](benchmarks/submission-output/public-roster/) · [Track the VPS shortfall](https://github.com/lucronn/sdcp/issues/49)

## A failed decision the contest gateway accepted

Both maze players returned all 29 replies. One pressed Space on the first turn. The other threw a test error and the organizer treated it as a legal skip. At 3.6 seconds the first player had scored one point and the second was still at zero. Both gateway files reported zero action errors. The new output check finds the failed decision in the player log. [See both at 3.6 seconds](benchmarks/submission-output/public-roster/callback/two-replies.png) · [Recheck the original games](benchmarks/submission-output/public-roster/)

## A sideways jump in Obsidian Foundry

I tried SDCP in Magadeath arena 210719. It jumped right. A tower corner moved 20 pixels left on screen and landed back at its starting height. The spectator and SDCP agreed within one pixel across all 17 readings. The round ended with zero points. [Watch the 10-second replay](benchmarks/barnyard-navigation/sideways-jump/obsidian-foundry/replay.mp4) · [Check the movement and the interrupted stationary recording](benchmarks/barnyard-navigation/sideways-jump/obsidian-foundry/)

## Giving the contest notebook its own CPU

The VPS flight game missed four turns while two requests waited about 400 milliseconds to reach the notebook. I gave the notebook one of the guest’s four CPUs. Across four flights with verified CPU assignments, the 95th-percentile wait rose from 6.2 to 88.6 milliseconds and missed turns rose from four to nine. The split earned more game cash in both pairs. Both dates produced the same seed. I kept shared scheduling. [Compare the flights](benchmarks/decision-timing/notebook-cpu/cpu-comparison.png) · [Check all six runs and the missing first CPU sample](benchmarks/decision-timing/notebook-cpu/)

Practice reports now show where the eight longest replies before missed turns spent their time. On Mac and Linux the selected project passed all 353 tests. Both installations then answered all 29 turns in a fresh maze. [See the two 400-millisecond waits](benchmarks/decision-timing/notebook-cpu/late-replies.png) · [Verify the installations](benchmarks/decision-timing/notebook-cpu/reporter/verified.json)

## Seventeen rows before game over

The falling-block player placed 72 pieces on a fresh board and cleared 17 rows before losing at 8:16. The previous notebook placed 14, cleared zero and lost at 3:01. The target was 20 rows. Both received all 2,999 turns. [See where the rows stopped coming](benchmarks/falling-blocks/placement/endurance/ten-minutes.png) · [Reconstruct both games](benchmarks/falling-blocks/placement/endurance/)

## Eight rows in three minutes

I gave the contest notebook the same falling-block board again. The previous player placed 11 pieces and cleared zero rows. The new player placed 29 pieces and cleared eight. It cleared eight more on a second seed with different control wording. Both games ended with just one empty square buried under the pile. [Watch the three minutes side by side](benchmarks/falling-blocks/placement/three-minutes.mp4) · [See the green piece fill the first gap](benchmarks/falling-blocks/placement/first-row.png) · [Verify both boards](benchmarks/falling-blocks/placement/)

In the VPS maze repeat the placement player tied the previous notebook at 20. It earned 540 in flight against the previous notebook’s 550. I kept the previous notebook on Mac and Linux. Each active copy then answered all 29 turns and scored a point in a fresh maze. [Four practice games on both hosts](benchmarks/falling-blocks/placement/qualification.json) · [Verify both active copies](benchmarks/falling-blocks/placement/selection.json)

## Watching where the tail went

At 4:32 two Snake players saw the same food. One went left and missed it. The other saw which square the tail had just left, went right and collected the food in 1.6 seconds. Across three ten-minute boards the new player restarted four times instead of nine. It collected 520 food items, down from 547. On the previously unseen tall board it grew from 109 squares to 126. [Watch both choices](benchmarks/growing-trail/vacated/food-route.mp4) · [Compare the three boards](benchmarks/growing-trail/vacated/)

I made this the default notebook on Mac and Linux after the ordinary four-game comparisons. In the Linux cave repeat, both bought two buildings. Each new installation then scored one point in a fresh six-second maze. Mac answered all 29 turns and Linux answered 26. [Ordinary games](benchmarks/growing-trail/vacated/qualification.json) · [Verify the installed notebooks](benchmarks/growing-trail/vacated/selection.json)

Both Kaggle input layouts ran all 13 cells of the new notebook with internet access disabled. The stock gateway accepted all 149 replies in a 30-second race with zero refusals, drops or agent errors. The public game supplied no score. [Check both saves and the gateway run](benchmarks/growing-trail/vacated/stock-entry/result.json)

## First game with falling blocks

I gave the installed notebook a falling-block game it had never played. It placed 11 pieces in three minutes and cleared zero rows. Its final pile covered 32 empty squares. It answered every one of the 899 turns. [See the first piece, sixth placement and final board](benchmarks/falling-blocks/first-game.png) · [Remeasure the game](benchmarks/falling-blocks/)

## Offline rehearsal of the preceding Snake notebook

I ran all 13 cells of the selected notebook with internet access disabled. Both Kaggle input layouts produced the required save file. In a separate run the stock public gateway accepted 147 replies in a 30-second race, with zero refusals, drops or action errors. The public game supplied no score reading. [Check the notebook, both saves and the race](benchmarks/submission-output/current-trail/)

## Ten minutes with room to turn

I tried counting empty squares before steering toward food. Across two ten-minute games the snake restarted three times instead of seven and grew to 86 and 96 squares. On the second board it needed 171 pickups to keep the change. It ate 167. The previous notebook stays in service. [Watch the wide board](benchmarks/growing-trail/pockets/ten-minutes.mp4) · [Compare both games](benchmarks/growing-trail/pockets/)

Mac passed 350 project tests and Linux passed 350. The retained notebook then played a fresh six-second maze from each active link. It scored 1 on Mac and 1 on Linux. [Ordinary results and registry checks](benchmarks/growing-trail/pockets/selection.json)

## Four minutes without losing the snake

The snake was 44 squares long. Its lunch was down a passage with 18 open squares. The previous player ate and promptly died. The new one took the opening with 562 squares. It finished both four-minute games without restarting, reaching lengths of 80 and 85. It collected six and four fewer food items. [Watch the two choices](benchmarks/growing-trail/pockets/first-choice.mp4) · [Inspect the board and all four outcomes](benchmarks/growing-trail/pockets/)

## Keeping a longer snake alive

I tested the contest player for ten minutes on two boards. A change that steers around its own body grew the longest snake from 48 to 77 squares on one board and from 60 to 85 on the other. It restarted six times before the change and three times after on the wide board. It collected about 6% less food on both. [Watch the turn that saved the snake](benchmarks/growing-trail/long-games/first-turn.mp4) · [See both ten-minute results](benchmarks/growing-trail/long-games/)

I made the trial the default notebook on Mac and Linux after the ordinary-game comparisons. The active notebooks then played a fresh six-second maze and scored 1 on Mac and 1 on Linux. [Recheck the active notebooks](benchmarks/growing-trail/long-games/selection.json)

## Two missed returns in live Magadeath

I stepped left and right in Obsidian Foundry and asked SDCP to steer a striped crate back to its starting point on screen. It tracked the crate correctly on all 20 pictures. Its corrections took it past the target in both directions. The two attempts finished 18 and 15 pixels off, against a four-pixel target. [Watch both attempts](benchmarks/barnyard-navigation/arena-870435/replay.mp4) · [Check the original pictures and controls](benchmarks/barnyard-navigation/arena-870435/)

Between SDCP's readings the spectator saw the crate get within one pixel on one attempt and three on the other. Both were inside the four-pixel target. SDCP kept moving. [See the closest and final positions side by side](benchmarks/barnyard-navigation/arena-870435/stop-windows.png)

## Learning when to turn in Snake

I gave the same board to three versions of the contest player. The previous player ate nothing. The first trail controller pressed an arrow 281 times and also ate nothing. Once SDCP measured the delay between pressing a key and seeing the turn, it collected **22 pieces of food with 33 presses**. It collected 17 on the tall board and 20 on a fresh seed. [Watch all three for a minute](benchmarks/growing-trail/replay.mp4) · [See the pickups in the original pictures](benchmarks/growing-trail/timed-games.json)

I made this the default contest notebook on Mac and Linux after all four public practice outcomes held or improved. Both active copies then earned a point in a fresh six-second maze. [Verify the selections and both games](benchmarks/growing-trail/selection.json)

## A one-pixel return in Brimstone Courtyard

I tried SDCP in a fresh Magadeath arena. It lost the first landmark, then tracked a crate on the next step. The edge moved 16 pixels. SDCP pressed the opposite key 80 milliseconds after seeing the change and settled one pixel from its starting view. The independent spectator matched all five positions. The round ended with zero points and zero kills. [Watch the 30-second replay](benchmarks/barnyard-navigation/brimstone-courtyard/replay.mp4) · [Final scoreboard](benchmarks/barnyard-navigation/brimstone-courtyard/score.jpg) · [See the original game pictures](benchmarks/barnyard-navigation/brimstone-courtyard/)

## One square late in Snake

The new trail player pressed an arrow 281 times in a minute and ate nothing. I checked 420 turns across three games. Every time, the head moved one more square straight after the gateway accepted the turn. The next notebook measures that delay while it plays. [See the first turn](benchmarks/growing-trail/first-turn.png) · [Check the original games and measurements](benchmarks/growing-trail/)

## Returning a ball in two unfamiliar games

I gave the contest notebook Breakout and Pong with both game names withheld. In two minutes SDCP returned eight Breakout balls and cleared a board. The installed player returned one ball and ran out of lives twice. In Pong, the ball slipped past the installed player 29 times and SDCP once. Shortening the longest key press by one frame also cut interrupted commands from 23 to zero in the original 30-second games. [Watch the eight-second comparison](benchmarks/unfamiliar-paddle/replay.mp4) · [Watch the full two minutes](benchmarks/unfamiliar-paddle/two-minutes.mp4) · [Check the game outcomes](benchmarks/unfamiliar-paddle/)

I made this the default contest player on Mac and Linux. All four public practice outcomes held or improved on both hosts. Both passed 350 tests and then played a fresh maze game from the newly selected notebook. [Six practice circuits](benchmarks/unfamiliar-paddle/circuits.json) · [Verify the two active copies](benchmarks/unfamiliar-paddle/selection.json)

## A jump and a return in live Magadeath

I put SDCP in a fresh Ember Bazaar arena. It lost the first landmark, then jumped right and tracked a tower corner through landing. On the next step a stripe moved 18 pixels. SDCP used two left presses to bring it within two pixels of its starting point in 4.58 seconds. The round ended with zero points. [Watch the jump and the corrections](benchmarks/barnyard-navigation/ember-jump-and-return/replay.mp4) · [See the score and both recordings](benchmarks/barnyard-navigation/ember-jump-and-return/)

## Reading 28 stone and paying for nine buildings

In ten minutes of Cavebots the new player bought **nine buildings**, up from four, and confirmed **37 digs**, down from 38. A counter had gone from 27 to 28. The installed player read 20 and waited an extra 0.8 game seconds. I kept that player after the new one lost a dig and a building in a shorter game. I did ship the improved practice recorder on Mac and Linux. It read 281 of 285 fresh numbers correctly, up from 273. [See the dig and original counters](benchmarks/cave-counter-strokes/first-dig.png) · [Game outcomes, installation and a recovered generator](benchmarks/cave-counter-strokes/)

## Two one-pixel returns in Ember Bazaar

I tried SDCP in a fresh Magadeath arena. A left step shifted a landmark 21 pixels and a right step shifted it 12. SDCP watched the landmark to correct both moves. It landed within one pixel of the start each time, and the public spectator matched all eleven measurements. [Watch the 24-second replay](benchmarks/barnyard-navigation/two-way-return/ember-bazaar/replay.mp4) · [Remeasure the two returns](benchmarks/barnyard-navigation/two-way-return/ember-bazaar/)

## Reading the Cavebots counter in 0.4 seconds

A building offer covered the stone counter. The old player waited 4.8 game seconds. Moving the pointer let the new player read **19 stone in 0.4 seconds**. In a full repeat it cleared all 70 obstructions and stayed in one battle for at least 9:59. The earlier smelter trial lost at 9:02. The installed player also survived 9:59 and still made more digs (38 to 32) and built more buildings (4 to 2), so I kept it. [See the three game pictures](benchmarks/cave-recipe/energy/uncover/recovery.png) · [Both Mac games and the VPS check](benchmarks/cave-recipe/energy/uncover/)

## Following a crate through a jump in Magadeath

SDCP respawned in Ash Cathedral and jumped right. A crate moved 20 pixels down the screen and came back to the same height, 30 pixels left of where it started. The player and the public viewer measured the same movement. Six landmarks stayed still in the hands-off check. [Watch the jump](benchmarks/barnyard-navigation/sideways-jump/ash-cathedral/replay.mp4) · [Check both recordings](benchmarks/barnyard-navigation/sideways-jump/ash-cathedral/)

## The early smelter over a full battle

The Cavebots trial bought its first smelter 28 seconds sooner, then lost at 9:02. The installed contestant survived at least 9:59 and made 38 confirmed digs to the trial’s 27. Both got all 2,999 decisions. I kept the installed contestant. In separate one-minute games, reading the full generator offer let both players buy three buildings. [Compare the ten-minute runs](benchmarks/cave-recipe/energy/full-battles/) · [See the defeat screen](benchmarks/cave-recipe/energy/full-battles/pictures/e2e61507c7b02ec3e1ffe213278fee77273289c05803f52ca6197f9ab5886d23.jpg)

## A one-pixel return in Magadeath

SDCP respawned in the live browser, stepped right, and saw a striped crate move 16 pixels. It pressed left 70 milliseconds after seeing the change. With the keys released, the crate settled one pixel from its original position. The public viewer caught the whole maneuver. [Watch the seven-second replay](benchmarks/barnyard-navigation/fresh-arena-return/december-repeat/replay.mp4) · [Check the game pictures and input timings](benchmarks/barnyard-navigation/fresh-arena-return/december-repeat/)

## Returning for a smelter

At 29 seconds both Cavebots players saw a smelter they could not afford. On the September board the trial came back when it had the money. The game showed the finished building at 33.8 seconds. Both players made three verified digs, and the installed player finished the minute with no buildings. A second board matched on all 299 pictures and moves. Both one-minute games ended before a survival score appeared. [See the price and payment](benchmarks/cave-recipe/energy/purchase.png) · [Compare both games](benchmarks/cave-recipe/energy/)

## Pressing Space sooner on Mac

The trial racing agent checked the blue title lettering before looking for a car. In four paired starts per host, first-move CPU fell 48% on Mac and 32% on Linux. The complete reply reached the organizer in 10.9 ms instead of 17.1 on Mac, but took 35.9 ms instead of 19.6 on Linux. The Linux trial lost one point in a short race and missed three maze turns in the four-game circuit. I kept the installed player. [See the two pictures and both clocks](benchmarks/contest-image-start/title-strip/opening.png) · [Race scores, restart replays and selection](benchmarks/contest-image-start/title-strip/)

## A puzzle in 13 clicks

The previous player needed 33 clicks on a fresh board. The new one read the diagrams printed on the tiles and finished in 13. On its first visit to one tile it predicted all four squares that would flip. Two later compositor frames agreed. A separate repeat ended after eight clicks when the cursor reading went stale, so I kept the installed contestant. [Watch both players on the same board](benchmarks/pictured-toggle-puzzle/tile-diagrams/replay.mp4) · [See the prediction and every attempt](benchmarks/pictured-toggle-puzzle/tile-diagrams/)

## Less time logging a move

The new practice recorder cut the CPU used before returning a move from 3.33 to 0.22 microseconds on Mac and from 7.17 to 0.61 on Linux. Writing the final log afterward increased total CPU on both. Mac delivered all 149 maze moves in either mode. Linux delivered 148 with the old writer and 146 with the new one. I left the new mode opt-in. [Both writers, all four games and the timing records](benchmarks/mapped-practice-clocks/)

## Two more full maze games

The April maze player tied the installed contestant on the two older boards, at 352 and 1,504 points. It received all 2,999 turns in each. The four-game Mac circuits delivered 596 of 596 moves both with profiling and without it. Linux delivered 592 with profiling and 593 without. I kept the installed contestant. [Game pictures, missed turns and all six runs](benchmarks/maze-flower-on-battery-route/qualification/)

## One flower takes April to 10,115

The new player took a step that brought both a flower and a battery closer. Its charge went from 14 to 22 in 1.2 seconds. It finished the April 24 practice at 10,115 points, ahead of its parent's 7,008 and the installed player's 10,030. All 2,999 turns arrived. [See both routes on the same game picture](benchmarks/maze-flower-on-battery-route/) · [Original score display](benchmarks/maze-flower-on-battery-route/2026-04-24/pictures/bb1c5b2aec6a4f4a7e58391c4d40d0658346ac7f3002b8484b3f2632409b6288.jpg)

On July 23 the same change preserved the 4,266-point run. All 2,999 game pictures and decisions matched its parent. [Both game junctions](benchmarks/maze-flower-on-battery-route/forks.json) · [July score and controls](benchmarks/maze-flower-on-battery-route/july.json)

On a fresh May board the trial scored 1,700 to the installed player’s 1,632. Both finished the ten-minute Mac game with all 2,999 decisions. On Linux both hit the wall limit after about three game minutes. I kept the registered contestant on both machines. [May scores, pictures and timing](benchmarks/maze-flower-on-battery-route/#may-13-on-two-machines)

## A faster first racing move

Loading the picture reader before the race cut the Linux player's first move from 15.3 to 7.3 ms of CPU. The full reply went from 44.6 to 32.4 ms. Mac saved 18% of player CPU and 0.23 ms on the full reply. The new player matched the game outcomes on both hosts and received 596 of 596 turns on Mac and 593 on Linux. I kept the installed contestant. [All 16 starts and both four-game circuits](benchmarks/contest-image-start/) · [Paired timings](benchmarks/contest-image-start/first-move.png)

## A fresh Magadeath arena

One left step moved a crate feature 34 pixels. SDCP read the game after each of two right corrections and settled one pixel from its starting point in 4.86 seconds. All six positions also appeared in the independent viewer. It then made a sideways jump. [Watch the 18-second round](benchmarks/barnyard-navigation/fresh-arena-return/replay.mp4) · [Check the movement](benchmarks/barnyard-navigation/fresh-arena-return/)

In a different arena the player stepped right first. It pressed left 105 milliseconds after seeing the shift. That one correction recovered the starting view to within one pixel in 3.60 seconds. It then walked forward and the striped barrier grew from 209 to 216 pixels wide in both recordings. [Watch the 30-second round](benchmarks/barnyard-navigation/fresh-arena-return/right-and-forward/replay.mp4) · [Check the two camera views](benchmarks/barnyard-navigation/fresh-arena-return/right-and-forward/)

## A new board in 36 moves

Both fresh 5 × 5 puzzles finished in 36 clicks. On one board, which neighbors flipped depended on the tile. Across those games and a repeat, the player predicted all 25 squares correctly on 36 clicks before pressing the button. On the repeat, the previous player had seen the exact same opening and stayed still. [Watch the live VM recording](benchmarks/pictured-toggle-puzzle/split-grid-lines/replay.mp4) · [Compare the prediction with the actual board](benchmarks/pictured-toggle-puzzle/split-grid-lines/)

The puzzle player matched the selected Mac contestant on every picture and move in all four practice games. On Linux it received 591 of 596 scheduled turns, then 589 on the full repeat. I kept the original contestant on both machines. [All five circuits and the selection decision](benchmarks/pictured-toggle-puzzle/split-grid-lines/#contest-selection)

## Predicting the next board before a click

The revised player finished the old 4 × 4 puzzle in 18 clicks and a fresh one in 17. Once it had tried a tile, it could predict the whole board before clicking it again. It got all 16 squares right on nine of nine predictions. Both 5 × 5 boards stopped it when the cursor covered seven pixels of a grid line. [See the predicted board beside the real one](benchmarks/pictured-toggle-puzzle/animated-flips/) · [Every result](benchmarks/pictured-toggle-puzzle/animated-flips/results.json)

## Six ten-minute maze games

The July-tuned player lost one fresh board and tied twice. April ended 10,030 to 7,008 for the selected player. On July 30 both scored 528, and on September 23 both scored 525. On each tied board every one of the 2,999 pictures and moves matched. All six games received their full set of turns. I kept the selected player. [See all six score traces and the April turn where they parted](benchmarks/maze-week-later/)

## Learning a new puzzle from clicks

The selected contestant waited on a 3 × 3 light puzzle. A new trial learned what each click changed and lit all nine squares in 10 moves. A 4 × 4 animation erased its memory of 13 moves, and a cursor obscured a line on the 5 × 5. I kept both failures. [Every input and the game's own move counters](benchmarks/pictured-toggle-puzzle) · [The follow-up test](https://github.com/lucronn/sdcp/issues/37)

## One correction under pressure in Magadeath

I picked a ladder on the left wall after SDCP lost its floor landmark. SDCP stepped left, watched the yellow rungs move nine pixels and pressed right once. It recovered the exact starting pixel in 3.40 seconds. The public viewer caught the return with 15 health and zero points. [Watch the magnified replay](benchmarks/barnyard-navigation/ladder-under-motion/replay.mp4) · [Check all seven attempts](benchmarks/barnyard-navigation/ladder-under-motion)

## Two strafes back to the same stripe in Magadeath

SDCP stepped right and overshot on its way back. It saw the stripe cross its starting point, reversed, and found pixel 129 again in 6.85 seconds. A left step moved the stripe 33 pixels and took two corrections to return in 4.99 seconds. [Watch the 25-second round](benchmarks/barnyard-navigation/two-way-return/replay.mp4) · [Check the original pictures and keys](benchmarks/barnyard-navigation/two-way-return)

## A 294-byte timing record held up a maze reply

One Linux right-arrow reply spent 173 ms writing its diagnostic log. The next move was missed. Deferring the text formatting cut the logger's slow-end CPU cost by 58% and 37% across two pairs. It delivered the same 144 moves in the first pair and five fewer in the second. I kept the text writer as the reference. A separate ordinary practice run delivered all 149 moves. [Game pictures, original replies and five Linux runs](benchmarks/notebook-trace-write)

## A sideways jump in Magadeath

SDCP held right for 651 ms and Space for 87 ms. A tower corner moved 14 pixels left and 18 down. It landed back on the same row, 20 pixels left of where it started. The public viewer caught the same landing. [Watch the 8-second spectator replay](benchmarks/barnyard-navigation/sideways-jump/replay.mp4) · [Check the game pictures and physical controls](benchmarks/barnyard-navigation/sideways-jump)

## CPU sharing and missed contest moves

The four-game circuit finished 103 seconds earlier with a larger CPU share and delivered 592 of 596 moves. The default delivered 593. Across two paired maze repeats the larger share cut the long reply interval by 41% and 43%, with zero and three fewer moves respectively. I kept the default. Six missing turns followed 140–174 ms measured inside the diagnostic handler's final logging interval. [Game results, original replies and timings](benchmarks/practice-cpu-share)

## The July maze player reads the same game with less CPU

Across a full 149-turn game, the 4,266-point player gave every original control and used 27% less navigator CPU on Mac and 37% less on Linux. The filter reused a resized region only when all its contributing pixels matched. Every normalized board matched a fresh resize of the original JPEG. [Seven paired runs on each host and the original pictures](benchmarks/maze-july-board-filter)

In ten minutes of live July practice the new notebook matched all 2,999 game pictures and controls and scored 4,266 on floor 54. On the 2,381 turns with a new JPEG, the median round trip fell from 10.0 to 7.4 ms and the 95th percentile from 20.1 to 10.9 ms. [Game receipts and score picture](benchmarks/maze-july-board-filter#ten-minutes-of-live-july-practice)

The four-game check delivered 596/596 decisions on Mac and 590/596 on Linux. Four missing maze turns followed a right arrow that took 0.11 ms to choose and another 891.5 ms to reach the gateway. The same picture and arrow took 5.12 ms on a separate run. I kept the selected notebook. [The repeated picture and both sets of clocks](benchmarks/maze-july-board-filter#why-the-trial-stayed-out-of-selection)

## What a faster flower decision buys in the July maze

The player gave the same 149 controls on the original game pictures. Its 23 flower decisions used 14.5% less CPU on Mac and 1.8% less on Linux, below the 15% target on both. Running the whole navigator took 2.9% more CPU on Mac and 0.4% more on Linux. Reading the JPEGs and resizing the board took about 85% of the original navigator's CPU on both machines. [Paired timings and replay inputs](benchmarks/maze-last-flower-move)

The trial delivered 596 of 596 turns across four Mac games and 593 on Linux. The Linux right arrow that once took 182 ms came back in 42 ms on the same picture. The trial still missed a different maze turn and two Cavebots turns. I kept the selected notebook. [Matched pictures and both Linux circuits](benchmarks/maze-last-flower-move#what-happened-at-the-slow-linux-turn)

## July maze reaches 4,266 points on floor 54

After 1,845 identical decisions, the trial took the flower from the other side. It picked up a battery and two more flowers before leaving the room with 14 charge. The previous player had five. The trial reached floor 54 instead of 52, scored 4,266 instead of 4,056 and delivered all 2,999 decisions in the ten-minute practice. [Watch both runs (13 seconds)](benchmarks/maze-intercept-exit/played.mp4) · [Check the original game pictures and receipts](benchmarks/maze-intercept-exit#the-ten-minute-july-result)

## The 4,266-point player passes all three maze dates

The same notebook received all 2,999 turns in each ten-minute game. It scored 4,266 in July, 352 in April and 1,504 in September. The September finish matched the selected player’s score picture exactly. The four-game check delivered 596 of 596 on Mac and 595 on Linux. I kept the existing selected notebook. [Mac circuit](benchmarks/maze-intercept-exit/mac-circuit.json) [September game and comparison](benchmarks/maze-intercept-exit/mac-september.json) · [The four Linux timings for that turn](benchmarks/maze-intercept-exit/linux-frame-512.json)

## Skip eleven unused flight picture jobs at startup

On the Mac the flight trial preserved all 295 recorded decisions and used 46% less process CPU for the first two Play clicks. It started its decoder on the first decision that used the older picture, at 2.4 game seconds. That callback cost roughly one extra millisecond. [Full actions and paired timings](benchmarks/flight-title-worker)

On Linux the same trial also returned every action, used 48% less CPU on the two clicks and finished the first ten decisions 43% sooner. Its first needed decode cost an extra 0.4–0.7 ms in the callback. [Linux timings](benchmarks/flight-title-worker/linux-summary.json)

All four fresh flights delivered every turn. The two notebooks matched all 149 pictures and controls per host and earned the same game dollars. The trial’s first Play round trip took 15 ms versus 7 on Mac, and 43 ms versus 26 on Linux. I kept the selected notebook. [Mac flight](benchmarks/flight-title-worker/live-mac.json) · [Linux flight](benchmarks/flight-title-worker/live-linux.json)

## April matched all 2,999 decisions after the July maze improvement

The 4,266-point July notebook reproduced every picture and action of the 352-point April game. Its Linux four-game circuit delivered 595 of 596 decisions. The one missing slot followed a 182 ms maze reply. [April score and full-game comparison](benchmarks/maze-intercept-exit/mac-april.json) · [Linux circuit](benchmarks/maze-intercept-exit/linux-circuit.json)

## One click accounted for 37 missing asteroid turns

Six Linux runs received the same title picture and clicked the same button. Five clicks came back in 8–66 ms. One took 7.51 seconds. The next decision arrived 37 slots late. [See the picture and the six timings](benchmarks/flight-opening-relay/opening-times.png) · [Check the original organizer receipts](benchmarks/flight-opening-relay)

Two repeats of that click returned in 16.7 ms with the game on its own and 19.0 ms with it fourth. Both received the next decision on time. The full circuit delivered 596 of 596. [Standalone repeat](benchmarks/flight-opening-relay/alone.json) · [Four-game repeat](benchmarks/flight-opening-relay/fourth.json)

## A spectator watches SDCP correct a right step in Magadeath

SDCP moved both ladder rails nine pixels, pressed left once and found their original pixels in 5.52 seconds. The public viewer independently showed the same return and a 28-pixel jump. The replay includes the whole game view and a magnified landmark. [Watch the 24-second replay](benchmarks/barnyard-navigation/ladder-return/right-step/replay.mp4) · [Check both sets of pictures](benchmarks/barnyard-navigation/ladder-return/right-step)

## A second Magadeath arena

The same controller stepped left and used the ladder to find its starting view again. The far ladder shifted ten pixels and the nearby pillar shifted 21. Both returned to their starting pixels after two corrections in 7.60 seconds. [Watch the 10-second replay](benchmarks/barnyard-navigation/ladder-return/second-arena/replay.mp4) · [Check the original observations](benchmarks/barnyard-navigation/ladder-return/second-arena)

## Returning to a ladder in Magadeath

SDCP stepped left until a ladder rail moved ten pixels. It took two right steps, measuring after each one, and returned both rails to exactly their starting pixels in 7.62 seconds. In the same round a jump moved the near wall twice as far as the back wall. [Watch the round](benchmarks/barnyard-navigation/ladder-return/replay.mp4) · [Check the original game pictures](benchmarks/barnyard-navigation/ladder-return)

## Two equally likely flower approaches with different exits

The next July trial keeps the first 1,845 recorded moves, then takes right. On that picture, down and right have the same modeled chance of catching the flower. Each can catch it on the same next square. One side can walk out with seven charge after the pickup and the other with five. [Inspect the two walks](benchmarks/maze-intercept-exit/opportunity.json) · [Follow the fresh game](https://github.com/lucronn/sdcp/issues/36#issuecomment-7861916856)

## A different July move reaches the same score

After 1,833 identical pictures and decisions the trial went right where the parent went down. Six moves later both were back on the same square. Both caught the same flower, carried five charge to the next floor and reached the identical 4,056-point picture at 388.4 game seconds. The trial missed one later turn. [See the two played routes](benchmarks/maze-flower-approach/played-routes.png) · [Check the complete Mac run and the capped Linux attempt](benchmarks/maze-flower-approach#what-happened-when-the-trial-played)

## Reading the score strip while the maze opens

The Mac player used 80 ms of CPU through its first July move, down from 154 ms in five paired replays. September went from 133 to 70 ms. Both players returned every recorded move. Two fresh July games reached 20 points, with 75 versus 131 ms of CPU through the first arrow. [See the pictures and timing](benchmarks/maze-startup-strip) · [Check the live July games](benchmarks/maze-startup-strip/mac-july.json)

In a fresh September pair, all 149 pictures and all 149 moves matched. Both players scored 36. CPU through the first arrow fell from 121 to 75 ms. [Inspect both September practices](benchmarks/maze-startup-strip/mac-september.json)

On the VM, CPU through the first arrow fell from 279 to 163 ms in July and from 246 to 131 ms in September. The first July arrow itself took 2.31 ms longer, exceeding the registered 10% limit. [Check the five Linux pairs](benchmarks/maze-startup-strip/linux-result.json)

The same notebook delivered all 596 decisions in a fresh four-game Mac circuit, with zero refusals, drops or replacements. [Four-game results](benchmarks/maze-startup-strip/mac-four-result.json)

In fresh Linux games, CPU through the first arrow fell from 289 to 172 ms in July and from 297 to 169 ms in September. Everyone moved at 3.2 game seconds. All 149 September pictures and controls matched. In July the trial missed one later turn, at 26.2 seconds. [Compare the four dated pairs](benchmarks/maze-startup-strip/live-opening.png) · [See the missing turn](benchmarks/maze-startup-strip/linux-july.json)

The missed July turn followed the same up arrow on the same game picture. The reply used 156.1 ms against a 150 ms handoff budget. Of the 34.4 ms difference between notebooks, 29.2 ms was time inside the handler outside its measured thread CPU. [Inspect the two clocks](benchmarks/maze-startup-strip/linux-late-turn.json)

## One Space press in Magadeath

SDCP respawned in the live browser game and jumped. The near wall moved 29 pixels, the far wall moved 17, and both were back at their starting heights by 5.62 seconds. In the hands-off run the near wall stayed still and a character blocked the far one. [Watch the measured jump](benchmarks/barnyard-navigation/two-wall-jump/jump.gif) · [Check the original pictures](benchmarks/barnyard-navigation/two-wall-jump)


## Two more measured staircase crossings

On the same April game picture the trial reached the next floor 0.2 game seconds earlier. Both ten-minute runs scored 352 and delivered every turn. The September trial also crossed in 0.6 seconds instead of 0.8, but it started later and arrived on the same frame. Both scored 1,504. [See both players at 0.6 seconds](benchmarks/maze-retry-stairs/full-stairs.png) · [Verify both dates](benchmarks/maze-retry-stairs#two-ten-minute-date-pairs)

Across the whole April game both players issued the same 1,520 keys through the same 352-point picture. The trial reached it **5.4 game seconds earlier**. Twenty-three measured staircase crossings account for 4.6 seconds. On September’s 1,051-key sequence the trial reached the same 1,504-point picture 3.4 seconds earlier. [See the lead at each keypress](benchmarks/maze-retry-stairs/time-to-peak.png) · [Check the timing changes](benchmarks/maze-retry-stairs#time-to-the-same-score)

In the ten-minute July pair, the same 1,062 keys reached the same 3,577-point picture 0.4 seconds earlier. Two verified staircase crossings account for the difference. Across the three dates the savings to the same peak were 5.4, 0.4 and 3.4 game seconds. [Compare the three courses](benchmarks/maze-retry-stairs/time-to-peak.png) · [Verify the July keys](benchmarks/maze-retry-stairs/july-keys.json)

## September matches 1,504 with every decision delivered

The floor-49 trial reached floor 32 with 47 food, the same September score as the selected notebook. The trial received 2,999 of 2,999 turns. The selected run missed one. The three-date peaks for the trial are July 4,056, April 336 and September 1,504. April and Linux delivery are still below their thresholds. [Inspect the September game](benchmarks/maze-flower-rescue/september-result.json) · [Track qualification](https://github.com/lucronn/sdcp/issues/35)

## A different arrow after 1,833 identical July moves

The frozen maze trial chooses right at the floor-50 flower fork. Mac and Linux replayed the same first 1,833 controls, then changed the same down arrow. April and September kept every recorded control. The completed game tied the parent at 4,056. [Check the pictured fork and three replays](benchmarks/maze-flower-approach) · [Registered score test](https://github.com/lucronn/sdcp/issues/36#issuecomment-7861625218)

## Timing the six missing Linux game decisions

The four games delivered 590 of 596 turns. Before one lost racing turn the gateway used 157 ms of CPU time preparing a request. Before a lost maze turn the player spent 83 ms waiting for a processor. The space game missed two turns during a 510 ms client call whose notebook handler took 14 ms. [Inspect the missing turns and all four receipts](benchmarks/maze-flower-rescue/scheduler)

## Two steps short of the next July battery

On floor 50, right and down put the maze player equally close to the nearest flower. It went down and left with five charge. Following the flower positions in the recording, the other approach took the same seven steps and left a route out with seven charge. The player later entered floor 52 with 11, two short of its nearest battery. [See both routes on the original board](benchmarks/maze-flower-rescue/floor-52/approaches.png) · [Check the three battery distances](benchmarks/maze-flower-rescue/floor-52)

## Finding the starting pixel again in Magadeath

I picked a brick pillar and asked SDCP to move its edge 16 pixels sideways, then return. In the first arena it followed the wrong brick edge and overshot to 28. In the second it stopped at 13, then returned to exactly pixel 90 in four keypresses and 9.65 seconds. [Watch the return](benchmarks/barnyard-navigation/pillar-return/replay.gif) · [See the overshoot](benchmarks/barnyard-navigation/pillar-return/overshoot.gif) · [Check the game pictures](benchmarks/barnyard-navigation/pillar-return)

## Floor 52 and 4,056 points in the July maze

The two players made the same first 1,767 decisions. At the floor-49 junction, the selected player went left for a flower and ran out seven moves later. The trial went down for a battery, caught the same flower and reached floor 52. The ten-minute peak rose from **3,577 to 4,056**, with all 2,999 decisions delivered in both runs. [Watch the two players](benchmarks/maze-flower-rescue/replay.gif) · [Check the original pictures and controls](benchmarks/maze-flower-rescue) · [Track qualification](https://github.com/lucronn/sdcp/issues/35)

The Mac delivered every decision in the four-game check. The Linux VM delivered 594 of 596 using three renderer threads and 582 in the registered one-thread repeat. A seven-millisecond racing reply missed three turns and a 1.65-second Cavebots reply missed eight. [See both Linux runs and the Mac control](benchmarks/maze-flower-rescue#four-game-delivery)

April finished at 336 against 352. The trial missed five decisions and matched the selected pictures and actions through the first 1,858. I queued an isolated repeat. [Check the April game](benchmarks/maze-flower-rescue/april-result.json)

## Three moves to a battery the player used to miss

The selected maze player arrived with two charge. The battery was three moves away. On the same July retry the trial arrived with four, reached the battery, and made it to floor 13. That attempt scored 182 instead of 81. The ten-minute peak stayed at 3,577. Both runs delivered all 2,999 decisions. [See the three original game pictures](benchmarks/maze-next-refill/july-refill.png) · [Check the two retries](benchmarks/maze-next-refill/july-live.json)

## The same movement test in a second Magadeath arena

I asked SDCP to shift the crate 24 pixels. It reached 22, read 20 and pressed the key again. It finished at 38. Reading the outside edge directly caught a second problem. The crate could still move after key release. [Watch the latest run](benchmarks/barnyard-navigation/edge-stops/replay.gif) · [See the earlier successful return](benchmarks/barnyard-navigation/stop-on-a-mark/replay.gif) · [Check the six trials](benchmarks/barnyard-navigation/edge-stops)

## Thirteen moves for two batteries, or one move for the same charge

On the July board the selected player took 13 moves through two batteries. The trial took one step straight to the stairs. Both arrived with 24 charge and seven food. The trial saved 4.8 game seconds. All three ten-minute scores tied at 352, 1,504 and 3,577. I kept the selected notebook. [See the July shortcut](benchmarks/maze-battery-distance/july-shortcut.png) · [Check the three-game results](benchmarks/maze-battery-distance/qualification.json)

## Why the July player stopped at floor 49

With seven charge, going down still offered a 17-step route through two batteries. The player went left for a flower and ran out. I checked the same kind of gamble across three games. Five of eight collected food. Those five gave up an exit worth one charge, while the floor-49 decision gave up two. [See all eight outcomes](benchmarks/maze-flower-rescue) · [Follow the score test](https://github.com/lucronn/sdcp/issues/35)

## Remembering a battery from the previous attempt

In July the selected player reached a room with two charge. The nearest battery was three moves away. It had seen that room before. I built a notebook that carries the price back to the fork. After 2,233 matching July decisions, both native builds turned down where the selected player went up. I registered the full-game test and queued a fresh July run. [See the two choices](benchmarks/maze-next-refill/junctions.json) · [Follow the fresh comparison](https://github.com/lucronn/sdcp/issues/34)

## Eight moves saved on the September stairs

The selected player walked nine moves to reach the next floor. The battery trial took one and arrived with two more charge. Three moves later both showed 49 charge. The next 1,356 pictures and controls matched, including the 1,504-point peak. [See the two routes](benchmarks/maze-battery-distance/september-shortcut.png) · [Check the original game evidence](benchmarks/maze-battery-distance/september-exit.json)

## Stopping on a mark in Barnyard Brimstone

I asked SDCP to move a crate 24 pixels across the screen by stepping sideways. It went 38, caught the overshoot, and stopped at 21. It then came back to within two pixels of the start. The round trip took five keypresses and 6.23 seconds. [Watch the recorded run](benchmarks/barnyard-navigation/stop-on-a-mark/replay.gif) · [Check the original game pictures and controls](benchmarks/barnyard-navigation/stop-on-a-mark)

## Four fewer moves for the same 47 charge

In April’s ten-minute maze game the selected player walked six moves through a battery. The trial took two moves straight to the stairs. Both reached floor two with 47 charge. The 1.4-second lead lasted 621 decisions. Later the trial reached floor 15 with seven charge instead of five. The next battery was 12 moves away. Both players finished at 352 points and delivered all 2,999 decisions. I kept the selected notebook. [See the two routes](benchmarks/maze-battery-distance/april-shortcut.png) · [Inspect the ten-minute results](benchmarks/maze-battery-distance/april-course.json)

## Catching a sideways overshoot in Barnyard Brimstone

I gave the player two 0.46-second strafes. One moved the crate 16 pixels and took one correction to undo. The other moved it 34 pixels. SDCP overshot, saw the crate on the other side and reversed. That took five corrections. The crate edge started at pixel 53 and finished at 52 on both runs. [Watch the two attempts](benchmarks/barnyard-navigation/strafe-overshoot/replay.gif) · [Check the original frames and controls](benchmarks/barnyard-navigation/strafe-overshoot)

## One decision earlier on the July maze stairs

Two Linux practices started the crossing on the same picture and both reached floor four with three food and 16 charge. Sending the second arrow earlier cut the crossing from **0.8 to 0.6 game seconds**. Both players missed one scheduled decision after the crossing. Full-game qualification is pending. The previous flower trial tied the selected notebook on all three dates and missed its April improvement threshold. [Compare the games at 0.6 seconds](benchmarks/maze-retry-stairs/same-stairs.png) · [Original pictures and key receipts](benchmarks/maze-retry-stairs) · [Previous trial scores](benchmarks/maze-flower-response/selection.json)

## Strafing by a crate in Barnyard Brimstone

A step sideways moved a far pillar three pixels and a nearby crate edge 16 pixels. I gave SDCP the crate to steer by. It stepped right, measured the change and brought the tracked patch back within one pixel. Then it did the same from the left. I checked both returns against the crate edge in the original game pictures. [Watch both strafes](benchmarks/barnyard-navigation/crate-and-pillar/strafe.gif) · [Measurements and controls](benchmarks/barnyard-navigation/crate-and-pillar)

## Six moves for a battery that saved no charge

Two 220-second April practices scored 234 and 247. I checked whether the new battery rule earned the difference. On the 1,096 inputs the trial actually received, both notebooks issued **exactly the same controls**. The runs had missed different decisions. A separate Linux practice ran out of wall time at 195.2 seconds and both notebooks reproduced its 974 controls. [See both proposed changes](benchmarks/maze-battery-distance/short-decisions.png) · [Scores and delivery](benchmarks/maze-battery-distance/short-pair.json) · [Linux receipt](benchmarks/maze-battery-distance/linux-partial.json)

The April maze player walked six moves through a battery and reached the stairs with 47 charge. Two moves could have left it with the same 47. On another floor a longer walk picked up two flowers. The new trial skips the first detour and keeps the second in replay. Mac and Linux agree on its first changed arrow at 211.6 seconds. [Three measured routes](benchmarks/maze-battery-distance) · [Practice criteria](https://github.com/lucronn/sdcp/issues/33#issuecomment-7860277515)

## The maze player expected a flower on the stairs

On the fresh July board, both notebooks reached floor 49 with 73 food for **3,577 points**. The selected notebook delivered all 2,999 decisions. The trial missed five and its learned flower rule chose no arrows. The original score pictures match. [Compare the two July practices](benchmarks/maze-flower-response/july-score.json) · [See the score](benchmarks/maze-flower-response/july/pictures/651e6aaf1ba08d3bb23f8666d7208a69a0b389ab071bfbdbde72a1cc30f3da88.jpg)

The trial went left. The selected player went down. They rejoined **0.8 seconds later** and picked up the same flower at exactly **172.4 seconds**. The trial had learned from two flowers that moved onto open floor. This time it expected one to land on stairs. I checked 365 earlier flower moves. All landed on open floor. The full April practice scored **352** for the trial and **352** for the selected notebook. [Ten-minute score and delivery](benchmarks/maze-flower-response/april-score.json) · [See the fork and pickup](benchmarks/maze-flower-response/first-turn.png) · [Check the original game pictures and controls](benchmarks/maze-flower-response)

## The flower took a second arrow

The maze player stepped into an empty square where it had seen a flower arrive twice. The flower went the other way. **1.6 seconds later**, it was beside the player again. A new arrow collected it. The player reached the next floor with **36 charge instead of 31**, after an extra **2.4 seconds**. April’s peak stayed at 320 and September scored 1,504. I kept the selected notebook. [See the four game pictures](benchmarks/maze-flower-reserve/april-harvest.png) · [Both ten-minute games and replays](benchmarks/maze-flower-reserve)

## Remembering which arrow moved the flower

On two ten-minute maze boards, a nearby flower repeated its move on **171 of 171** visits with the same pictured approach and arrow. After a different arrow it repeated on **5 of 10**. I tested what the agent could learn from just the nearby player, flower and walls. It predicted the next square on **52 of 59** comparable moves. The new notebook completed a short Linux practice and is entered for three full-game dates. [All 59 forecasts](benchmarks/maze-flower-response/local-forecasts.json) · [Linux practice and selection criteria](benchmarks/maze-flower-response)

## Turning the camera in a browser FPS

I asked SDCP to turn until a brick wall moved 26 pixels left, then bring it back. It moved the wall **25 pixels** and returned to **the exact starting pixel** in 4.44 seconds. Its first attempt stopped when something bright crossed the wall. I changed the reader to wait for two clear views of the bricks before moving again. [Watch the turn](benchmarks/barnyard-navigation/camera-turn/turn.gif) · [Original game pictures and mouse movements](benchmarks/barnyard-navigation/camera-turn)

## Two missed catches in the maze

On two visits, a flower moved into the empty square on the player’s left. SDCP tried stepping there on the next two visits. Both times the flower moved down and the player missed. I checked **181 actual pickups** across two earlier full games. Every one came from pressing toward a flower already beside the player. The trial scored 320 in April and 1,504 in September. I kept the selected notebook. [See the moves](benchmarks/maze-flower-arrivals/september-step.png) · [Scores, controls and replay correction](benchmarks/maze-flower-arrivals)

## Three jumps in Barnyard Brimstone

SDCP pressed Space in Barnyard Brimstone. The nearby crate moved down **55 pixels** and the distant wall moved **15**. Both returned to their starting rows by **4.4 seconds** on the VM. With the keys released, the two landmarks stayed still throughout a separate 5.6-second trial. [Watch the jump](benchmarks/barnyard-navigation/arena-controls/jump.gif) · [Three jumps and two hands-off trials](benchmarks/barnyard-navigation/arena-controls)

## One charge short in the April maze

At the same fork, the maze agent twice predicted it would reach the stairs with 29 charge. Both times it did. On a retry it predicted 20, one short of what the next room needed. It collected two batteries and arrived with 35. That attempt rose from **140 to 320 points**. Its next retry started 38 seconds later, and the ten-minute best fell from **352 to 320**. I kept the selected notebook. [Compare every attempt](benchmarks/maze-charge-shortage/april-scores.png) · [Game pictures, recovered routes and full scores](benchmarks/maze-charge-shortage)

## The mouse pointer fooled the FPS tracker

SDCP stepped left in Barnyard Brimstone and reported zero movement. It was watching the pointer. Excluding the pointer revealed that the crate had moved **11 pixels**. In a fresh round, one right strafe and one left correction brought the crate’s edge back to the **same pixel**. The reverse trial lost sight of its landmark and stopped. [See the three game frames](benchmarks/barnyard-navigation/cursor-trial/crate-return.png) · [Replay the measurements](benchmarks/barnyard-navigation/cursor-trial)

## SDCP found its way back in a browser FPS

I opened Barnyard Brimstone on the VM and gave SDCP a crate to steer by. It stepped left and used the game picture to find its way back to within **one pixel** of its starting view. From the other direction it returned to the **same pixel**. I also kept the three attempts where the agent couldn’t get a stable reference and stayed put. [See both returns](benchmarks/barnyard-navigation/crate-return.png) · [Game, measurements and original crops](benchmarks/barnyard-navigation)

## When the maze agent needs the batteries

The agent learned from an earlier visit to the same room. It picked up both batteries in **1.6 seconds** and reached the next floor in **7.8**. The selected agent took **4.4** and **17.6**. Linux reproduced the shortcut. [Watch the two routes at game speed](benchmarks/maze-battery-pairs/both/route-replay.gif)

On the attempt that needed the charge, the new route raised the score from **140 to 300**. When the usual route had enough charge, the agent collected less food. April’s best stayed **352** for the selected agent against **304** for the corrected trial. Both scored **1,504** in September. I kept the selected agent. [Full games, the first trial’s distance error, and the next test](benchmarks/maze-battery-pairs)

## The maze agent found its way back to the stairs

The previous agent took nine arrows and 3.6 seconds to reach stairs two steps away. The new agent recognized the end of a route it had walked earlier. Two down arrows took 0.8 seconds and saved seven charge. Linux reproduced the finish. [See both paths](benchmarks/maze-rejoined-finish/finish.png)

That attempt rose from **117 to 143**. Over ten minutes April peaked at **247**, below the selected agent’s **352**. September scored **1,504**. I kept the selected agent. Its best April run ended one charge short of the nearest battery. [Full games and the next test](benchmarks/maze-rejoined-finish)

## The maze agent remembered 29 arrows

On a return visit to floor six, the agent collected three nutrients and reached the stairs with exactly the 35 charge it predicted. Its previous trial had arrived with 14. It issued the same 29 arrows as on its earlier visit, with one extra wait. Linux reproduced the result. [See the two routes](benchmarks/maze-long-crossings/route-comparison.png)

The full April game scored **270**, below the selected agent’s **352**. September tied at **1,504**. I kept the selected agent. On floor eight the experimental agent recognized the room, lost its place, and went left two steps from the stairs. Four pictures matched the earlier route again before it made that turn. [Full scores and the missed finish](benchmarks/maze-long-crossings)

## The maze agent remembered a flower

On its second visit to the same room, the agent repeated six moves that had worked earlier. It predicted it would reach the stairs with 17 charge. It arrived with 17 on both Mac and Linux. Taking the direct route had left it with 10. [Watch both visits side by side](benchmarks/maze-harvest-memory/harvest.gif)

That April attempt scored **285**, up from **126** for the current agent on the same attempt. Across the full ten minutes the current agent still won, **352 to 285**. The trial reached **1,600** on September to the current agent’s **1,504**, with three missed decisions and zero uses of the new memory. I kept the current agent. [Both games, original pictures and the 56-decision route it forgot](benchmarks/maze-harvest-memory)

## The short flower detour paid for itself

I tried saving enough charge for the next maze floor. The trial scored **224** on April to the selected notebook’s **352**. Both scored **1,504** on September. Both comparisons repeated, so I kept the selected notebook. [Scores, missed decisions and eight ten-minute games](benchmarks/maze-next-floor)

The trial gave up a flower on floor five that left the selected agent seven charge richer. A longer chase on floor eight cost two charge. On floor five, the agent had already seen all 600 tiles in the same arrangement and gained five charge by the exit. [See both detours](benchmarks/maze-next-floor/flower-detours.png) · [The earlier route](benchmarks/maze-next-floor/prior-visit.json)

## The April maze still peaks at 352 points

I ran the selected notebook for ten minutes. It matched the earlier reserve-aware notebook's 352 points on the same opening picture. On one retry, both agents chose left three steps from the stairs. The current agent did pick up another nutrient, then reached the next floor with one charge too little to cross it with power left. [The six attempts and the pictured choice](benchmarks/maze-reserves/current-april) · [Next maze experiment](https://github.com/lucronn/sdcp/issues/33)

## A generator paid for 26.6 seconds sooner

The Cavebots agent could afford a generator on its first visit. Reading the whole offer cut the time of payment from 62.2 seconds to 35.6. With that change the construction trial paid for five buildings in 90 seconds. The selected notebook paid for three and dug two more rocks. Every run showed the same 89 seconds of survival, so I kept the selected notebook. [See the offer, the payments and all four runs](benchmarks/cave-recipe)

## The robot checked a building it had already paid for

The Cavebots agent spent six stone on a generator. It read the balance as **10 → 12** and went back four times to inspect what it had bought. A trial read **18 → 12**, confirmed the payment in 0.4 seconds and made zero return visits. It paid for the next generator 1.2 seconds earlier. [See the original purchase](benchmarks/cave-building-spend/purchase.png)

The selected notebook still did more mining. In 90 seconds it finished with 12 digs and three buildings. The construction-only trial finished with nine digs and three buildings. At 35.2 seconds it could afford the third generator. The price was on the screen, but the agent missed the word “Generator” and bought it at 61.8 seconds. I kept the current notebook. [Game pictures and receipts](benchmarks/cave-building-spend) · [Selection criteria](https://github.com/lucronn/sdcp/issues/31)

## The same game picture took 747 ms, then 3.7 ms

The VPS reproduced all 129 pictures and moves leading up to a turn where the agent had missed four decisions. In the repeat the earlier picture was already decoded. Reading it took 0.003 ms. In a separate run three turns went missing while the prepared request waited 549 ms for the agent to start. [See the exact game picture and timings](benchmarks/flight-decode-wait)

I tested a fallback that reads the same picture without waiting for the background worker. It returned every move correctly. At the 95th percentile replies were 8% faster on Linux and 9% slower on the Mac, so I kept the current notebook. [Paired results and selection thresholds](benchmarks/flight-decode-wait/results.json) · [Timing issue](https://github.com/lucronn/sdcp/issues/22)

## The game waited after the agent finished

The VPS agent chose to wait in **2.8 ms**. It took another **165.3 ms** for the reply to reach the gateway client after the notebook handler returned. One race turn went missing. In Cavebots a **137.1 ms** delay came before the agent even started. The regular practice log now shows which part of a reply used the time. The VPS delivered 890 of 895 scheduled decisions. [Timing chart and game receipts](benchmarks/decision-timing/ordinary-practice)

## The iron balance was 13

I checked the part of the printed digit lost when the image was shrunk. Cavebots now has a reader that gets **101 of 104** labeled balances right, up from **48**. The three misses were all fives and sixes. [Read the game picture](benchmarks/cave-three-nine/selection/iron-reading.png)

In the fresh Mac game both notebooks made the same 299 moves. The VPS pair matched on 299 of 299 common turns. I selected the revised notebook and its practice reader on the Mac and the VPS. [Practice and selection](benchmarks/cave-three-nine/selection) · [Issue #20](https://github.com/lucronn/sdcp/issues/20)

## Reading the visible part of a pickup

The previous candidate mistook three partly hidden healing squares for debris. I taught it to look for the board edge or an orange obstacle beside the exposed blue. It recovered all three moves and the four points lost on the old course. It still ignored the 70 blue flecks left after collection. [See the four pictures](benchmarks/racing-pickup-edges/visible-pickups.png)

The revised racer scored **699 and 694** in two organizer practice runs. The parent scored **699 and 695**. Both finished all twelve generated courses, where the revised driver scored 2 more points in total. The original racer stays selected on Mac and on the VPS. [Runs and controls](benchmarks/racing-pickup-edges) · [Issue #30](https://github.com/lucronn/sdcp/issues/30)

## Blue fragments changed the driver’s next move

After collecting a healing square, the racer could steer toward the blue fragments it left behind. I filtered them out. On the same picture the current racer moved down for four frames and the candidate waited. Adding those 70 blue pixels back made the candidate move down again. [See what counted as a pickup](benchmarks/racing-pickups/pickups.png)

Across two seeded practice setups the current racer scored **702 and 691**. The candidate scored **704 and 693**. The openings matched across seeds. A separate generated course exposed a real pickup partly hidden by an obstacle. The filter missed it and lost four points. I kept the current racer on Mac and Linux. [Four practice runs and the three changed generated turns](benchmarks/racing-pickups) · [Issue #29](https://github.com/lucronn/sdcp/issues/29)

## An early racing lead disappears

I let the racer hold the scoring stripe with one row missing from its health bar. It led **47–45** after eight seconds. By 19 seconds its counter had read 94 on ten consecutive turns. The two-minute practice race ended **700–686** in favor of the current racer. Both answered all 599 turns. [See the cars and the score gap](benchmarks/racing-reserve/stripe.png)

The candidate won eight of 12 generated courses and gained 30 points across them. I kept the current racer on both machines after checking the organizer run. [Game pictures, controls and scores](benchmarks/racing-reserve) · [Issue #28](https://github.com/lucronn/sdcp/issues/28)

## Less CPU for the same 16 maze moves

The maze agent now has a candidate reader that reuses a filtered section when every source pixel contributing to it is unchanged. On 16 saved pictures, total decision CPU fell from **281 to 159 ms on the VPS** and **119 to 71 ms on Mac**. The full agent made the same moves. Across another check of 285 observations per host, every resized board matched a fresh resize. [Original frame and timings](benchmarks/maze-exact-reuse/selected-notebook/opening-cpu.png)

Both notebooks reached floor 6 and scored **72** in the fresh 48-second maze on each host. On the VPS, all 239 pictures and controls matched. Median decision CPU fell from 13.0 to 8.8 ms. On Mac the candidate received 238 and the selected notebook received 239. The candidate took 0.09 ms to choose to wait on the critical turn. The full reply took 162 ms. I kept the current notebook on both hosts. [Game journals and selection checks](benchmarks/maze-exact-reuse/selected-notebook) · [Issue #22](https://github.com/lucronn/sdcp/issues/22)

The independent four-game runs each delivered **596 of 596 turns** with zero action errors. The candidate passed 342 project tests on Mac and 282 on Linux. [Mac circuit](benchmarks/maze-exact-reuse/selected-notebook/games/mac-circuit.json.gz) · [Linux circuit](benchmarks/maze-exact-reuse/selected-notebook/games/linux-circuit.json.gz)

## The maze gets its next picture in time

The practice gateway was copying the game pictures through several messages before it could send a move request. I changed it to write each picture directly into the outgoing message. In a VPS maze, median CPU to prepare a request fell from **4.42 ms to 0.77 ms**. On one shared picture both agents chose to wait. Preparation took **118 ms** with the previous builder and **5.8 ms** with the new one. Both waited 52 ms for the reply. Only the new run received the next scheduled turn. [See the game picture and timings](benchmarks/decision-timing/race-request-preparation/picture-strips)

The revised practice gateway delivered **895 of 895** decisions on the VPS. The four short games tied their previous results. On 32 archived race requests and 12 new samples from all four games, both builders produced the organizer’s exact bytes. [Game receipts and qualification](benchmarks/decision-timing/race-request-preparation/picture-strips/results.json) · [Timing investigation](https://github.com/lucronn/sdcp/issues/22)

Both machines now use the revision with the practice option `--reuse-tool-catalog`. A subsequent nine-second maze delivered 44 of 44 turns on Mac and 43 on the VPS. The VPS agent spent 148 ms choosing a move that had taken it 21 ms on the same picture earlier. [Pictures leading up to the late move](benchmarks/decision-timing/race-request-preparation/picture-strips/linux-maze-opening.tar.gz)

## Why a 155 ms reply missed a 200 ms turn

The maze asks for a move every 200 ms. On six late replies, the game had already advanced one frame when it handed over the picture. That left **150 ms** to get the reply back. The practice report now uses the organizer’s receipts to tell how many decision points the game had rendered and how many more it counted from elapsed time. All eight missed turns in the earlier VPS run came from that second count. [See where the time went](benchmarks/decision-timing/decision-grid/late-replies.png) · [Frame receipts](benchmarks/decision-timing/decision-grid)

In a fresh VPS comparison, both versions saw the same image and chose to wait. The stock reply took **742 ms**. Reusing the descriptions of the available controls took **44 ms** on that turn. Their median times were both about 27 ms. The stock game scored 66 and missed four turns. Reuse scored 72 and delivered all 239. On Mac, all 239 pictures and moves matched and both games scored 72. [Four game journals](benchmarks/decision-timing/decision-grid/games) · [Issue #22](https://github.com/lucronn/sdcp/issues/22)

In the longer stock check, the VPS delivered **888 of 895** turns. The race and maze had all their turns. CaveBots missed three and Asteroid Capitalist missed four. A separate one-minute CaveBots game delivered all 299. All seven misses came from the organizer’s elapsed-time rule. [Linux qualification](benchmarks/decision-timing/decision-grid/qualification.json)

## The staircase update is in the competition notebook

My maze agent reached floor 17 with 0.4 seconds left in a two-minute game. The previous notebook reached floor 16. The score went from **384 to 408**. On a second maze, both scored **450**. Across the two layouts the update took all eight matched staircases in **0.6 seconds** each, down from **0.8**. [See both notebooks at the same game clock](benchmarks/maze-start-and-stairs/september.png) · [Four full games](benchmarks/maze-start-and-stairs) · [Issue #27](https://github.com/lucronn/sdcp/issues/27)

This version kept the faster start-screen reader. Mac and VPS each delivered **296 of 296** turns in the four-game check, so I selected the combined notebook on both. In a longer follow-up both used the new staircase move. Mac delivered 239 of 239 turns. The VPS delivered 231 of 239 while it was also showing a live desktop demo. [Release checks](benchmarks/maze-start-and-stairs/outcome.json) · [Installed games and missing turns](benchmarks/maze-start-and-stairs/installed.json)

## Reading the start prompt before the maze

The Blarglike opening asks for any key. My agent read all 600 tiles before pressing Space. Checking two lines of print brought the first Linux decision down from 34 to 10 ms. Some work moved to the second picture. Through the first playable move, median CPU went from 278 to 269 ms on Linux and from 134 to 132 ms on Mac. Across two dates on both hosts, all 596 matched pictures produced identical moves and the practice scores tied. [See the two lines it reads](benchmarks/maze-title-screen/opening.png) · [Dated games and callback timings](benchmarks/maze-title-screen) · [Issue #26](https://github.com/lucronn/sdcp/issues/26)

I selected the new competition notebook on both machines after each delivered all 296 turns in the four-game check. In the March Mac game, the organizer recorded the start key one game frame earlier. [Selection and four-game receipts](benchmarks/maze-title-screen/selection.json) · [Installed notebook checks](benchmarks/maze-title-screen/installed.json)

## Taking the stairs one turn earlier

The maze agent could see the stairs two moves away. It still waited between arrows. I let it send the second arrow once the game acknowledged the first and checked its arrival from the next two pictures. It took all six matched staircases in **0.6 seconds**, down from **0.8**. The March score rose from **384 to 408**. June stayed at **312**. [See both agents at the stairs](benchmarks/maze-stair-arrivals/stairs.png) · [Practice games and checks](benchmarks/maze-stair-arrivals) · [Issue #25](https://github.com/lucronn/sdcp/issues/25)

On an August maze I set aside before testing, the trial took a seventh staircase 0.2 seconds sooner and tied at 391 points. The Mac kept all 296 turns in the four-game check. The Linux VM missed one maze turn and eight in Asteroid Capitalist. I kept the previous notebook selected. [August games](benchmarks/maze-stair-arrivals/holdout.json) · [VPS and Mac checks](benchmarks/maze-stair-arrivals/circuits.json)

## A battery message looked like a wall

The maze printed “+5 Battery” over a floor tile. My agent read it as a wall. I taught the reader to check the part of the tile still visible under the letters. In a two-minute March game it recovered the floor on eight turns and reached the next floor 0.2 seconds sooner. The score stayed at **384**. The June game tied at **312**, with all 599 moves identical. The old pickup check now verifies all three battery pickups, including the one where charge went from 37 to 42. [Original game pictures](benchmarks/maze-adjacent-batteries/pickup-message.png) · [Games and installed readers](benchmarks/maze-pickup-text) · [Issue #24](https://github.com/lucronn/sdcp/issues/24)

I held the player beside the stairs to see how long the pickup text lasted. The first reader gave up on the tile after eight turns. The selected version keeps checking the pixels and recovered the floor on all 13. One step cleared the text and exposed exactly the floor we had seen before. Both versions made the same 1,198 moves in the two scored games. [See the tile before, during and after the message](benchmarks/maze-pickup-text/standing-text/floor-under-text.png) · [Final notebook and checks](benchmarks/maze-pickup-text/standing-text)

## Taking the battery beside the player

The maze agent walked past a battery on floor 6. I tried the other arrow. On the same picture, the selected agent went up and its charge fell from 20 to 19. The trial turned right and reached 25. It arrived on the next floor 1.2 seconds earlier and scored **408 instead of 384** over two minutes. The June maze tied at **312**. The combined gain was **3.45%**, below my 5% selection threshold. [See both moves on the original screen](benchmarks/maze-adjacent-batteries/pickup.png) · [Four complete games](benchmarks/maze-adjacent-batteries) · [Issue #23](https://github.com/lucronn/sdcp/issues/23)

## The maze finished resizing before the delay

I timed the maze reader while the selected agent played. The Mac and Linux VM each received all 149 maze turns and reached 35 points on floor 5. On the Linux VM, one turn used 110 ms of CPU. The two image resizes took 9 ms. In a separate run, a line-by-line clock caught 86 ms between the resize function's return event and the caller getting the image back. Linux charged 85.5 ms of that interval to kernel work. [Original turns, pictures and clocks](benchmarks/decision-timing/live-maze-reader) · [Issue #22](https://github.com/lucronn/sdcp/issues/22)

I tried keeping two image buffers for reuse. The agent made the same 100 replay moves. Five moves took 1.9% more CPU on Mac and 4.7% more on Linux. I kept the default. [Allocator comparison](benchmarks/decision-timing/live-maze-reader#trying-two-reusable-image-blocks)

## The car already knew its controls

The racing gateway was serializing the same list of controls five times a second. I added a local practice switch to reuse it. Median preparation CPU fell from 1.48 to 0.73 ms on Mac and from 1.38 to 0.71 ms on Linux. Across four races, all 596 outgoing requests matched a fresh stock rebuild. Both drivers made the same 149 moves and scored 169 in each comparison. The median reply arrived about half a millisecond sooner. The 95th-percentile reply took slightly longer on both machines. [Races, CPU measurements and the switch](benchmarks/decision-timing/race-request-preparation) · [Issue #22](https://github.com/lucronn/sdcp/issues/22)

The installed switch also ran all four games. Linux still missed one racing decision and two maze decisions. In one maze turn the agent itself used 144 ms of CPU. An earlier run of the same notebook used 43 ms on the same fifth picture, after the same four opening pictures and moves. [Original pictures and timings](benchmarks/decision-timing/race-request-preparation#all-four-games-with-the-installed-switch)

## Seven racing pictures went missing before the agent got a turn

I put a clock on both sides of the practice gateway. In one Linux race, preparing a request took **1.425 seconds**. The agent needed **12 milliseconds** to decide. By the next picture, seven turns had gone by. A normal request on that machine took 1.46 milliseconds to prepare. [Both races and the timing breakdown](benchmarks/decision-timing/rpc-boundaries).

## The maze kept its stairs

I kept the full-size picture and stopped resizing the parts that hadn't changed. On a typical turn, only 3.1% of the board needed the filter again. The Linux reader went from 12.67 ms to 7.44 ms of CPU per changed picture. All 269 test observations produced the same pixels on both machines. [See where the work went](benchmarks/maze-exact-reuse).

I played the same two-minute maze with both notebooks. Same 599 pictures, same 599 moves, same 156 points on floor 13. Agent CPU fell from 3.26 to 2.46 seconds. The candidate missed one racing decision on Linux, so I kept the previous notebook selected. [Score picture and all eight short game runs](benchmarks/maze-exact-reuse#playing-the-same-maze-twice).

## The maze lost its stairs

I tried reading maze pictures at half size. On floor 36 it turned the stairs into a wall. Same on floor 6. The HUD survived all 119 checks, but eight boards changed, so I kept the existing reader. [See both pictures and reproduce the eight differences](benchmarks/maze-board-scale).

## Getting 239 out of 239

Cavebots showed 239 iron. My agent read 298. My first fix got it to 238. I went back to the original pixels and taught the reader to check where each digit opens. That also fixed the 32 pictures where it had insisted 13 was 19. On a 35-counter review sheet, accuracy went from 30 correct to 33. [See the actual counters and both fixes](benchmarks/cave-three-nine) · [Issue #20](https://github.com/lucronn/sdcp/issues/20).

In ten minutes, the fix changed 242 balance checks and zero moves. Both notebooks dug 46 blocks and built ten buildings. Linux also exposed a slow turn where 125 ms went into preparing the request and 2.6 ms went into the decision. I’m tracking those times separately. [Game decisions and timings](benchmarks/cave-three-nine/practice-results.json) · [Linux issue](https://github.com/lucronn/sdcp/issues/22).

## Five digs and a building were missing from the count

The Cavebots recorder read 18 stone as 10. When a smelter cost five and the screen showed 13, the numbers made no sense to the recorder. I fixed the digit read and made the recorder check every input receipt leading up to the purchase. In a fresh ten-minute game it counted **46 digs and ten buildings**, up from 41 and nine. All 2,999 moves and all 2,999 game pictures matched the earlier run. [See the purchase and replay the checks](benchmarks/cave-practice-readback) · [Issue #21](https://github.com/lucronn/sdcp/issues/21).

## Cavebots spent less time rereading the same three numbers

I kept the last strip of counter pixels. On 768 original game pictures, the agent made every move the same way and used **8.3% less decision CPU on Mac and 11.7% less on Linux**. The selected notebook also played all four public games on both machines. In two full ten-minute Cavebots runs it reproduced every one of the previous notebook’s 2,999 pictures and moves, including 46 digs and ten buildings. The comparison caught an old reading error. The game shows 13 iron and both versions read 19. [See the two game frames and check the measurements](benchmarks/cave-counter-reuse) · [Issue #19](https://github.com/lucronn/sdcp/issues/19)

## How long did the agent actually spend deciding?

Cavebots once missed a picture after the Linux practice gateway took 159 ms to return a move. That recording had one clock for the whole trip. I added a clock inside the agent. On a fresh Linux run, the slowest reply took **37.0 ms**, including **4.2 ms** in the agent. All 149 pictures arrived. On the Mac, switching the timer on produced the same 149 pictures and moves as the control. The cause of the old delay is still open. [Check the original timings](benchmarks/decision-timing) · [Issue #18](https://github.com/lucronn/sdcp/issues/18)

## A full-health car stayed on the scoring stripe longer

In a ten-minute Off Line race, the new driver scored **3,537**, up from **3,490**. It left the green stripe in 49 pictures, down from 88. Both notebooks received all 2,999 decisions. The new driver also scored 700 to 681 in two minutes and won all 12 generated courses. I selected it on the Mac and Linux VM. [Watch the first obstacle](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/racing-health.mp4) · [Scores throughout the ten minutes](benchmarks/racing-health/score-history.png) · [Original controls, pictures and results](benchmarks/racing-health) · [Issue #17](https://github.com/lucronn/sdcp/issues/17)

## The racing screen said 167. The score file said zero.

The public game kit omits the score readers. The practice report now shows when the gateway had a reading. I also tested the selected notebook in both supported Linux input layouts. Each ordinary save produced the expected placeholder. In a separate process the stock gateway ran a 30-second race, accepted 149 decisions and wrote a named game row. A hosted Kaggle rerun is still needed for a leaderboard score. [Check the files and the racing picture](benchmarks/submission-output) · [Issue #16](https://github.com/lucronn/sdcp/issues/16)

## The contest notebook starts almost a second sooner on Linux

The notebook used to compile six helpers one after the other. I let three build at once. Median startup went from **3.42 s to 2.45 s on the four-vCPU Linux VM** and **1.17 s to 0.71 s on the Mac**. The new package started faster in all twelve matched pairs. In four Off Line practice races, each version made the same 149 decisions as its counterpart and scored 167 on screen. I selected the new notebook on both machines. [Run the checks](benchmarks/notebook-startup) · [Issue #15](https://github.com/lucronn/sdcp/issues/15)

## Reading the held key made the ship easier to track

Across three one-minute Asteroid Capitalist games, knowing which key had reached the game cut the median position error from **5.0 to 1.7 pixels** on the original agent’s runs. I then let the new rule steer. It won two games on cash, but the third cost it the lead. Total earnings fell from **3,120 to 3,050** and remaining ships fell from **19 to 17**. I kept the original notebook. [Watch the two forecasts on the same ship](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/held-flight-motion.mp4) · [Recheck the six games](benchmarks/held-flight) · [Issue #14](https://github.com/lucronn/sdcp/issues/14)

## A newer picture made the ship steer worse

I tested how much of the ship’s recent movement to use for steering. Across three matched Asteroid Capitalist games, the 200 ms rule earned **$3,320** and finished with **19 ships** left across the runs. The 100 ms rule earned **$2,810** and kept **13 ships**. The original won all three.

At 1.4 seconds in the first game, both versions saw exactly the same pictures. The ship moved seven pixels left and seven up in the next picture. The 200 ms estimate got both right. The shorter estimate predicted six in each direction and kept the up key pressed. I kept the original steering rule. [Watch the synchronized replay](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/intermediate-ship-movement.mp4) · [Recheck all 1,406 position comparisons](benchmarks/ship-motion) · [Selection rule and results](https://github.com/lucronn/sdcp/issues/13)

## Watching the VM play Freedoom

I put Freedoom Phase 2 on the Linux desktop and let SDCP walk. One forward key press changed 95% of a small patch of the room. The browser received three different views of that patch in 1.62 seconds. The recorded excerpt shows the agent approach a doorway and turn. [Watch 11 seconds](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/freedoom-live-excerpt.mp4) · [See the input and screen measurements](benchmarks/live-viewer)

The competition practice viewer also had a bug. A dead agent could look live indefinitely. Chrome now needs two advancing observations from the same run before it says “Live.” When I froze the feed, the label expired in 4.00 seconds. [Browser test and organizer practice run](benchmarks/live-viewer) · [Issue #12](https://github.com/lucronn/sdcp/issues/12)

## Restarting while GPT is busy

On course A, GPT’s first reply took **67.2 seconds**. The race lasted 60 seconds. The car reached the finish at 8.25 seconds and stayed there. With the local restart enabled, it got back on the road eight times on that course. Both versions peaked at 46 points.

| Six one-minute races | GPT restart | Local restart + GPT | Competition notebook |
| --- | ---: | ---: | ---: |
| Course A peak | 46 | 46 | 346 |
| Course B peak | 63 | 46 | 346 |
| Mean finish-to-road wait, capped at 4 s | 3.36 s | 0.37 s | No finishes |
| Finishes that returned to the road | 2 of 4 | 17 of 17 | No finishes |
| Model calls during play | 17 | 30 | 0 |
| Accepted inputs other than skip | 8 | 31 | 124 |

The course B peak fell from 63 to 46, so I kept the local restart experimental. The offline notebook scored 346 on each course and remains the competition version. The offline runs shared 873 of 1,200 exact pictures and 298 of 299 choices. The seed change gave this notebook two very similar drives.

[Watch all six races in 2:06](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/restarting-a-race.mp4) · [Original pictures, model replies and controls](benchmarks/race-local-restart) · [Selection rule recorded before the races](https://github.com/lucronn/sdcp/issues/11#issuecomment-7833629782)

## When GPT steered on the finish screen

In the first intercepted reply, GPT saw the road at 5s. At 6s the latest two pictures both showed a 27-point finish. The driver discarded the arrow and asked GPT for a new move. In another attempt, the game stayed on an 85-point finish for **25.35 seconds**. The offline notebook chose Space on the same original picture. The hosted driver was still waiting.

The guard discarded **2** steering replies on confirmed finish screens. Stale steering reached the game 2 times with the guard switched off and 0 with it on. Mean time back to the road was **2.96 seconds** and **2.34 seconds**, respectively, using the four-second cap. Course B fell from 91 points to 46, so the candidate stays in the practice driver.

| One-minute practice race | Forward reply | Check for a finish |
| --- | ---: | ---: |
| Course A peak | 78 | 85 |
| Course B peak | 91 | 46 |

[Watch the full 2:12 comparison](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/racing-progress-full.mp4) · [See the six-second interception](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/finish-before-steering.mp4) · [See the measurements and original game frames](benchmarks/race-reply-window) · [Next experiment](https://github.com/lucronn/sdcp/issues/11)

## What faster replies did in eight races

On **9 new pictures** taken from live driving, GPT returned a valid move within 1.5 seconds on **2/9** screenshot turns and **7/9** turns with SDCP road measurements. Median response time was 2.12 and 1.19 seconds, respectively. All nine pictures came from the first course. [Inspect all nine turns and change the deadline](https://lucronn.github.io/sdcp/road-test/?sample=fresh#turn-9)

| One-minute race | Screenshot peak | SDCP peak |
| --- | ---: | ---: |
| Seed A, pair 1 | 83 | 84 |
| Seed A, pair 2 | 46 | 23 |
| Seed B, pair 1 | 64 | 46 |
| Seed B, pair 2 | 81 | 84 |

Across four pairs the screenshot scores totaled **274** and the SDCP scores totaled **237**. Each won two pairs. SDCP scored fewer points on both courses.

The game accepted legal replies after a median of 1.8 seconds with screenshots and 0.8 seconds with SDCP. One SDCP reply took 95.9 seconds. The race gave it 60. [Watch the 20-second comparison](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/held-out-racing.mp4) · [Original pictures, timings and replays](benchmarks/held-out-racing) · [Next experiment](https://github.com/lucronn/sdcp/issues/10)

## Reading 57 got the robot moving again

The previous reader could stare at 57 stone for over a minute. The game had even written it down. The old version of this driver last acted at **502.2 seconds**. The revised version clicked a tile at **517.8**. Stone rose from **57 to 58**, and the tile stayed changed on the next picture, at 520.0 seconds.

![Three original game pictures showing a dig, a changed tile, and the higher stone balance](benchmarks/cavebots/touching-digits/resumed-dig.png)

| Ten minutes on the same cave | Verified digs | Buildings | Digs after its previous last input |
| --- | ---: | ---: | ---: |
| Previous notebook | 41 | 9 | 0 |
| Previous + touching digits | 46 | 10 | 5 |
| Two-picture digs + touching digits | 92 | 7 | 18 |
| Two-picture digs + corrected 8 + touching digits | 107 | 8 | 16 |

I installed the counter fix. It made five more verified digs after the old notebook stopped. At 562.0 seconds it bought another smelter, taking the stone balance from 64 to 59. The 107-dig version built eight structures, one short of the nine required to replace the previous notebook. The unchanged notebook reproduced all 2,999 pictures and moves from its earlier run. Reading its final 57 correctly recovered one old dig, which brought the baseline from 40 to 41. All four runs use that same scoring method.

All **11,996 scheduled pictures** arrived, with zero game or input errors. Every run recorded at least 599 seconds of continuous battle. The practice gateway supplied no competition score. Two earlier attempts missed observations. The first baseline missed 3 pictures and the first corrected-8 run missed 1. I repeated both ten-minute runs with the same frozen notebooks and seed. The public ledger keeps both incomplete attempts. [Pictures, code and selection rules](benchmarks/cavebots/touching-digits) · [Complete results](benchmarks/cavebots/touching-digits/results.json) · [Next driving test](https://github.com/lucronn/sdcp/issues/9)

## Buying the smelter before the agent clicks away

At 250.4 seconds, a smelter cost three energy and the robot had one. At 250.6 it had five. The old notebook clicked another rock. On the identical picture, the revised notebook bought the smelter. The game deducted three energy, two iron and five stone by 251.0 seconds. All earlier pictures and moves matched.

![Original pictures of energy, iron and stone before and after the purchase](benchmarks/cavebots/refills/purchase.png)

| Ten minutes on the same cave | Verified digs | Buildings | Ambiguous clicks | Verified refill purchases |
| --- | ---: | ---: | ---: | ---: |
| Previous notebook | 40 | 9 | 53 | 0 |
| Previous + refill check | 40 | 9 | 53 | 0 |
| Two-picture digs + refill check | 73 | 7 | 6 | 1 |
| Two-picture digs + corrected counter + refill check | 90 | 8 | 4 | 0 |

The notebook that bought the smelter went from **68 to 73 verified digs** and from **5 to 7 buildings** against its own previous run. I kept the previous notebook. To ship, a trial needed a verified refill purchase, more than 40 digs and at least 9 buildings. Adding the refill check never changed a move in 2 of the three policy variants. All **11,996 scheduled observations** arrived with zero game or input errors. Each notebook showed at least 599 seconds of uninterrupted battle. These are local practice measurements. [Originals and replay instructions](benchmarks/cavebots/refills) · [All four results](benchmarks/cavebots/refills/results.json) · [Experiment tracker](https://github.com/lucronn/sdcp/issues/7)

The smelter trial’s last input came at 550.4 seconds. The remaining 49.4 seconds included 244 pictures where the stone counter visibly read 57 and the reader returned no value. [Final picture](benchmarks/cavebots/refills/confirm/terminal.jpg) · [Next experiment](https://github.com/lucronn/sdcp/issues/8)

## One more picture after a dig

The mining agent used to click another rock on the first picture that showed it had collected stone. I tried waiting one more picture, 0.2 game seconds. I also tested a reader that could tell 18 from 10.

| Ten minutes on the same cave | Verified digs | Verified buildings | Ambiguous clicks |
| --- | ---: | ---: | ---: |
| Previous notebook | 40 | 9 | 53 |
| Wait one picture | 68 | 5 | 5 |
| Wait and fix the stone counter | 90 | 8 | 4 |

I kept the previous notebook. Both trials verified more digs, but neither matched its 9 buildings. I set the rule before the runs. A trial had to verify more excavations, preserve construction and see every scheduled observation without errors. Across the three runs all **8,997 decisions** arrived. The local gateway supplied no competition score. [Replay all three notebooks’ decisions](benchmarks/cavebots/reconciliation) · [Selection and counts](benchmarks/cavebots/reconciliation/decision.json)

In one dig, the screen showed 17 stone, then 18 twice. Fixing the counter let the notebook make its next move **five game seconds sooner**. The selected notebook also ran all four public games in sequence for 24 seconds each, with 119 observations per game. [Three original pictures](benchmarks/cavebots/reconciliation/changed-counter) · [Four-game check](benchmarks/cavebots/reconciliation/four-game) · [Next experiment](https://github.com/lucronn/sdcp/issues/7)

## What happened to 66 unaccounted-for mining clicks

I went back through all 115 clicks from the mining demo. Of the 66 that had no result, the game rejected nine and the robot dug four. In those four, my reader mistook an 8 for a 0. A second reader checked every stone balance against the original pictures.

That brings the verified dig count from **36 to 40**. Of the 53 clicks still unresolved, 42 first showed a changed tile and more stone just as the agent issued its next input. The resulting trial is measured above. [Check all 115 decisions](benchmarks/cavebots/reconciliation/historical-mac/clicks.csv) · [See the four recovered digs](benchmarks/cavebots/reconciliation/originals) · [Linux cross-check](benchmarks/cavebots/reconciliation/digit-check)

![Game pictures show the stone balance at 17, then 18 twice after a dig.](benchmarks/cavebots/reconciliation/one-dig.png)

## Testing the learned budgets on fresh mazes

I picked two fresh maze dates before playing them. On March 11, both notebooks scored **3,848 on floor 52**. Every picture and move matched. Their retries ended six floors before the first room where the learned battery budget could help. That triggered the second date.

| Ten minutes per notebook | Previous best | Learned reserves | Deepest floor |
| --- | ---: | ---: | ---: |
| March 11 | 3,848 | 3,848 | 52 in both |
| March 12 | 360 | **627** | 15 → 19 |

On March 12, the first different move got the revised agent to the next floor **6.6 seconds sooner** with the same charge and one fewer nutrient. That attempt finished five points behind. The higher scores came on later retries. The revised notebook remains selected. All **11,996 scheduled observations** arrived across the four local practice runs. [Every attempt, score chart and original picture](benchmarks/fresh-maze) · [Public experiment](https://github.com/lucronn/sdcp/issues/5)

## Learning how much battery to save

The April maze agent used to enter floor 14 with four moves left and a battery twelve steps away. On a retry it arrived with **15**, collected the battery and reached floor 15. A later attempt reached floor 16.

[![Two visits to the same April maze room, with the first battery depleted on the left and the retry on floor 15 on the right.](media/learned-maze-reserves.jpg)](https://github.com/lucronn/sdcp/releases/download/maze-reserve-learning/april.mp4)

The agent looks back through the rooms it crossed before dying. On seeing the same room again, it can save charge for the following room or collect more food before leaving. On the September layout, its second attempt carried 28 charges into the room that had stopped its first attempt.

| Public maze · ten minutes per notebook | Previous best | Learned reserves | Deepest floor |
| --- | ---: | ---: | ---: |
| April 17 | 252 | **352** | 14 → 16 |
| September 16 | 264 | **1,504** | 12 → 32 |

I selected the new notebook. The four runs recorded all **11,996 scheduled decisions**. The replay check reads the original pictures for the reported pickups, crossings and score peaks. Scores come from the local practice HUD. [April replay](https://github.com/lucronn/sdcp/releases/download/maze-reserve-learning/april.mp4) · [September replay](https://github.com/lucronn/sdcp/releases/download/maze-reserve-learning/september.mp4) · [Reproduce the comparison](benchmarks/maze-reserves) · [Next maze](https://github.com/lucronn/sdcp/issues/5)

## Why the maze agent stopped on floor 14

The maze agent entered floor 14 with **2–4 charges** on four attempts. The nearest battery was **12 steps** away. Replaying all 2,999 decisions reproduced the original April pictures and moves.

![The original maze with the shortest walk to a battery marked. Four moves were available. The route takes twelve.](media/maze-battery.png)

I tried collecting a nearby flower before taking the stairs on a retry. Flowers add food and recharge the battery. The trial arrived on floor 14 with **4, 4, 7 and 8 charges**.

| Ten minutes per version | Selected notebook | Trial | Deepest floor |
| --- | ---: | ---: | --- |
| April 17 | 252 points | **266 points** | 14 in both |
| September 16 | 264 points | 264 points | 12 in both |

I kept the selected notebook. The target was floor 15 in April, and the September trial missed one of 2,999 scheduled observations. The next experiment is to save enough energy in earlier rooms to reach the first battery. [Original pictures and replay instructions](benchmarks/maze-exits) · [Next experiment](https://github.com/lucronn/sdcp/issues/4)

## When the rock was out of reach

Both Cavebots agents clicked the same rock. The game printed a warning. Once the updated agent saw it twice, it picked another block. The next dig started **1.2 seconds** after the first click. The previous agent took **7.2 seconds** to start digging that same block. Both collected one stone.

| Ten minutes on the same starting cave | Previous | Reads the warning |
| --- | ---: | ---: |
| Digs with a pictured change and a confirmed increase in stone | 13 | 36 |
| Failed repeat clicks on unchanged blocks | 62 | 8 |
| Clicks whose outcome stayed ambiguous | 26 | 66 |
| Clicks still pending at the time limit | 1 | 0 |

The comparison counts a dig when the game accepts the click, the block changes and two pictures in a row show the higher stone balance. The ledger covers all 219 dig clicks in the two Mac runs. [22-second replay](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/cavebots-next-dig.mp4) · [Every dig click](benchmarks/cavebots/dig-attempts.csv) · [Previous agent's next dig](benchmarks/cavebots/mac-control-next-dig.png) · [Updated agent's next dig](benchmarks/cavebots/mac-printed-next-dig.png)

The first pass traced nine ambiguous clicks to the game printing “Unreachable block” twice before another input. A separate Linux run had two more. Reading the full-size stone counter later recovered four excavations. [Warning crops and receipts](benchmarks/cavebots/warnings) · [Full investigation](#what-happened-to-66-unaccounted-for-mining-clicks)

## One notebook, four full games

I gave the selected notebook ten minutes per game. It made **11,995 decisions** across four independent runs. The short integration test also played all four games in sequence through one notebook server.

| Public practice game | What I could verify |
| --- | --- |
| Asteroid Capitalist | **$10,540** across five attempts. Four end cards showed $3,150, $2,340, $2,450 and $2,070. The fifth attempt had $530 when time expired. |
| Blarglike | **252 points** on the April 17 maze. The best picture shows floor 14 and 18 nutrients. The battery ran out there in four attempts. [Depletion picture](benchmarks/four-games/pictures/7f71e248e27ff4ed67b92885fa5fe23b94a47051efc1b15c936e41192fa6955b.jpg) · [Battery investigation](https://github.com/lucronn/sdcp/issues/3) |
| Cavebots | **At least 599 seconds** of uninterrupted battle on screen, from 0.8 to 599.8 seconds. |
| Off Line | **3,490 points** on the driving HUD. One scheduled observation was missing during the ten minutes. |

Each game uses its own units. Kaggle’s local gateway withheld the raw competition scores. A separate OCR reader confirmed the five flight amounts, the maze score and the racing score from the original pictures. [Results and picture references](benchmarks/four-games/results.json) · [Decision readings](benchmarks/four-games/readings.csv.gz) · [Independent OCR reads](benchmarks/four-games/independent-ocr.json)

I also fixed what happened when the best race came first. In the archived side-by-side demo, the agent scored **46 at 8.4 seconds**. The final driving screen showed **44**. The last result card said **45**, with **46** listed as the high score. The recorder now saves the actual scoring event. [Original 46-point finish](benchmarks/four-games/earlier-race/peak.jpg) · [Final driving screen](benchmarks/four-games/earlier-race/last-hud.jpg) · [Final result card](benchmarks/four-games/earlier-race/last-card.jpg)

With Pillow installed, run `python3 benchmarks/four-games/check.py` to recalculate the four outcomes, verify the picture hashes and read the racing scores directly from their pixels.

## Room memory passed its independent test

On the September practice maze, each notebook played ten minutes and started six attempts. Both reached **264** overall. After two verified restarts, the best score rose from **216 to 228** with room memory, a **5.6% improvement**. Before running the test, I set the bar at a 5% retry improvement with no loss in the overall peak. I selected the room-memory notebook for local competition practice. [Test and release criteria](https://github.com/lucronn/sdcp/issues/1)

The first 1,194 decisions matched. At 239 seconds, the trial pressed left while the old notebook waited. Both entered that room with 44 battery and collected three nutrients. The original left with 42 battery and the trial with 46. Across both runs, I replayed all 5,998 decisions from the original screenshots. [Scores and picture hashes](benchmarks/maze-attempts.csv) · [Original peak pictures](benchmarks/maze-peaks)

![Highest visible score on each of the six attempts for the existing and room-memory notebooks](benchmarks/maze-attempts.png)

Run `python3 benchmarks/check_maze.py` to check the restart sequence, the peak-picture hashes and the overall and retry scores.

## First room-memory trial

I tested whether the agent could use what happened on its last visit to a room. On the October practice maze, its best score in ten minutes went from **110 to 192**. On the August maze, both versions scored **1,350** in four minutes and made the same 1,199 moves. The August run never restarted, so it couldn’t test the feature I was trying to measure. [See both routes through the first affected room](media/maze-room.png)

I kept the existing notebook selected at that point and chose the order of the independent mazes before playing.

## A model drives with two ways of seeing

I measured model latency on twelve identical pictures, then let both drivers race for a minute at a time. SDCP cut the median wait for a move from **1.83 s to 1.08 s**. The live scores were **46–80** and **85–84**, with the screenshot driver listed first. Each driver won once. [Watch the race](https://github.com/lucronn/sdcp/releases/download/race-comparison/same-model-race.mp4) · [Check the data](benchmarks/matched-turns.csv)

## Racing the quickest model from a 12-model trial

I timed 12 models on the same five race pictures, then gave the fastest three seven new pictures. GPT-6.2 Sol had the shortest median wait in the final. On one practice track it scored **85 and 87** in two one-minute races. My local SDCP driver scored **346 both times**. A move took a median **1.99 seconds** for the hosted model, including the network, and **3 milliseconds** for the local driver. [Watch the 24-second comparison](media/practice-demos/vision-agent-race/speed-trial/speed-trial.mp4) · [Full race 1](media/practice-demos/vision-agent-race/speed-trial/race-1.mp4) · [Full race 2](media/practice-demos/vision-agent-race/speed-trial/race-2.mp4) · [Qualifying times and race scores](benchmarks/practice-demos/results.md#model-speed-trial)

## What happens when the road waits for GPT

I gave GPT-6.3 Astra and my local SDCP driver the same track and arrow keys. GPT scored **90 and 77** in two one-minute races. SDCP scored **346 in both**. Then I paused the game clock for every decision. Over the first 12 game seconds, GPT’s best score rose from **46 to 59**. SDCP scored **62** either way. [Watch the 29-second comparison](media/practice-demos/vision-agent-race/same-race-two-drivers.mp4) · [Full race 1](media/practice-demos/vision-agent-race/race-1.mp4) · [Full race 2](media/practice-demos/vision-agent-race/race-2.mp4) · [Race with the clock paused between moves](media/practice-demos/vision-agent-race/paced.mp4) · [Scores and timing](benchmarks/practice-demos/results.md#running-and-paused-clocks)

## Moving one obstacle changed the steering

I froze one racing picture and moved an orange block. On the original picture the driver chose left. Moving the block **16 pixels** left made it choose right. At **48 pixels** it left the keys alone. The previous 52 pictures and controls were identical in all three decisions. [Watch the screen edit](media/practice-demos/move-one-obstacle/sixteen-pixels.mp4) · [Recorded decisions](benchmarks/practice-demos/results.md#one-obstacle)

## One notebook plays four games in three minutes

The same notebook played **45 seconds each** of flying, racing, mining and maze navigation. It answered **all 896 turns**. In the mining replay you can see the generator offer, the keypress and the stone balance fall from 11 to 5. [Watch the 30-second cut](media/practice-demos/four-games/one-notebook-four-games.mp4) · [Full flight](media/practice-demos/four-games/replays/asteroid_capitalist.mp4) · [Full race](media/practice-demos/four-games/replays/off_line.mp4) · [Full mining run](media/practice-demos/four-games/replays/cavebots.mp4) · [Full maze](media/practice-demos/four-games/replays/blarglike.mp4) · [Session measurements](benchmarks/practice-demos/results.md#four-game-session)

## Walking the same 16 steps in 3.4 seconds

Both maze players walked the same 16 tiles and used 16 units of battery. Starting the next step as soon as the last landing appeared cut the trip from **4.8 to 3.4 game seconds**. The replay plays both runs at half speed so the landings are visible. [Watch the two walks](media/practice-demos/blarglike-hallway/same-maze-less-waiting.mp4) · [Route and battery readings](benchmarks/practice-demos/results.md#sixteen-steps)

## Reading five spots on each mining block

Cavebots needs five colors from each block to choose where to dig. I removed a full-picture copy from that calculation. On the Linux recording the color check took **0.041 milliseconds**, down from **0.519**. Across two recorded games, **all 1,798 decisions matched**. [Watch the robot choose a block](media/practice-demos/cavebots-five-spots/how-a-robot-reads-a-rock.mp4) · [Sampling and whole-decision timings](benchmarks/practice-demos/results.md#five-spots-per-block)

## Taking the same left turn 0.2 seconds sooner

Both maze players went down one tile and turned left. Planning the pair together put the player on the second tile in **0.6 seconds**, down from **0.8**, for the same two units of battery. In a separate ten-minute maze the updated player scored **8,268**, up from **7,400**. [Watch the left turn](media/practice-demos/blarglike-left-turn/the-left-turn.mp4) · [Matched turn and ten-minute scores](benchmarks/practice-demos/results.md#maze-corner)

## Clearing eight boards for 796 points

Both versions cleared all eight boards in Same Game. Comparing routes before clicking raised the total from **586 to 796 points**. The replay shows the biggest gain. Bringing 12 yellow tiles together earned 100 points in a single click. [Watch the boards side by side](media/practice-demos/same-game-score/same-game.mp4) · [Scores for all eight boards](benchmarks/practice-demos/results.md#eight-boards)

## Reading the racing colors in one pass

The driver picked the same controls on **all 718 pictures** from two recorded races. Checking the seven colors together used **59% less CPU time** for that step on Linux. The whole driving decision used about **16% less**. [Watch the race beside what the driver sees](media/practice-demos/off-line-color-reader/off-line.mp4) · [Per-race timings](benchmarks/practice-demos/results.md#racing-colors)

## Breaking a nine-move loop on the October maze

The player walked back and forth nine times on floor seven. After I changed how it recognized a loop, it stopped after three moves and reached the next floor four seconds earlier, with 16 charge left instead of six. [Watch the two routes](benchmarks/research-replays/break-repeated-maze-reversals/october-replay.mp4) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## Clearing every tile on twelve new boards

I gave the Same Game planner a limit on how long it could spend on its first idea. On twelve fresh boards, the previous player cleared eight. The new one cleared all twelve, removing all 703 tiles. [Watch the 80-tile comparison](benchmarks/research-replays/search-for-complete-visible-group-clears/same-game-search.mp4) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## Planning a 19-move clear from one picture

From one picture of a 60-tile board, the player tried 526 possible moves and found a 19-move solution. Planning took 5.9 ms on the Mac and 12.2 ms on the VPS, measured after reading the board. It checked each collapse against the next picture. [Watch the board clear](benchmarks/research-replays/verify-selected-groups-before-collapse/same-game.mp4) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## Finishing 21 games of Flood

The player finished 21 games across 13 layouts within the printed move limits. An independent observer checked all 326 clicks against the board that appeared next. [Watch a complete game](benchmarks/research-replays/plan-connected-color-fills/flood.mp4) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## Solving the sliding puzzle in 97 moves

The player solved eight sliding-puzzle shuffles on each host. It checked the tile positions before every move. The small boards took 23–28 moves and the large boards took 91–111. [Watch the 97-move solve](benchmarks/research-replays/reuse-scanlines-on-changing-boards/fifteen.mp4) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## Following a flower to floor nine

In this recorded game, the player that checked a flower’s movement reached floor nine with 135 points. The earlier player reached floor eight with 120. The replay covers the last minute at double speed. [Watch both maze players](benchmarks/research-replays/report-changed-cells-in-selected-areas/comparison.mp4) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## When a two-step shortcut lost five floors

The two-step maze player reached floor 34 and scored 1,870. The earlier player reached floor 39 and scored 2,340, so I kept it. A separate screen-reader change cut the time spent reading repeated racing crops by 25% on Mac and 19% on the VPS. [Compare the two maze routes](benchmarks/research-replays/confirm-short-paths-from-visible-tiles/passage.mp4) · [Watch the racing reader](benchmarks/research-replays/confirm-short-paths-from-visible-tiles/off-line.mp4) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## Finding the car after a collision

The old reader lost the car in 377 recorded pictures. Its surviving edges revealed the position in 332 of them. Across 18 independently generated courses, the released driver made 238 contacts, down from 368. [Watch the racing comparison](benchmarks/research-replays/read-visible-edges-after-impact/off-line.mp4) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## Steering with the car’s visible width

Using the car’s measured width raised the ten-minute VPS practice score from 1,679 to 1,955. On 92 changed racing frames, the median time from capture to a published reading fell from 12.95 to 8.79 ms. [Compare the drivers](benchmarks/research-replays/ground-fast-motion-in-visible-rows/off-line.mp4) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## Seeing whether two window marks appeared together

The player saw one mark on frame six and the other on frame seven. It used the windows’ recorded changes to show that both had been visible on frame six. A covering window later made the current answer unknown. [Watch the five recorded frames](benchmarks/research-replays/find-a-common-frame-for-separate-readings/two-window-rechecks.gif) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## Reading words over a moving background

Picking out the lettering by color cut text-recognition calls from 92 to 40 per replay. It recovered five words on a dense page where the earlier reader had found none. Across all 61 browser word locations, correct readings fell from 35 to 28. [Watch the browser pixels and extracted lettering](benchmarks/research-replays/find-printed-targets-by-shared-letters/ink-layer-view/browser.mp4) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## Finding a word again after the screen changes

A mark touching a word could fool the reader into reporting it was gone. Across 24 editor and browser runs, the earlier reader made seven such errors. The two versions that could report an uncertain word boundary made none. Each caught 75 of 80 placements in time, compared with 78 for the earlier reader. [Watch the editor and browser reader](benchmarks/research-replays/find-printed-targets-by-shared-letters/stock-gap-watch-1796338637758659000/desktop-word-reader.mp4) · [Recorded measurements](benchmarks/research-replays/measurements.json)

## Reading a selected desktop label

I shortened the setup for reading a selected area in a Linux window. Across eight trials per version, the median time to verify the first label fell from **945 ms to 471 ms**. Each trial then read a second label on the same connection and checked an empty box. Checking for a single visible color before OCR eliminated all eight false readings on those blanks. [Individual timings, recognized text and pixel hashes](benchmarks/desktop-reads.csv)

## Three more Wolfenstein runs

I recorded three fresh games on the SDCP Linux desktop and checked the final level selector against the recorded game screens. All three runs included retries and operator help. On the second, the controller requested **3,507** image crops, down from **5,757** on the first. On the third I changed the controller during play and reattached it at the battlement. [Run receipts](benchmarks/native-game-finish/trials/runs.json) · [All 17 video lengths and checksums](benchmarks/native-game-finish/trials/recordings.json)

| Run | Menu to level selector | Highlights | Full recording |
| --- | ---: | --- | --- |
| First | 1:12:03 | [55 seconds](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/optical-trial-highlights.mp4) | [Play the first run](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/optical-trial-full.mp4) |
| Second | 1:01:17 | [61 seconds](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/feedback-trial-highlights.mp4) | [Play the second run](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/feedback-trial-full.mp4) |
| Third | 2:08:50 | [40 seconds](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/course-trial-highlights.mp4) | [Play the third run](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/course-trial-full.mp4) |

Earlier footage includes the [first live recording](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/live-playthrough.mp4), [upper floor](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/upper-floor-replay.mp4), [floor descent](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/agent-floor-descent.mp4) and [dining room to exit](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/dining-to-exit.mp4).

Individual attempts cover the [prison to armory](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/prison-to-armory.mp4), [spiral stairs](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/spiral-to-radio.mp4), [radio room](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/radio-resupply.mp4), [upper doorway](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/upper-door-crossing.mp4), [lower room](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/lower-room-crossing.mp4), [gallery](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/gallery-ammo-feedback.mp4) and [side room](https://github.com/lucronn/sdcp/releases/download/native-game-trial-recordings/gallery-to-side-room.mp4).

## Reaching the Wolfenstein level selector

The agent started a fresh game of *Return to Castle Wolfenstein* on the Linux desktop and reached the level selector in **1 hour 12 minutes**. It used route practice and restored checkpoints earned during this run. The model adjusted the route between attempts. The last 95 seconds show the final door, the fade and the selector. The recorder repeated the last picture during capture gaps. [Watch the finish](https://github.com/lucronn/sdcp/releases/download/native-game-checkpoint-run/continuous-finish.mp4) · [Watch the full run with retries](https://github.com/lucronn/sdcp/releases/download/native-game-checkpoint-run/continuous-playthrough.mp4) · [Recorded result and capture details](benchmarks/native-game-finish/result.json) · [Final game screen](benchmarks/native-game-finish/selector.png)

## Waiting for the pointer before clicking

I paused the usual pointer updates. The old worker timed out on a move, a click and a scroll. After I made it ask where the pointer had landed, it got the answer in **25–30 milliseconds** on all six trials. When I withheld that answer, the worker left the button alone. The first monitor film shows the click mark appear. The second shows the button stay clear. [Watch the confirmed click](benchmarks/desktop-demos/pointer-arrival/pointer/accepted-click.mp4) · [Watch the withheld click](benchmarks/desktop-demos/pointer-arrival/pointer/withheld-click.mp4) · [All six captures](benchmarks/desktop-demos/pointer-arrival/pointer/) · [Timings and original input traces](benchmarks/desktop-demos/pointer-arrival/README.md)

## What quicker pointer feedback changed on a full task

Both versions finished **three of the same five scrolling layouts**. The original completed 13 of 15 stages and the revised worker completed 12. In a separate dispatch test a pass changed while the pointer was over the release button. The agent reread it and withheld the click. The archive includes every scroll attempt, the three follow-up diagnostics and both document lookups. [Watch the dispatch test](benchmarks/desktop-demos/pointer-arrival/tasks/dispatch-pass-at-hover.mp4) · [Watch a fresh scrolling layout](benchmarks/desktop-demos/pointer-arrival/tasks/fresh-2.mp4) · [All 25 task recordings](benchmarks/desktop-demos/pointer-arrival/tasks/) · [Per-trial scores](benchmarks/desktop-demos/pointer-arrival/README.md#whole-desktop-tasks)

## Following two shapes that move apart

I scrolled two shapes down, back up, then watched them move apart. When the window was slow to redraw, the original reader finished **three of six stages**. The revised reader finished **all six**. Mixed redraw timing still cost it two stages. On four fresh layouts it finished all 12. All 20 trial recordings and three supporting desktop checks are here, including the runs that stopped. [Watch a late redraw](benchmarks/desktop-demos/scrolling-shapes/late-after-0.mp4) · [Watch the original reader](benchmarks/desktop-demos/scrolling-shapes/late-before-0.mp4) · [All 23 recordings and the scorecard](benchmarks/desktop-demos/scrolling-shapes/)

## Measuring a 12-pixel camera turn

I asked SDCP for 12 pixels of movement. A separate recorder measured **12.5 pixels**. Across six matched camera turns, a reader that checked three narrow rows first requested **39% fewer pixels**. Both versions finished five of six turns and sent 18 mouse movements. On three fresh native turns the new reader finished one. [Watch the turn in slow motion](benchmarks/desktop-demos/camera-turns/native-turn-slow.mp4) · [Original native monitor](benchmarks/desktop-demos/camera-turns/native-monitor.mp4) · [Browser monitor](benchmarks/desktop-demos/camera-turns/browser-monitor.mp4) · [Measurements and test conditions](benchmarks/desktop-demos/camera-turns/)

## Following a delivery route across two windows

Two words in the register named a route. The agent found that route in a second window and read the answer, **Silver**, after eleven scroll inputs. In a separate dispatch run, the pass changed after staging. The agent reread it and withheld the handoff. [Watch the document lookup](benchmarks/desktop-demos/camera-turns/document-lookup.mp4) · [Watch the changed dispatch pass](benchmarks/desktop-demos/camera-turns/revised-dispatch.mp4) · [Both archived outcomes](benchmarks/desktop-demos/camera-turns/measurements.json)

## The original Linux desktop trial recordings

In one set of six assignments, the agent had to look up a route in one document and report the word beside it in another. It finished three. On the styled page it stopped after **14.94 seconds** because it could not confirm the scroll. [Watch the stopped lookup](benchmarks/desktop-demos/dispatch-archive/document-lookup/document-lookup-20261207-011424-34e56ac98a.mp4) · [Watch a completed lookup](benchmarks/desktop-demos/dispatch-archive/document-lookup/document-lookup-20261207-011348-54c2b73f4d.mp4) · [Check all six results](benchmarks/desktop-demos/dispatch-archive/six-lookups.json)

The archive brings together **308 original recordings** from the documented Linux desktop trials, including 67 partial captures. It covers document lookups, the dispatch desk, scrolling, the file manager and the parcel desk. [Browse by task and recorded outcome](benchmarks/desktop-demos/dispatch-archive/RECORDINGS.md) · [Measurements and original recordings](benchmarks/desktop-demos/dispatch-archive/)

Additional working recordings from these desktop experiments can be browsed by task or run time in the [working footage gallery](https://lucronn.github.io/sdcp/#working-footage).

The five earlier file-manager recordings keep their original links. [Original control](benchmarks/desktop-demos/file-drops/layout-1-original-compositor.mp4) · [Layout 1](benchmarks/desktop-demos/file-drops/layout-1.mp4) · [Layout 2](benchmarks/desktop-demos/file-drops/layout-2.mp4) · [Layout 3](benchmarks/desktop-demos/file-drops/layout-3.mp4) · [Layout 4](benchmarks/desktop-demos/file-drops/layout-4.mp4)

## Following a lookup from a text editor into a browser

I gave the agent a name to find in Mousepad. The matching line told it what to look up in Chromium. In the first six assignments it answered five and stopped once when it couldn't confirm that the page had scrolled. After a change to how it read letters on nearby lines, it answered **all six fresh assignments** on the first try. The median time from the first model request to the answer was **22.9 seconds**. [Watch a completed lookup](benchmarks/desktop-demos/document-lookups/group-2-styled-page-1.mp4) · [Watch the earlier stop](benchmarks/desktop-demos/document-lookups/group-1-styled-page-1.mp4) · [All 12 recordings and both scorecards](benchmarks/desktop-demos/document-lookups/)

## Moving two files when the second one changes rows

I asked the agent to drag two files into folders in Thunar. Moving the first file shifted the second one up **36 pixels**. The agent found it again and finished both moves on **all four layouts**, with one model turn per layout. On the same starting layout, the original compositor registered a mouse release and moved zero files. [Watch both files move](benchmarks/desktop-demos/file-drops/layout-1.mp4) · [Watch the original compositor](benchmarks/desktop-demos/file-drops/layout-1-original-compositor.mp4) · [Four layouts, the control and the file checks](benchmarks/desktop-demos/file-drops/)

## Reading a carrier manifest with its columns rearranged

The carrier put the load count before the dock code and the order number. SDCP read the printed headings and filed four discrepancies. One order needed 15 units. The two loads added up to 3. You can see the same numbers in the report the desktop saved. [Watch the manifest audit](media/desktop-demos/dispatch-workflow/manifest-audit/run.mp4) · [Filed report](benchmarks/desktop-demos/manifest-audit/closeout.csv)

## Adding split shipments before reporting a shortage

SDCP checked four orders against six manifest rows. It added shipments that belonged to the same order and filed one discrepancy. A cancelled order had one unit on the truck. [Watch the split shipment check](media/desktop-demos/dispatch-workflow/split-loads/run.mp4) · [Dispatch ledger](benchmarks/desktop-demos/split-loads/dispatch.csv) · [Filed report](benchmarks/desktop-demos/split-loads/closeout.csv)

## Checking the carrier against the saved ledger

SDCP reopened its text-editor ledger and checked a second desktop app. One shipment was six units short. Another had four units loaded against a hold. The saved report contained both, with their original receipt numbers. [Watch the shift closeout](media/desktop-demos/dispatch-workflow/closeout/run.mp4) · [Filed report](benchmarks/desktop-demos/closeout/closeout.csv)

## Finding an order again after it moved

The dispatch card moved 218 pixels right and 106 pixels up. SDCP found it again and saved all four orders correctly. From arranging the windows to verifying the CSV took **14.68 seconds**. [Watch the moving order](media/desktop-demos/dispatch-workflow/moving-order/run.mp4) · [Saved ledger](benchmarks/desktop-demos/moving-order/dispatch.csv) · [Verification receipts](benchmarks/desktop-demos/dispatch-receipts.json)

## Changing a shipment when the stock changed

One order needed 15 units. While SDCP worked, the available stock fell from 22 to 8. It changed the shipment to a hold and saved all four browser receipts in Mousepad. The saved CSV matched the four expected rows. [Watch the dispatch desk](media/desktop-demos/dispatch-workflow/dispatch-desk.mp4) · [Saved ledger](benchmarks/desktop-demos/dispatch-desk/dispatch.csv)

## Steering a paddle from what moved on screen

In a 12-second Breakout run, SDCP measured where the ball was heading, sent nine steering pulses and saw the paddle respond to all nine. The controller made zero model calls. The Pong recording shows how it tested which paddle the keys moved. [Watch Breakout](media/desktop-demos/screen-to-action/breakout.mp4) · [Watch the Pong control test](media/desktop-demos/screen-to-action/paddle-controls.mp4) · [Frame readings and steering events](benchmarks/desktop-demos/breakout-readings.json)

## Checking which direction a key really moves

I gave SDCP a target 33 pixels to the right. The recordings show it testing unfamiliar controls, then measuring what happened when a familiar key reversed direction. [Watch it discover the keys](media/desktop-demos/screen-to-action/hidden-controls.mp4) · [Watch the 33-pixel placement test](media/desktop-demos/screen-to-action/measured-placement.mp4)

## Seeing where an object went between two reads

Two runs ended with a moving strip in the same place. In one it crossed the watched point once. In the other it crossed three times. I also recorded the changes of direction during a model pause. In a separate Snake test the guest found two 16-pixel moves in **696 ms** with zero crop requests. [Watch the crossing count](media/desktop-demos/screen-to-action/past-motion.mp4) · [Watch motion between turns](media/desktop-demos/screen-to-action/between-turns.mp4) · [Watch the Snake demo](media/desktop-demos/screen-to-action/find-motion.mp4) · [Snake test transcript](benchmarks/desktop-demos/snake-transcript.json) · [Motion history transcript](benchmarks/desktop-demos/motion-transcript.json)

## Reading just the tiles that changed

Both readers found the same 26 shapes after a window repaint. The full reader classified **921,600 pixels**. The revised reader classified **188,416**, and its median time fell from **1.17 ms to 0.22 ms** on this recorded transition. [Watch the tile comparison](media/desktop-demos/screen-to-action/changed-tiles.gif) · [Per-case pixel counts and timings](benchmarks/desktop-demos/repaint-measurements.json)

## Checking a toolbar click by the image that opened

SDCP hovered over a button in the Ristretto image viewer, read its tooltip, clicked and checked the word on the image that appeared. The recording pairs the actual icon and tooltip with the result of each of three clicks. [Watch the three moves](media/desktop-demos/screen-to-action/native-toolbar.gif) · [Original arrival pictures](benchmarks/desktop-demos/toolbar-arrivals.png)

## Three clicks on the first Linux test desktop

On November 27 the test agent made 19 structured screen observations, requested one 160 × 64 pixel crop and clicked three times. The Apply counter moved from zero to one. The report flagged a dead click, a covered control and a stalled spinner. Replaying the run reproduced all three findings. [Watch the 16-second demo](media/desktop-demos/fixture/sdcp-demo.mp4) · [Full desktop](media/desktop-demos/fixture/sdcp-full-desktop.mp4) · [Animated version](media/desktop-demos/fixture/sdcp-demo.gif) · [Original findings](benchmarks/desktop-demos/fixture-report.json) · [Call counts and recording hashes](benchmarks/desktop-demos/fixture-receipt.json) · [Six Linux KVM verification gates](benchmarks/flood-input-recovery/gates.json)

## Phase 6 · Replaying an agent session

The agent made **68 tool calls** against the test desktop and requested one crop. It found the stalled spinner, dead click and covered control planted in the fixture. Replaying the session reproduced the findings, and the report survived a VM reset. [Agent-session measurements](benchmarks/desktop-demos/core-gates/phase-6.json) · [All six Linux tests](benchmarks/desktop-demos/core-gates/)

## Phase 5 · Requesting only the pixels needed

During ten seconds of activity the compositor computed **208 local visual features** and wrote **zero bytes of crop data**. Over the full test, it recorded five crop acquisitions and five releases. The largest observation packet was 2,233 bytes. [Crop and telemetry measurements](benchmarks/desktop-demos/core-gates/phase-5.json)

## Phase 4 · Checking whether a click worked

Scoring and recording a desktop update took **under 1 millisecond at the 95th percentile** across 1,106 samples. As a check, I removed the frame needed to decide whether a click registered. The dead-click finding disappeared. [Timing, replay and control measurements](benchmarks/desktop-demos/core-gates/phase-4.json)

## Phase 3 · Delivering real pointer and keyboard input

The Linux input test recorded **223 kernel events** for an absolute-pointer click and **115** for a relative-pointer click. Both reached the target within 0.003 pixels. Retrying the pointer and keyboard requests produced no duplicate input. [Pointer and keyboard measurements](benchmarks/desktop-demos/core-gates/phase-3.json)

## Phase 2 · Following visible windows

SDCP tracked six original surface IDs across **224 geometry packets**. When a surface was recreated it received a seventh ID. In a separate 100-packet idle run, the longest gap between updates was **20.19 milliseconds**. [Compositor measurements](benchmarks/desktop-demos/core-gates/phase-2.json)

## Phase 1 · Restoring a running Linux desktop

I saved the guest, changed it, then restored its disk and running memory to the baseline. The compositor produced **five new frame markers in five seconds** after the restore. [Snapshot and rendering measurements](benchmarks/desktop-demos/core-gates/phase-1.json)
