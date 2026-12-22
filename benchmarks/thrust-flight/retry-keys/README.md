# A second flight

The pilot already knew how to press Space. The missing part was getting another game. Its first retry reached the organizer a quarter-second after the crash and left it staring at Game Over. When two new pilots pressed Space **2.25 seconds after the same crash**, they both started again. Each cleared one more gate. [Watch the 19-second comparison](https://lucronn.github.io/sdcp/#replay-c8ba7ba8af96dd6d) · [Watch the earlier retry](../pictured-retry/)

| October after the fifth gate | Keep W held | Release W |
| --- | ---: | ---: |
| Game Over | 31.20 s | 31.20 s |
| Organizer applied Space | 33.45 s | 33.45 s |
| Next pictured score of zero | 33.65 s | 33.65 s |
| First positive score → last positive score | 1 → 28 | 1 → 28 |
| Time between those two score readings | 10.8 s | 10.8 s |
| Gates by flight | 5, then 1 | 5, then 1 |

The original launch had worked with no other key held. On the failed retry the pilot was holding W to climb. I tested whether letting go of W mattered. The two contestants differ by one default setting. They read the same retry instruction and wait a second once it stays readable. Their first flight repeated all 156 controls and 624 camera pictures through the crash. Both asked for Space on the same picture at 33.40 seconds. [Keyboard reports at the press](https://lucronn.github.io/sdcp/#replay-c8ba7ba8af96dd6d?t=6.1)

The right-hand pilot released W twice as the prompt became readable again. At the retry the organizer reported Space and W for the left-hand pilot and just Space for the right. Both scores reset four pictures after the key reached the game. The cameras show the planes entering and clearing the next gate at 44.30 seconds. A held W was compatible with restarting on this course. The earlier and later presses establish two observed timings. [Pictured score reset](https://lucronn.github.io/sdcp/#replay-c8ba7ba8af96dd6d?t=9.15) · [Inside the second flight’s gate](https://lucronn.github.io/sdcp/#replay-c8ba7ba8af96dd6d?t=13.5)

Each run answered 224 turns, received 896 original camera pictures, and had the same best single flight of five gates. Both produced six total passages across two flights. The external practice gateway saved 0.0 and supplied no raw game score. I nominated the version that needed fewer changes to W for the separate course and package checks. [Input acknowledgments and gate pictures](results.json) · [Registered diagnostic](https://github.com/lucronn/sdcp/issues/118#issuecomment-7940041494) · [Release qualification](https://github.com/lucronn/sdcp/issues/119)

[Full flight with W held](https://github.com/lucronn/sdcp/releases/download/flight-retry-keys/october-held-retry.mp4) · [Full flight with W released](https://github.com/lucronn/sdcp/releases/download/flight-retry-keys/october-neutral-retry.mp4) · [Both original organizer runs and all 1,792 JPEGs](https://github.com/lucronn/sdcp/releases/download/flight-retry-keys/retry-keys-flights.tar.zst) · [Held-key notebook](https://github.com/lucronn/sdcp/releases/download/flight-retry-keys/held-retry.ipynb) · [Neutral-key notebook](https://github.com/lucronn/sdcp/releases/download/flight-retry-keys/neutral-retry.ipynb)

## Reproduce the two runs

Each notebook passed 540 source tests before play. The public verifier rebuilds the preceding trial and both test notebooks, checks their only executable difference, compares the controls with the earlier released flight and decodes samples of both full recordings. Run from the public checkout with FFmpeg, Zstandard, patch and Python 3.12 installed. [Held-key tests](held-tests.txt) · [Neutral-key tests](neutral-tests.txt) · [External game and license](../#what-the-player-sees)

```sh
uv run --no-project --python 3.12 --with Pillow==13.0.0 --with numpy==2.5.5 --with polars==2.2.0 python benchmarks/thrust-flight/retry-keys/verify_keys.py /tmp/flight-retry-keys
```
