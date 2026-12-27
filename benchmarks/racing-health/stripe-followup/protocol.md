# Does the green stripe check work on other roads?

The green stripe driver gained three points on the standard course and tied on both fresh layouts. A different experiment then exposed three occasions when the released tracker steered left while already on green. I will race the original two notebooks again. [First test](https://github.com/lucronn/sdcp/issues/306) · [Three turns](https://github.com/lucronn/sdcp/blob/5cc71384/benchmarks/racing-health/one-step-in-reserve/late-turns.json)

## First attempts

Use the same two notebook files, identified by SHA-256, on native Ubuntu. Play Off Line through the public practice SDK for ten minutes per notebook per layout, date 2026-12-27. The known layout 1384960287 tests the earlier observation. Count any loss there against the trial and exclude any win there from the fresh wins.

Use four new practice seeds in order, 2042165414, 3133196726, 1040288303 and 887404446. Each comes from the first four bytes of SHA-256 of the UTF-8 text `sdcp:green-stripe:2026-12-27:i`, read as an unsigned big-endian integer, with i from 1 to 4. Report every first attempt. Keep the earlier failed selection test and both ties on record.

- Release `1a080464a9b1de28c6efb0a97818a7a1502b6ef8282d7609e0bdb92a1b8223ea`
- Stripe check `37ba48d16aa687f2b0865f029c18b5654cc64a115c800bb7d9577dfd63b39be2`

## Decision

Require a point gain on at least one of the four new roads. Require zero point losses and zero added crashes across all paired courses. Recheck the original standard course gain in both points and green frames, at least 3,530 points and 11,745 green frames with zero trial crashes, both previous fresh pairs and the three public starter controls with identical pictures, decisions and scores.

Check the matching openings and distinct layouts, all 2,999 native controls per race, all 2,998 subsequent receipts, 11,996 supplied camera pictures, clean delivery, original replay and agreement of the recorded peak with the complete camera. A missed decision, incomplete verification or scoring mismatch withholds qualification. Test the practice score reader separately against the original recordings. Keep the entrant, practice settings and decision criteria frozen throughout.
