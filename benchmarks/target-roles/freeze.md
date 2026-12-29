### Frozen before independent game authorship

- #389 ranked entry SHA-256 `34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa`
- #395 candidate SHA-256 `9dfac524b34c872bf3c81998edc785f13f0859b736c4c1456cfc0b633e603479`
- Rematches SHA-256 `e5a207dd6ca7c014deaacaf80b5c32336db4612659c875746b2ec6a3ce09f8c6`

On the twelve development openings, #394 clicked correctly on zero. #395 got twelve, including both originals, and withheld all 24 shots with added delays or conflicting targets. My pilot also passed those 36 checks. Then it fired when the controls said to wait for a whistle. I corrected that and two other regression failures.

I reproduced all 6,109 decisions from 41 earlier wins. All 447 puzzle decisions and 596 starter decisions and corresponding pictures matched. All 1,112 installed tests and 230 regressions passed. Rebuilding reproduced the notebook byte for byte.

I measured 168/168 and 1002/1,008 hits, with the two-hazard median down from 42.62 to 11.17 ms. My first #389 run had two late replies under load. I saved that run, then repeated it alone. All 3,024 actions matched, all on time. Both players passed both sets of hazard and control checks.

Three authors will now write three shooting games and one paddle game. I’ll register the settings and one-input proofs before either notebook plays them. The threshold is three rematch wins and two new wins with zero losses. Each player gets 30 seconds per game.
