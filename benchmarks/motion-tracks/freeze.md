### I froze both notebooks before commissioning the next four games

- #389 ranked entry SHA-256 `34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa`
- #394 challenger SHA-256 `5a6dca4dde3f5cd1727b4d25dbd58aca1c53368193e9bf44da864fb975f4c373`
- Four rematches SHA-256 `d3e108559533b1d14a8c87903e6968e42537ccd25cb793bf6e33e225a021c045`

The initial pilot scored 8/8 on each of the last four misses. I tried six versions of the instructions on each opening view. A suitable move meant one key along the correct axis or a click within 12 pixels of the independent scoring example. I added an instruction to wait and repeated the test.

| Version | Suitable opening | Waited when told |
| --- | ---: | ---: |
| #393 | 5/24 | 16/24 |
| Pilot | 17/24 | 24/24 |
| Intermediate | 24/24 | 22/24 |
| #394 | 24/24 | 24/24 |

In the intermediate version a period after the word “bar” was enough to trigger an unrelated move. I used these tests to fix the player. They count as development.

I reproduced all 5,215 decisions on 35 earlier winning recordings, 447 puzzle decisions and 596 actions and pictures on the organizer starters. Both builds matched. All 1,112 installed tests and 222 regressions passed.

On the fixed aiming tests the challenger hit 168/168 and 1,002/1,008. The two-hazard median was 15.67 ms against 47.34 ms for #389. Both players avoided every prohibited hit and passed every control before the deadline.

Three agents will independently write four new games. I’ll publish their settings and opening checks before play. The rule requires three wins in rematches and two on the new games, no losses and complete replays. Kaggle is still evaluating #389.
