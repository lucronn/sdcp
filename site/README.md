# Updating the progress tracker

A level-two heading in the root `PROGRESS.md` becomes a milestone with a permalink. Keep the entry's evidence links relative to the repository. The build preserves the complete text and tables.

Search and playback use a copy of the catalog embedded in the page. Each build compares it with the downloadable `catalog.json`, so the journal and the replay links update together.

The homepage features the first new recording in the newest milestone with footage. You can cite an older comparison anywhere in the entry. If every recording has appeared before, the homepage uses the first one listed. A GitHub file link copied from `main` also opens the recording in the tracker and associates it with that milestone.

Bookmark the [latest milestone](https://lucronn.github.io/sdcp/#latest) or the [latest replay](https://lucronn.github.io/sdcp/#latest-replay) to follow new publications. Individual journal and replay links still point to their original evidence.

If two release downloads contain the same video, both replay bookmarks open that video and preserve the chapter time. The same bookmarks work when a copy of the video is added to the repository.

[Watch a demo](https://lucronn.github.io/sdcp/#demos) opens three short introductions to the project. Each uses the existing replay, measured duration and milestone in the catalog. The Pages build plays each selection in Chrome at phone and desktop widths.

To link a score or a decision inside a video, add its start time in seconds to the recording link in `PROGRESS.md`, as in `run.mp4#t=382`. Readers can follow or copy that link to open the player at the recorded moment. The gallery still lists the full recording once.

Check in an MP4, WebM, MOV, M4V or GIF, or publish one as a GitHub release asset. The gallery includes all of them, even recordings that have yet to be linked from the journal. Link a recording from a milestone to associate the two explicitly. Release copies with the same SHA-256 as a tracked file share one gallery entry. The build checks the release downloads and generates a still preview for every recording. Browser-compatible release assets play directly from GitHub Releases. Pages hosts the checked-in recordings, any converted copies and all posters.

Pushes to `main`, published release changes, and issue and milestone updates trigger the Pages workflow. A daily refresh also picks up changes to existing release assets. Each deployment checks the live journal and catalog against the build, then requests the first byte of every published recording and poster. Before publishing, the build checks the tracker links in every tracked Markdown file against the current milestones, recordings and chapter times. Chrome plays every recording linked from the latest milestone at phone and desktop widths. The deployment summary lists the revision and counts. [Live site](https://lucronn.github.io/sdcp/) · [Deployment history](https://github.com/lucronn/sdcp/actions/workflows/publish-pages.yml)

Release events originate at their tags. A notification starts a fresh build on the default branch using the public release list. This lets updates to older releases use the same `main` deployment environment as new milestones.

The live catalog check spaces its HTTP requests across all workers. It starts up to 24 requests per second. If Pages returns HTTP 429, all workers honor the server’s delay and resume at eight requests per second. Repeated short retry intervals for the same file trigger progressively longer waits. Every recording and poster still needs a successful one-byte response.

Run `python3 site/sync_desktop_demos.py ../sdcp` in the publishing checkout to import the screen-to-action and dispatch demos, original fixture recordings, and research replays listed in `benchmarks/research-replays/measurements.json`. The same command picks up each prepared practice video under `artifacts/linkedin/`, including complete runs in subdirectories. Use `--check` to compare the published files with the originals. Link the recordings and the measurement from the corresponding entry in `PROGRESS.md` before pushing.

The release inventory reads every asset page for each public release. The GitHub work tab includes formal milestones and open issues.

The same import follows the measurement links in the dispatch experiment guide and adds each documented fixture recording once. The [trial index](../benchmarks/desktop-demos/dispatch-archive/RECORDINGS.md) groups the videos by task and identifies partial captures. Archived trials retain their existing public replay links.

The replay gallery can show all recordings, milestone recordings, or [working footage](https://lucronn.github.io/sdcp/#working-footage). The importer picks up recordings from the project’s isolated fixture directories and the recorded-desktop clips explicitly listed in its demo dashboard. The working-footage catalog retains source paths and original hashes. New working footage does not add a scored milestone.

The importer also checks the SHA-256 of each frozen desktop trial in [the archive manifest](../benchmarks/desktop-demos/archive-recordings.json) before copying its video next to its scorecard. The file-manager and document-lookup studies include the unsuccessful attempts.

The Pages build checks the same manifest. Removing or replacing a listed recording stops publication and identifies the file. The scrolling study includes every original and revised attempt, the four fresh layouts and three supporting desktop checks. [Scroll trials and films](../benchmarks/desktop-demos/scrolling-shapes/)

For an earlier study whose recordings have only local viewer links, add each original source path and its recorded SHA-256 to that manifest. Run the importer, link the files beside the measured outcomes in the journal, and run the importer again with `--check`. [Example camera and desktop recordings](../benchmarks/desktop-demos/camera-turns/)

To build locally, use Python 3.11 or newer, GitHub CLI with public repository access, and FFmpeg with ffprobe. From the repository root, install `site/requirements.txt` into a virtual environment and run:

```sh
python site/build.py /tmp/sdcp-tracker-preview
python site/check.py /tmp/sdcp-tracker-preview
python -m http.server --bind 127.0.0.1 --directory /tmp/sdcp-tracker-preview 8000
```

Choose an empty output directory for each build. To reuse checked-in video previews across local builds, pass `--preview-cache /tmp/sdcp-tracker-previews` to `site/build.py`. Pages uses this option automatically. Each entry checks the original recording bytes, file type, preview recipe, media tool versions, measured duration and poster checksum. A changed recording or damaged cache entry gets a fresh preview. Converted media and release downloads still use the full media check.
