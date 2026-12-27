# Bind three optional pixel readers before the first request

The [first registration](https://github.com/lucronn/sdcp/issues/22#issuecomment-8116040904) required a lower median first round trip on both hosts. The table change alone cut the Ubuntu median from 12.72 to 9.06 ms. On the Mac it rose from 10.13 to 11.11 ms. That candidate misses the bar. Retain both sets of original observations.

This second candidate keeps the channel table patch and binds three native functions in the constructor. They read JPEG rows, assign color labels and extract color planes. They use their normal caches. A failed lookup can retry on first use. Loading the functions requires no game picture. The tables still build on demand. The startup measurement includes this work.

- Original selection `002b2c35356d0091b048ae0019b7cbc28874379f755083154b635d61965827a5`
- New candidate `ac84f987fcbfaefddd0edaa0c1243b3d2aa5fbd72c391a8ce8636c5f1d0993e6`

Apply [the same thresholds, start orders and controls](../protocol.md#decision-before-play) to fresh games against the original selection. Run both orders on each host and retain every attempt. Compare medians within this second study only. A successful result qualifies the change for development. The historical 412 ms gap has no established cause.
