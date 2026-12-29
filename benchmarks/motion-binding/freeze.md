### Frozen players for the eight-game comparison

I fixed the two notebooks before asking for the next four games. SHA-256 identifies the exact files.

- #389 selected player `34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa`
- #391 challenger `b235b9c2109b4fa439c661c9d4d8f61ad678c43272a40ae48173c130d35f132a`
- Four-game rematch registration `54127666e5c6510ee8d3ec9263eaff56d64c030e4e36930506d4acacc1f56c0f`

All four opening controls scored one point each. In the diagnostic run on Wallball, Orbit Relay, Breakwater and Sky Snap, the previous player scored 0/8 on each. The development build scored 8/8 on each. Those games informed development. I’ll score both frozen players again and show the results separately from the four games that will be written next.

| Aiming test | #389 hits | #391 hits | #389 median | #391 median |
| --- | ---: | ---: | ---: | ---: |
| One hazard | 168/168 | 168/168 | 26.11 ms | 10.00 ms |
| Two hazards | 990/1,008 | 1,002/1,008 | 48.67 ms | 13.13 ms |

Neither player hit a forbidden object, failed a control or took 200 ms on these tests. The two builds of #391 matched. All 1,112 installed tests and 164 regression tests passed. It reproduced all 447 puzzle actions and all 596 turns on the four starter games. On the 22 successful historical recordings it matched all 3,278 actions, including both recordings of the warehouse puzzle.

Each player gets 30 seconds per game. I’ll publish seeds, order and verified opening controls for the four new games before either player sees them. I’ll check camera agreement through the first differing action, visible points, response times, replays and scores restored from the archives. I’ll keep #389 unless #391 wins at least three rematches and two new games, loses none and passes every verification check. The practice result is separate from my 0.164 leaderboard score.
