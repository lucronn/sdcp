### Four games registered before first play

Three independent coding agents wrote the games after the [notebook freeze](https://github.com/lucronn/sdcp/issues/394#issuecomment-8176699211). Their briefs specified the game types, inputs, clock and scoring display. They worked without access to either player or the results.

I ran a six-second opening test on each game with an independent one-input program. All four earned exactly one point. Each recorded 116 pictures, 29 turns and 28 receipts. The slowest reply took 4.496 ms.

| Game | Seed | Plays first | Frame of first point in opening test | HTML SHA-256 |
| --- | ---: | --- | ---: | --- |
| Iris Court | 3550557380 | #389 | 27 | `bc2c5173c103387ea8626a293faae1eab222f82fc62996b8d5983d95a6ee8c3d` |
| Pearl Drift | 205276139 | #394 | 9 | `afa9cad25fac6b70be83319786626ff4ccba285b2ee14fc3af769c470c41dc69` |
| Pearl Tide | 3186270031 | #389 | 24 | `248e29fb12a8754eef7fbc1f40517cc7fa672d475a5280a903e49a2d5a66e6c9` |
| Lantern Relay | 4101030549 | #394 | 11 | `1b79e5f736dc0edc49bfbe12dfa2f5db32eef361a35f1c3d95cd89013e8966ea` |

I’ll compare each pair for 30 seconds per player with identical initial conditions at 640 × 400. Each reply has 200 ms. I’ll check that the pictures match until the first different response, grade all eight lights, check the input receipts and replay every action. Invalid runs stay in the log and I repeat them under the same settings.

#394 needs to improve on at least three rematches and two new games with no losses and complete evidence.

Registration SHA-256 `526886be8099070059c64e15de696cc0ca9d63849408bd8a58461af7740ddf53`

Opening checks SHA-256 `b72d0c4d38ad8d2f82bcca12b3f99cf10d2ca70db99ed0bf2b77c76744db99fc`
