# Can the released player play the four public games without their names?

Run the downloadable `pictured-round-continuation` notebook (SHA-256 `3da8de45398cabdf1d82842645f57ea4d2f60c54ce6d868b03c81a7e3795d4ee`) with the public organizer. Compare the original packet with the same packet after withholding three optional fields: the game ID, title and genre. Preserve game keys, seed generation, assets, instructions and controls. In-game text stays visible.

* On macOS, July 23 2026 with the organizer default seed salt: named first, withheld second, normal request serialization.
* On Ubuntu x86, January 19 2027 with practice salt `withheld-january-19`: withheld first, named second, cached tool serialization in both arms.

Use normal four-game order, 30 game seconds per game, 20 rendered frames and five decisions per second. For each of eight game pairs, check all 149 scheduled replies, input receipts, rendered frame count, exceptions and drops. Compare actual outgoing fields, brief, tools, seeds, all 149 decision pictures and controls and the practice results with the original score pictures. Report the first differing observation or move. This is a comparison on released public games, not an estimate of private scores or ten-minute readiness.
