# What happened between two screenshots?

The selected pixels at the first and last check are byte-for-byte identical in all eight cases. Every selection changed in between. SDCP's local display watcher recorded the frame where the earlier reading lost support and the frame where it returned. The first interruption lasted 49–189 ms. Four words were held out when the recognition rules were developed. [Inspect the original pictures](https://lucronn.github.io/sdcp/word-history/#orbit-436) · [Watch the 16-second comparison](../../../media/practice-demos/desktop-reading-history/between-two-reads.mp4)

In GNOME Text Editor, the original word was “orbit”. The blue selection at frame 420 changes the colors while preserving the letters. At frame 436 the camera shows “xorbit”. The display watcher withholds the earlier reading. By frame 457 the camera shows “orbit” again. The watcher reports support for an existing word. Reading the new text would require another recognition. You can inspect each original camera frame that reached the watcher during this example. [Native field hashes, timestamps and optical states](../../../site/word-history/readings.json)

The host recognized each selected word once and enrolled its letter shapes. The Linux compositor tested the small selection against that pattern at each repaint. The trial controller received 192-byte replies and zero pictures for those checks. The independent camera recorded the pictures displayed here. Across eight physical selections the median time from key-down to the guest receiving confirmation was 5.06 ms. On those same actions a continuously requesting crop reader acquired the pixels in 7.34 ms median, before another recognition. These are local sensing times. [Native matcher](sdcp_reading_proof.c)

The shipped dashboard used 200-byte replies. Across two separate Linux editor runs it confirmed twelve repeated readings in a median 12.88 ms at the receiver, with zero image parts or new OCR calls. Initial background enrollment took 102 ms in Mousepad and 125 ms in GNOME. Changed text and expiry triggered fresh reads. A separate set of 20 dashboard jobs contained 86 image requests. None fit this narrow single-word shortcut. [Mousepad dashboard](mousepad-dashboard.json) · [GNOME dashboard](gnome-text-editor-dashboard.json) · [Eligibility counts](dashboard-requests.json)

## Try the reader

Choose a frame and a word in the interactive recording. Your browser decodes that original PNG, verifies the selected pixel bytes, and runs the same C matcher used in the Linux display. Try “orbit” on frame 420, where the letters are highlighted. Switch to “flint” on the same frame or move to frame 436, where the editor shows “xorbit”. The recorded Linux answer stays visible beside the new calculation. The WebAssembly download is 2,723 bytes. [Run the reader](https://lucronn.github.io/sdcp/word-history/#orbit-420) · [Browser interface to the C function](browser.c)

## Reproduce

From this directory, run `python3 verify.py` with Pillow and a C compiler. It builds the shipped matcher, checks every public PNG and native field digest, and verifies the results on all 165 presented fields using the original pattern and each of the other seven words. All 1,155 wrong-word comparisons declined. Some consecutive paints display the same field. The recorder also preserves the last answer across unchanged displays. The word's first interruption can come from a caret. It establishes that the original letter shapes stopped matching.

The extractor accepts an SDCP development checkout containing the archived native traces and a destination directory. It checks each archive against its recorded digest, pairs the presentations with the independent camera, and exports the small selected fields and a little surrounding text. [Extraction script](extract.py)

Run `sh build_browser.sh` with uv to rebuild the module with Zig 0.14.1. Run `python3 check_browser.py` with Playwright and Chrome installed to exercise the public page at phone and desktop widths and rerun all 1,320 comparisons in the browser. [Build script](build_browser.sh) · [Browser check](check_browser.py)
