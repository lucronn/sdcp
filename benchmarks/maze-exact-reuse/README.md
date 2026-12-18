# Keeping the stairs and skipping the repaint

I also tested this filter in the later contest notebook with the revised maze opening and staircase behavior. [Sixteen identical moves and the four-game qualification](selected-notebook)

The previous attempt at a cheaper maze read turned the stairs into a wall. This version decodes the original JPEG. It keeps the two stages of the resize and compares the source pixels that contribute to each 24-pixel span. It recomputes a span whenever any contributing source byte changes. The HUD is still read at full resolution.

![The same maze view with the spans that were filtered again highlighted in gold](repaint.png)

In the pictured turn, the filter refreshed 442 of 14,400 spans, or 3.1% of the normalized board. This was the median of 171 consecutive pairs with different JPEGs. The game and the reader still delivered a complete board on every decision. [Source picture before](example/2238a546b35558a9fcf86f822d95d7a3267ab2b8a2a361e84db0dfcda0c571cc.jpg) · [Source picture after](example/0258c1690513ec2da3afdff9412a6b1ef13970574ffddc318d3861e4ce2b8558.jpg) · [Span counts for all 171 pairs](repaint.json)

| Median CPU per changed picture | Selected reader | Candidate | Reduction |
|---|---:|---:|---:|
| Mac | 5.71 ms | 4.15 ms | 27.4% |
| Linux VM | 12.67 ms | 7.44 ms | 41.3% |

Across the five interleaved repetitions, total scene-reading CPU fell 27.4% on the Mac and 40.6% on Linux. Each timing includes JPEG decoding, resizing, tile classification and HUD reading. The first picture in each sequence was measured separately. Elapsed RPC time and game score have separate measurements. [Per-picture Mac times](mac-timing.json.gz) · [Linux times](linux-timing.json.gz) · [Cold pictures and archived snapshots](results.json)

Across 269 observations with 234 distinct source JPEGs, both hosts matched every normalized RGB byte, tile level, cell and HUD field from the selected reader. The comparison also checks cache invalidation on a new source or crop, retained images, missing native support and unsupported formats. The reference filter is Pillow’s two-pass bilinear resize. [Mac readback](mac-optics.json.gz) · [Linux readback](linux-optics.json.gz) · [Candidate patch](candidate.patch) · [Pillow resampling source](https://github.com/python-pillow/Pillow/blob/13.0.0/src/libImaging/Resample.c)

## Playing the same maze twice

The selected notebook and the candidate each played two minutes in the organizer’s practice gateway on the Mac. Both saw the same 599 pictures, made the same 599 moves and reached a pictured score of 156 on floor 13. The agent used 3.26 seconds of CPU in the first game and 2.46 in the second, a 24.7% reduction. [Selected run](old-live.json.gz) · [Candidate run](new-live.json.gz) · [Score picture](score-156.jpg)

Each host also ran the candidate for 30 game seconds in each of the four games. The Mac received all 596 scheduled decisions. Linux received 595. In Off Line the reply on frame 368 took 180.705 ms, including 2.859 ms inside the agent. The next delivered picture was frame 376. It acknowledged the previous move. An earlier Linux race returned the same move on the same picture in 12.292 ms and received frame 372. The original slow exchange has no client or server timing breakdown. Both hosts kept the previously selected notebook. [Mac circuit](mac-circuit.json.gz) · [Linux circuit](linux-circuit.json.gz) · [Earlier racing turns](race-368-control.json) · [Selected notebooks](selection.json)

The Linux practice recorder used an older report format. Its original per-game readings are in the circuit file. The summary leaves the standardized Linux score field blank where the recorder did not supply it. [Qualification result](results.json)

## Reproduce the comparison

Run `python3 benchmarks/maze-exact-reuse/verify.py` with Pillow and a C compiler. It builds the exact candidate kernel, reopens the bundled example and archived pictures, compares every output byte with a fresh Pillow resize, and recomputes the CPU and qualification result from the recorded samples.

For all 269 observations, extract the original JPEG archive and pass its `pictures` directory with `--pictures`. [Original source images](https://github.com/lucronn/sdcp/releases/download/maze-exact-inputs/maze-filter-inputs.tar.gz) · [Archive checksum and size](source-archive.json)
