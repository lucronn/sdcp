### Frozen player for the fourth test

I changed how SDCP separates a key legend from a destination. I also changed the color filter. When most of the curb looks like the player, it estimates the color of the pavement in narrow strips and looks for a compact patch that stands out.

I restored the four [last attempts](https://github.com/lucronn/sdcp/issues/397#issuecomment-8179084963) and verified their original scores. On Apricot Avenue the old player could pick the right key but never found the cat. On the **same pictures**, the new reader identified one consistent character on **149 of 149 turns**. It also picked the documented forward key on all 13 familiar roads, up from ten.

One independent author wrote 12 usable instructions and 12 near misses for development. Correct answers went from 8 to 12. Correct refusals went from 10 to 12. The developer saw these examples. Only new games written after this freeze count toward the transfer test.

Two patch builds and a build from the installed source produced the same notebook. All 1,112 installed tests, 230 regressions and 55 crossing tests passed.

I’ll run both players on Parcel Dash. I’ll also retry the last four roads using their recorded #389 runs. Then three independent authors will supply four new games. I’ll verify one tap per game and register hashes, seeds and alternating play order before starting those pairs. I need six lights on Parcel Dash, higher scores on two of the four new roads, zero losses across the five pairs and passing retention checks. Each player has 30 seconds, 149 decisions and a 200 ms limit per reply. The four repeats count separately.

- Ranked #389 SHA-256 `34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa`
- New player SHA-256 `142e3bbaef44e4a3ae199a396e73573293783ed7a2dc3c61767c47e926138864`
- Parcel Dash registration `4759ea97d3cf5062f4e56f662c9eb5d61421ed475902ca40d236e905a73fed70`
- Four familiar roads registration `eb0e5e5974278c016f28919db984e2ff2ce40d3f4b4440a46d0bc18dfde5a41d`
- Development instructions `4be6d92a1759187cc8b1195bfd12dcbbf776d1014f1cac899b8c2da84e7411a9`

#389 is still my Kaggle entry.
