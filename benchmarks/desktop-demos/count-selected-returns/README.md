# How many times did the screen change and come back?

In Mousepad on Linux, a word was highlighted and returned to normal. A few frames later the letters changed and came back again. The two endpoint screenshots match pixel for pixel. The previous SDCP watch reported the first return and stopped. The new dashboard option counted both. It sent four frame numbers to describe the changes and zero image bytes. [Inspect the two changes in your browser](https://lucronn.github.io/sdcp/change-history/) · [Watch the same ten seconds with both answers](../../../media/practice-demos/count-selected-returns/two-changes.mp4)

![The first watch ended at one return. The new watch recorded two.](comparison.png)

The owner selects an area of up to 256 × 256 native pixels and chooses **Count returns to the original pixels**. The guest keeps the starting pixels, checks each complete visible revision and records when the area leaves or regains that exact appearance. Multiple edits while the area already differs count as one departure. The host checks the run, selection, surface and frame order. A missing frame, lost visibility, aborted transport or more than 128 transitions produces an interruption. The watch reports the frames it actually checked. [Guest, host and dashboard changes](watch.patch) · [Before and after source digests](sources.json)

| Original recording | Selections | Zero returns | One return | Two returns |
| --- | ---: | ---: | ---: | ---: |
| Mousepad and GNOME Text Editor | 8 | 0 | 4 | 4 |
| Frogger, Breakout and Four in a Row | 144 | 142 | 2 | 0 |
| Two four-pad game recordings | 112 | 48 | 57 | 7 |
| **Total** | **264** | **190** | **63** | **11** |

All **264** receipts matched an independent comparison of every pixel in the original samples. All eleven double returns started and ended with the same pixels. The complete JSON receipts were **180–200 bytes**, before HTTP framing. The elapsed observation window remains up to two seconds. This benchmark measures what can be recovered in that window. The production guest and host ran on a Mac using a playback transport. A separate Chromium test exercised the dashboard and verified zero desktop input requests. Live VPS performance is unmeasured. [All frame receipts](results.json) · [Linux editor and three game camera sources](../selected-pixel-return/) · [Two four-pad game sources](../../four-color-memory/flash-format/)

## Reproduce

Extract the `only-new.tar.xz` and `show-all.tar.xz` camera archives from the [practice experiment](https://github.com/lucronn/sdcp/releases/tag/infer-flash-format). From this directory, run `python verify.py /path/to/records` with Pillow to check the saved receipts. Add `--sdcp /path/to/sdcp` with the project's dependencies to exercise the guest and host. The playback transport maps successive saved samples to consecutive local publications and preserves their timestamps. The verifier maps the reported edges back to the source frame IDs. The independent recorder supplied the pictures in the film.
