# Storing replay pictures in play order

The same JPEGs took about 7% less space when stored in the order the player saw them. The test used the original game pictures and control receipts. Both archives already shared identical JPEGs across games.

| Asteroid Capitalist recordings | Games | Picture paths | Digest order | Play order | Smaller by |
| --- | ---: | ---: | ---: | ---: | ---: |
| E and F, where the idea was tried | 6 | 3,600 | 97.05 MB | 90.46 MB | 6.79% |
| C and D, earlier clearance games | 4 | 2,400 | 65.46 MB | 61.07 MB | 6.70% |
| Stock and fresh, earlier turn games | 4 | 2,400 | 61.53 MB | 57.37 MB | 6.76% |

Both earlier collections passed the 3% threshold recorded before measuring them. Each archive was extracted and compared with every source path, JPEG and receipt, including the end pictures. Repeated photographs shared the same file on disk after extraction. The totals cover 8,400 picture paths and 70 receipt files across 14 recordings. Sizes use decimal MB. [Registration](https://github.com/lucronn/sdcp/issues/151) · [Mac results with exact byte counts](mac.json)

On Ubuntu 24.04, a fresh download of the five source archives reproduced all six archive sizes exactly. The restored file manifests and duplicate counts also matched the Mac on every collection. [Ubuntu results](ubuntu.json) · [Hosted verification run](https://github.com/lucronn/sdcp/actions/runs/51223096235)

For new recording archives, the command below stores pictures on their first appearance in the decision log. It appends any remaining originals in digest order. An out-of-order frame or missing referenced picture stops the operation before replacing the output. Use `--picture-order digest` to reproduce the previously published six-game archive.

```sh
python ../pack.py RUNS_DIRECTORY cameras.tar.zst --games RUN_A RUN_B
```

To reproduce the table, run the following from this directory with Python 3.12+, zstd and tar with zstd support. The script downloads five checksum-verified public source archives, builds both orders with identical tar headers and zstd level 3, and checks their extracted files. The check compares restored content, counts and the registered threshold across compressor versions.

```sh
python test_order.py
python measure.py CACHE_DIRECTORY --check mac.json
```
