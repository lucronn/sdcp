# Two keys on one clear approach

The released contestant is `camera-road-margins`, notebook SHA-256 `cc85349c24b95cda2afac47b9ea755ae6c3f79e832d17852bfcf71a62c557b50`. Its falling-piece controller sends either a sideways arrow or Down on each four-frame decision. On the archived 90-second fresh A run with the same controller, 226 of 449 requests were Down and 129 were sideways.

The candidate may issue one sideways tap followed by one Down tap when it sees space below every remaining column on the approach. It needs at least two columns of travel. The final shift, rotations and uncertain camera states keep the original behavior.

| Board | Original viewport | Practice date | Seed salt | Time | Run order |
| --- | --- | --- | --- | --- | --- |
| A | 1024 × 768 | 2026-12-24 | paired-shift-descent-a | 60 s | Release, candidate |
| C | 960 × 760 | 2026-12-24 | paired-shift-descent-c | 60 s | Candidate, release |

Keep the first attempts. Use the original gateway, game, decision cadence and [independent adjacent-picture scorer](../score.py). Record rows, placements, paired inputs, completed requests and input errors. Verify an actual sideways and downward displacement against the original camera. Qualification for further practice testing requires more total cleared lines, no lower row count on either board, and 299 of 299 clean requests per game. Timing measurements and placements are secondary. A failed comparison stays public.
