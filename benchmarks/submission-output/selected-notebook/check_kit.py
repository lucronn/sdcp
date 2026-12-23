"""Compare an existing competition ZIP to the bundle advertised on Kaggle's Data tab."""

from argparse import ArgumentParser
from base64 import b64encode
from hashlib import file_digest
import json
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile


def kaggle(method, body):
    request = Request(
        "https://www.kaggle.com/api/i/" + method,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=20) as result:
        return json.load(result)


def verify(archive):
    competition = 165501
    version = kaggle(
        "competitions.CompetitionService/GetCompetitionDatabundleVersion",
        {
            "competitionId": competition,
            "competitionDatabundleType": "COMPETITION_DATABUNDLE_TYPE_PUBLIC",
        },
    )["databundleVersionId"]
    source = kaggle(
        "datasets.databundles.DatabundleService/GetDatabundleExternal",
        {
            "verificationInfo": {
                "competitionId": competition,
                "databundleVersionId": version,
            },
        },
    )["dataSource"]["databundleVersion"]
    published = source["bundleCompressionInfo"]
    with archive.open("rb") as stream:
        digest = b64encode(file_digest(stream, "md5").digest()).decode()
    if (
        archive.stat().st_size != published["fileSize"]
        or digest != published["contentMd5"]
    ):
        raise ValueError("The ZIP differs from the current public competition bundle")
    with ZipFile(archive) as bundle:
        info = json.loads(bundle.read("dataset_provenance.json"))
        sizes = [item.file_size for item in bundle.infolist() if not item.is_dir()]
    assert len(sizes) == source["fileSummaryInfo"]["totalFileCount"]
    assert sum(sizes) == source["filesetInfo"]["totalSize"]
    with archive.open("rb") as stream:
        sha = file_digest(stream, "sha256").hexdigest()
    return dict(
        competition=competition,
        bundle_version=version,
        version=source["databundleVersionInfo"]["versionNumber"],
        files=len(sizes),
        uncompressed_bytes=sum(sizes),
        zip_bytes=published["fileSize"],
        zip_sha256=sha,
        published_content_md5_base64=digest,
        harness_commit=info["harness_commit"],
        harness=info["harness_describe"],
        sample_games=info["sample_games"],
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    print(json.dumps(verify(cli.parse_args().archive), indent=2))
