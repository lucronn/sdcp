### Two notebooks frozen before four more games are written

- #389 practice control SHA-256 `34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa`
- #392 challenger SHA-256 `98593709bc3e54b4241bd875f2b410fd4880de551694fc6052fac66cadbef553`
- Four rematches SHA-256 `a23ad746b0190b6b2261a181d0091a492c596680b7521b09cbe698acf00b9d10`

I ran the four latest games during development. The first pilot scored 8/8 on three, then 6/8 in Skyfair. Sometimes the center and the rim of one bullseye looked like two moving targets. After checking their alignment and projected clicks, the second pilot scored 8/8 on each. All four independent opening programs earned one point apiece.

| Fixed test | #389 hits | #392 hits | #389 median | #392 median |
| --- | ---: | ---: | ---: | ---: |
| One hazard | 168/168 | 168/168 | 27.55 ms | 9.54 ms |
| Two hazards | 990/1,008 | 1,002/1,008 | 48.31 ms | 11.27 ms |

My first two-hazard control run overlapped other tests. Five replies missed the deadline, and it recorded 988 hits. I kept that run. The repeat returned all 3,024 identical actions under the deadline. All accepted aiming runs had zero late replies, failed controls or forbidden hits.

The two builds matched. All 1,112 installed tests and 182 regression tests passed. I reproduced 4,023/4,023 actions on 27 prior winning recordings, 447 puzzle actions and 596 turns on the four organizer starters.

The next four games will come from independent authors. I’ll publish their opening controls, seeds, order and hashes before play. Each notebook gets 30 seconds per game. The challenger needs three rematch wins and two new wins with zero losses, complete evidence and exact replay. My only ranked result remains 0.164 on the December 28 notebook.
