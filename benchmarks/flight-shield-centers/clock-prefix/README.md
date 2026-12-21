# Checking the longer Linux practice clock

On the default Linux clock, the public organizer stopped the installed player at **72.2 of 90 game seconds** after **360 replies**. With a 540-second wall allowance it reached **90 game seconds** and returned **449 replies**. The longer clock reproduced all **360 original pictures and control requests** through **72.0 seconds** of game time.

The same participant, seed, browser, software renderer, CPUs and per-turn deadline were used on both runs. The archive preserves both organizer receipts and both action logs up to the original stopping point. For every shared turn, the checker verifies the original JPEG bytes against the logged size and SHA-256, then compares the frame, game time, image and full control request. Local response timings can differ. Only the complete flights enter the paired score comparison.

[Download the original pictures and logs](https://github.com/lucronn/sdcp/releases/download/flight-shield-recheck-evidence/linux-clock-prefix.tar.gz) · [Measured comparison](result.json) · [Rules recorded before reading Linux earnings](https://github.com/lucronn/sdcp/issues/67#issuecomment-7898348520)

```sh
gh release download flight-shield-recheck-evidence --pattern linux-clock-prefix.tar.gz
python3 benchmarks/flight-shield-centers/clock-prefix/verify.py verify linux-clock-prefix.tar.gz --check benchmarks/flight-shield-centers/clock-prefix/result.json
```
