# A smaller upload for the same player

The selected contestant had 4,608 bytes of room in its Kaggle notebook request. Five secondary game readers now travel as losslessly compressed text. Each restores its original Python file before the server starts. The main agent and inference server cells have exactly the same source in both notebooks. The downloadable practice package contains all the readable Python files.

| Official Kaggle CLI 2.2.6 | Selected ring player | Compact candidate |
| --- | ---: | ---: |
| Upload size | 1,043,968 bytes | 922,885 bytes |
| Remaining under 1 MiB | 4,608 bytes | 125,691 bytes |

The change recovered **121,083 bytes**. The comparison uses the notebook text produced by Kaggle's upload serializer. [Measurement](measurement.json) · [Parent request](../../ring-stacking/confirmed-moves/kaggle/serialization.json) · [Compact request](kaggle/serialization.json)

Kaggle completed a private offline CPU run. I downloaded all **27 Python modules** from its output. Each matched the selected notebook’s source file byte for byte, **981,859 bytes** in total. The returned notebook matched all 299 decisions on the recorded square ring board. [Hosted module hashes](hosted-sources.json) · [Kaggle receipt](kaggle/hosted.json) · [Recorded controls](kaggle/square-replay.json)

On Mac, the existing module inspector and real IPython cell execution produced the same files in a fresh directory and on a second run in that directory. Five alternating pairs put median setup for the 27 Python files at **65.3 ms for the parent and 88.2 ms for the candidate** in empty directories. On overwrite the medians were 69.4 ms and 60.3 ms. These measurements cover writing the modules before gameplay. The frozen package passed **1,002 tests**. The development checkout builds its own 26-module notebook and passed **981 tests** with the compact builder. [Execution, timings and files](executed-sources.json) · [Development checkout](working-proof.json) · [Rebuild receipt](package.json) · [Registered protocol](protocol.md)
