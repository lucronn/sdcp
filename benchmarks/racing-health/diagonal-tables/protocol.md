# Can fewer color comparisons get the first racing reply back sooner?

The published [middle run](https://github.com/lucronn/sdcp/actions/runs/52080006543) returned its first Space command in 427.954 ms. The next observation retained 423.005 ms in the callback, of which the thread used 10.964 ms of CPU. The 412.041 ms difference remains unexplained. The trial targets the CPU cost of building the color reader.

The two contestants use the same builder, helper sources, practice launcher, organizer kit, date (2026-12-23) and seed salt (`selected-entry-dec23`). The trial changes only the racing color table function. It keeps first use inside the timed callback.

- Selected notebook `002b2c35356d0091b048ae0019b7cbc28874379f755083154b635d61965827a5`
- Trial notebook `e0f665e4e67f284bb1e315ab88054665c6951697b62804bc61c1dcbbe6cc4c07`
- Practice reader `9ae07c56bb88a37b8b8cd98b29352eb67dc8da7da83cebfe74cd28367adc79d8`

## Decision before play

Use two groups of four fresh notebook processes per host. Run selected, trial, trial, selected, then reverse that order for the second group. Mac groups run sequentially. Ubuntu groups use independent runners. Start with the first attempt, keep late or incomplete turns and retain their scores. Give each server six seconds of Off Line through the public gateway with decision clocks. Compare each adjacent selected and trial pair.

Require the complete installed suite, byte equality on all 196,608 entries and lower median CPU cost in 50 alternating pairs of uncached builds on both hosts. For development installation require all of the following.

- On each host the trial’s median callback thread CPU drops at least 10%, its median first round trip falls, and its median launch to listener plus first round trip stays within 10% plus 100 ms of the selected median. Report the wait for a game separately from these intervals.
- Every pair starts on identical JPEG bytes with Space. Each trial answers all 29 requests, receives the next observation at frame 8, responds to the first request within 150 ms and matches or beats the paired score. For complete pairs require identical pictures and commands throughout. Check all available subsequent receipts.
- The ordinary Ubuntu trial answers all 596 requests in the four 30-second public games and all 299 requests in a separate minute of Cavebots. Require matching commands, decision pictures and practice scores against the complete first Ubuntu circuit for this release, plus zero input timeouts, callback errors, refusals or drops. Keep these controls outside the timed pairs.

This experiment evaluates a development change. The contest selection has its own hosted checks.
