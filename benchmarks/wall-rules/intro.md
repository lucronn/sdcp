On a warehouse game SDCP once solved, the ranked player skips the very first turn. It reads “Crates cannot be pulled or pushed through walls or other crates” as a ban on pushing. Removing the sentence gets it through the door. I want the player to solve the original.

I changed how it reads physical limits. It still needs an affirmative objective, a documented movement key and evidence of a legal move. On a recorded opening it now starts, moves right and waits for that key to release. The old recording asks for a second direction while the first is still down. I’ll judge success by what happens on the board.

### Player freeze

- Ranked player #389 SHA-256 `34ba5f74331404a30becdd0f58142ab0566c4cdf056124175f63f7c8af242baa`
- Firing repair after #395 SHA-256 `0a74de47d43b65f534b54419da38b63f971e3f30b15701a0f7b1cd7cababd88e`
- Crate candidate SHA-256 `925a276dfa56866262261966720ffab6fee5cbf7d81fff25771e3a545979df10`

Two patch builds and one installed rebuild produced the same notebook. Only the crate module changed from the firing repair. All 1,112 installed tests, 230 earlier regressions and five new tests passed. I checked for real prohibitions, blocked paths, missing observations and pending inputs.

I’ll compare the ranked notebook and the candidate on the same seven-crate board with the original instructions, ten earlier rewrites and four versions from two independent authors after this freeze. Each player gets 20 seconds per version, 99 decisions at 200 ms each. I’ll register the texts, hashes, seed and play order before the pairs begin. I’ll check the pictures up to the first different action or delivery time, verify legal movements, and replay both players. I’ll also try to reproduce the ranked actions using the firing repair.

I’ll count a win with all seven parked and the win visible. The candidate needs the original and at least eight of the eleven earlier descriptions in total, three of four new ones and zero lost wins. This tests how a change of wording affects one board. #389 is the player entered in Kaggle. [The ranked entry](https://github.com/lucronn/sdcp/issues/389#issuecomment-8175763083) · [The previous change](https://github.com/lucronn/sdcp/issues/395#issuecomment-8177398871)
