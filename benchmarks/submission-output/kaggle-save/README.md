# Saving the selected notebook on Kaggle

Kaggle completed the selected release as private version 1 on a CPU with Internet disabled. The service attached the competition data, preserved all 26 code cells and produced all six native helpers. Its ordinary save wrote one placeholder row. The independent Ubuntu check executed the same cells using Jupyter. The files had identical columns and values. Kaggle wrote 853 bytes and Ubuntu wrote 937. [Kaggle version receipt](hosted.json) · [Kaggle output](hosted-submission.parquet) · [Ubuntu run](ubuntu.json)

The stage command downloads the notebook linked from the project's public registry and verifies its SHA-256. It creates a folder for Kaggle's CLI with the notebook and its metadata. The private CPU notebook has Internet disabled and mounts `generalist-gaming-agent` as a competition input. The title includes the release digest.

From this directory, use your Kaggle account slug in the first command. Save a version through the official CLI. Kaggle prints its version number and private notebook link. [Kaggle CLI upload documentation](https://github.com/Kaggle/kaggle-cli/blob/52b3af22bbfe63d621b7be10303b0ee9d5058eb9/docs/kernels.md#kaggle-kernels-push)

```sh
python3 stage.py my-upload --owner YOUR_KAGGLE_ACCOUNT
uvx --from kaggle==2.2.6 kaggle auth login
uvx --from kaggle==2.2.6 kaggle kernels push -p my-upload
```

Check that exact version with the number returned by Kaggle. This downloads its notebook and settings, compares every cell to the staged source, checks its status and reads the hosted Parquet file. The example checks version 1.

```sh
uv run --no-project --with kaggle==2.2.6 --with pyarrow --with polars python check_hosted.py my-upload 1 ./save-evidence
```

The receipt includes the SHA-256 and byte count of the private version Kaggle returned. Add `--retain-notebook` to keep that verified file locally as `save-evidence/returned.ipynb`. Pass it to the ordinary practice runner to check how the returned copy plays.

The offline check captures the request prepared by Kaggle's own client at the point where it would send it to the service. The Ubuntu workflow uses Jupyter to execute that request with the pinned competition SDK. Each of these measurements has its own receipt. [Ubuntu workflow](../../../.github/workflows/check-kaggle-upload.yml) · [Kaggle's metadata fields](https://github.com/Kaggle/kaggle-cli/blob/52b3af22bbfe63d621b7be10303b0ee9d5058eb9/docs/kernels_metadata.md)
