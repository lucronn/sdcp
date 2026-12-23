"""Verify the hosted artifact digests, recover camera evidence, and audit every attempt."""

from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
from zipfile import ZipFile

from audit import HERE, assess, read

REPO = "lucronn/sdcp"
TAG = "reversi-visible-brackets"


def fetch(root, run, name, record, *, study=HERE):
    dest = root / name
    dest.mkdir(exist_ok=True)
    endpoint = f"repos/{REPO}/actions/artifacts/{record['id']}/zip"
    zipped = dest / "original.zip"
    if not zipped.is_file():
        partial = dest / "original.zip.part"
        with partial.open("wb") as out:
            subprocess.run(["gh", "api", endpoint], stdout=out, check=True)
        partial.replace(zipped)
    with zipped.open("rb") as data:
        assert "sha256:" + file_digest(data, "sha256").hexdigest() == record["digest"]
    archive = dest / (name + ".tar.zst")
    with ZipFile(zipped) as bundle:
        assert bundle.namelist() == [archive.name]
        with bundle.open(archive.name) as source, archive.open("wb") as out:
            shutil.copyfileobj(source, out)
    with subprocess.Popen(["zstd", "-dc", archive], stdout=subprocess.PIPE) as decoded:
        with tarfile.open(mode="r|", fileobj=decoded.stdout) as tar:
            tar.extractall(dest, filter="data")
        assert decoded.wait() == 0
    with archive.open("rb") as f:
        digest = file_digest(f, "sha256").hexdigest()
    evidence = dest / "evidence"
    host = read(evidence / "host.json")
    assert (
        host["builds"] == read(study / "builds.json")
        and host["run"] == str(run)
        and host["course"] == name
    )
    assert (
        host["size"] == read(HERE / "courses.json")[name]["size"]
        and host["stage"]["verified_files"] == 102
    )
    receipt = dict(
        bytes=archive.stat().st_size,
        sha256=digest,
        artifact=record["id"],
        artifact_digest=record["digest"],
        run=run,
        url=f"https://github.com/{REPO}/releases/download/{TAG}/{archive.name}",
    )
    return evidence, receipt


def summarize(root, run, study):
    api = f"repos/{REPO}/actions/runs/{run}"
    status = json.loads(subprocess.check_output(["gh", "api", api]))
    assert status["status"] == "completed" and status["conclusion"] == "success"
    artifacts = json.loads(subprocess.check_output(["gh", "api", api + "/artifacts"]))["artifacts"]
    registered = read(HERE / "builds.json")
    results = {}
    receipts = {}
    for name in ("row", "column"):
        (record,) = [a for a in artifacts if a["name"] == "clipped-" + name]
        evidence, receipts[name] = fetch(root, run, name, record)
        roles = {}
        for role in ("toolbar", "trial"):
            attempts = {}
            for folder in (evidence / role, evidence / (role + "-repeat")):
                if not folder.is_dir():
                    continue
                report = assess(folder, name, role)
                assert report["notebook"] == registered[role]["notebook"]
                attempts[folder.name] = report
            assert 1 <= len(attempts) <= 2
            selected = list(attempts.values())[-1]
            assert all(
                a["turns"] != 299 or a["dropped"] or a["errors"] or a["refused"]
                for a in list(attempts.values())[:-1]
            )
            fn = f"{name}-{role}.json"
            (study / fn).write_text(json.dumps(attempts, indent=2) + "\n")
            complete = (
                selected["turns"] == 299
                and selected["frames"] == 1196
                and not any(selected[k] for k in ("dropped", "refused", "errors", "relaunches"))
            )
            clicks = selected["clicks"]
            qualified = (
                complete
                and selected["confirmed"] >= 8
                and len(clicks) == selected["confirmed"]
                and len({c["cell"] for c in clicks}) == len(clicks)
                and selected["proven_replies_before_next_click"] == len(clicks) - 1
            )
            roles[role] = dict(
                file=fn,
                attempts=len(attempts),
                complete_clock=complete,
                turns=selected["turns"],
                confirmed=selected["confirmed"],
                qualified=qualified if role == "trial" else None,
                visible_final=selected["visible_final"],
                end_evidence=selected["end_evidence"],
            )
        results[name] = roles
    (study / "fresh-cameras.json").write_text(json.dumps(results, indent=2) + "\n")
    (study / "hosted-archives.json").write_text(json.dumps(receipts, indent=2) + "\n")
    return results


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("run", type=int)
    cli.add_argument("output", type=Path)
    a = cli.parse_args()
    a.root.mkdir(parents=True, exist_ok=True)
    print(json.dumps(summarize(a.root, a.run, a.output), indent=2))
