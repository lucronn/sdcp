# The warmed mine restart rehearsal tied on all three pairs

Both players scored **80** on each of two 60-second Fair Mines boards and **8** on the 60-second Echo Vault control. The numbered Kaggle GPU run was `lucron/sdcp-mine-restart-gpu/1`, kernel **156729868**. The original Linux forecast was sealed at 02:13:41 UTC and the shadow reading at 02:16:23 UTC, before the numbered request at 02:56:11 UTC on January 1, 2027. The numbered run returned COMPLETE at 03:56:26 UTC. [Request](numbered-request.json) · [Numbered receipt](numbered-collection.json) · [Completion status](numbered-status.jsonl)

| Pair and seed | Original Linux forecast | Linux forecast with shadow reader | Warm Kaggle score |
|---|---:|---:|---:|
| Fair Mines · 3292718084 | 16 / 80 | 48 / 80 | 80 / 80 |
| Fair Mines · 3577712253 | 80 / 80 | 80 / 80 | 80 / 80 |
| Echo Vault · 1181836822 | 8 / 8 | 8 / 8 | 8 / 8 |

Each cell lists the four-specialist parent followed by the fitted player. Both point forecasts predicted a fitted win on the first seed and ties on the rest, matching **2/3** orderings. On the first parent arm, the error fell from **64 to 32 raw points** and from **0.8 to 0.4** on the reference-capped scale. Mean absolute capped error across six arms fell from **0.1333 to 0.0667**. The Linux shadow reading confirmed the first fitted restart and triggered the registered midpoint for the parent. The observed parent score of 80 was at the top of its 16–80 endpoint range. [Registered rule](registration.json) · [Original forecast](forecast.json) · [Original errors](settlement.json) · [Shadow forecast](../linux-mine-status-transfer/shadow-forecast.json) · [Shadow errors](gpu-forecast-errors.json)

On four hosted Fair Mines episodes the shadow reader agreed with **61/61** independently labeled status samples, including 52 playing, seven wins and two losses. Its separate reread classified **four of 15** nominated clicks as terminal-to-clean restarts, one per episode. Eleven remained unresolved and zero were classified as early restarts. The original hosted grader left all eight fitted-player nominations unresolved and the registered selection kept the four-specialist parent. [Hosted picture and click audit](hosted.json) · [Stock hosted score and selection audit](kaggle-audit.json)
