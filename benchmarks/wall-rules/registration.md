### Registered before play

The two authors returned four distinct pairs of instructions after the notebook freeze. They used the same goal text in versions 1 and 3 with different controls. I’m keeping both. All 15 pairs use the same offline game, the same starting picture, Space to start and arrow keys to move. I’ll verify what appears on screen, including the first board when both players start. Each comparison uses seed 3514915120 at 960 × 800, 20 fps, with a 200 ms deadline. The side that plays first alternates.

| Wording | First player | Kit SHA-256 |
| --- | --- | --- |
| original | #389 | `5ca8ef42994e975ca3cb860001fb9f5d44f460f47c48fbc6be7f7d627f47ef08` |
| goal1 | Crate fix | `4247ed68ba16bc6b6f81c54e5f828c31a6dcb5dc868351018c10fee5745d36db` |
| goal2 | #389 | `21e61b729278e39f6dd3f6dac021eff6fe34fef8dff4c9cccc152f57775b5cb0` |
| goal3 | Crate fix | `1fed62fb6e07d272c1001146eae792cc499e9b7ffe265d894c25e2bd2367be10` |
| goal4 | #389 | `7eaa10db8cf8f0ff7e56aead62ec8170b11d7d50f156ad7dbcf23633bfae21ab` |
| goal5 | Crate fix | `5d98707571f07488f8cd000c4233e9415cec1bb1c867b3cabb49924e039b7997` |
| goal6 | #389 | `31e6e442fa47c5ac0492ac2d5ecc74c8e47695002d6999c130629491ea6d5119` |
| combined1 | Crate fix | `ce3879f4ea8276289651b5c2fa4af320062b1516b33724f36197700f8c664284` |
| combined2 | #389 | `8068aa265485b92172c5f97de18a503573fbe79c98f88e4a574e93931935eaf7` |
| numbers1 | Crate fix | `ef8edaacdebd7cdfadd92acc6edde6f37fe689dc069be625d95095f643dd2868` |
| numbers2 | #389 | `dee8d9d31eee86c81602ac7d9625897cff6d99b6fa8e69590458b862958f0727` |
| unseen1 | Crate fix | `f453aba29f4cca7752c08e8ff6aaa624521bb6755d2584ab82a375a4321b2096` |
| unseen2 | #389 | `6776a374fcf8c783c6ea19a5dad62bb9abd0fd18a94bc211f30f6a5c8baba2fd` |
| unseen3 | Crate fix | `f205d43004c6277c4357cda0bcc6333d201f3aae97f0b79eac2402c21747d308` |
| unseen4 | #389 | `475ebfaae6a533a8405f9bc665f94d12f3364f452bd5b32d3af3bfdcf38e8c98` |

The first eleven are the original, the [six objective rewrites](https://github.com/lucronn/sdcp/blob/main/benchmarks/rewritten-objectives/descriptions.json), [two paired rewrites](https://github.com/lucronn/sdcp/blob/main/benchmarks/combined-briefs/independent.json) and [two more](https://github.com/lucronn/sdcp/blob/main/benchmarks/number-instructions/independent.json). These are the final four.

1. Press Space to start. Each press of an arrow key moves you one square in that direction and pushes any crate directly ahead of you. Push every crate onto a marked goal square. You can’t pull crates or push them through walls or other crates.
2. Hit the space bar to begin. Tap an arrow key to walk one square. If there’s a crate in your way, you’ll push it as you move. Get all the crates onto the marked goal squares by pushing them. You can’t pull a crate or push it through a wall or another crate.
3. Press Space to start. Each arrow key press moves you one square and pushes any crate directly ahead. Push every crate onto a marked goal square. You can’t pull crates or push them through walls or other crates.
4. Start with Space. Tap an arrow key to walk one square in that direction, pushing a crate if it’s in front of you. Get all the crates onto the marked goal squares by pushing them. Crates can’t be pulled or pushed through walls or one another.

Registration SHA-256 `7562eb33907a549526c8cacc70a7f5f065714f326819dbd4ff93ae55cd6cc36f`

Scorer SHA-256 `dc5688a923724bfc07e84b2694c9df957a5b28834bc7819ca5d884d2530b23b0`

I’ll preserve failed attempts and repeat invalid recordings under the same settings. The grade requires the original, at least 8/11 earlier descriptions and 3/4 new ones, zero lost wins and complete evidence.
