"""Find the original fixture movies named by the dispatch guide and its cited measurements."""
import argparse
from collections import defaultdict
from datetime import datetime
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import subprocess

PUBLIC = Path(__file__).resolve().parents[1]
DESKTOP = PUBLIC / "benchmarks" / "desktop-demos"
HERE = DESKTOP / "dispatch-archive"
GUIDE = Path("experiments/dispatch_workflow/README.md")
RUN = re.compile(r"artifacts/[\w-]+/\d{8}T[\d.]+Z(?:-[\w.-]+)*")
GROUPS = {
    "dispatch-workflow": "dispatch",
    "document-relay": "document-lookup",
    "native-document-scroll": "scrolling",
    "native-file-drop": "file-manager",
    "parcel-word-plan": "parcel-desk",
}


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write_or_check(path, value, check):
    if path.exists() and read(path) == value:
        return
    if check:
        raise ValueError(f"Out of date: {path}")
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def linked_measurements(project):
    guide = project / GUIDE
    links = re.findall(r"\[[^\]]+\]\(([^)\s]+)\)", guide.read_text())
    paths = {(guide.parent / url).resolve() for url in links
             if url.startswith("../../artifacts/") and url.endswith(".json")}
    references = defaultdict(set)
    hashes = {}
    outcomes = defaultdict(list)
    for path in sorted(paths):
        relative = path.relative_to(project).as_posix()
        assert relative.startswith("artifacts/")
        raw = path.read_bytes()
        record = json.loads(raw)
        hashes[relative] = sha256(raw).hexdigest()
        for folder in RUN.findall(relative) + RUN.findall(raw.decode()):
            references[folder].add(relative)
        if path.name != "results.json":
            continue
        rows = record.get("runs", []) if isinstance(record, dict) else record
        for row in rows if isinstance(rows, list) else ():
            if not isinstance(row, dict):
                continue
            run = row.get("run") or row.get("evidence")
            if not isinstance(run, str) or not RUN.fullmatch(run):
                continue
            if isinstance(row.get("passed"), bool):
                evidence = dict(receipt=relative, passed=row["passed"])
            elif isinstance(row.get("exit"), int):
                evidence = dict(receipt=relative, exit=row["exit"])
            else:
                continue
            for field in ("seed", "seconds", "viewer_exit", "exit"):
                if isinstance(row.get(field), (float, int)):
                    evidence[field] = row[field]
            outcomes[run].append(evidence)
    return references, hashes, outcomes


def public_movies():
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=PUBLIC)
    movies = {}
    for name in sorted(paths.decode().rstrip("\0").split("\0")):
        path = PUBLIC / name
        if path.suffix.lower() == ".mp4" and not path.is_relative_to(HERE):
            movies.setdefault(digest(path), name)
    return movies


def group(path):
    family = path.parts[1]
    if family.endswith("-first-attempt"):
        return "dispatch"
    return GROUPS.get(family, family)


LABELS = {
    "dispatch": "Dispatch desk",
    "document-lookup": "Document lookup",
    "file-manager": "File manager",
    "parcel-desk": "Parcel desk",
    "scrolling": "Scrolling",
}


def outcome_label(outcomes, checks):
    verified = {item[k] for item in [*outcomes, *checks] for k in ("passed", "verified") if k in item}
    if verified == {True}:
        return "Passed"
    if verified == {False}:
        return "Stopped"
    if verified:
        return "Mixed results"
    exits = {item["exit"] for item in outcomes if "exit" in item}
    if len(exits) == 1:
        return f"Exit {next(iter(exits))}"
    return "Capture only"


def recording_index(entries):
    lines = ["# Recordings by task", "",
             "Each link opens the original recording in the progress tracker. Times are UTC. "
             "An exit code comes from the test runner. A partial recording can accompany any outcome.", ""]
    for group in sorted({r["group"] for r in entries}):
        rows = sorted((r for r in entries if r["group"] == group), key=lambda r: (r["utc"], r["recording"]))
        lines.extend([f"## {LABELS.get(group, group)}", "", "| Recording | Recorded outcome |",
                      "| --- | --- |"])
        for row in rows:
            film = sha256(row["recording"].encode()).hexdigest()[:16]
            note = " · partial recording" if row["marked_partial"] else ""
            lines.append(f"| [{row['utc']}](https://lucronn.github.io/sdcp/#replay-{film}) | {row['outcome']}{note} |")
        lines.append("")
    return "\n".join(lines)


def collect(project, check):
    references, receipts, outcomes = linked_measurements(project)
    sources = defaultdict(set)
    for folder in sorted(references):
        for source in sorted((project / folder).rglob("*.mp4")):
            assert source.resolve().is_relative_to(project / "artifacts")
            sources[digest(source)].add(source.relative_to(project))
    existing = public_movies()
    manifest_path = DESKTOP / "archive-recordings.json"
    pins = read(manifest_path)
    archive_prefix = HERE.name + "/"
    previous = {v["sha256"]: (k, v) for k, v in pins.items() if k.startswith(archive_prefix)}
    entries = []
    for fingerprint, paths in sorted(sources.items()):
        source = min(paths, key=lambda p: (p.name == "first-batch.mp4", p.name == "capture.partial.mp4", len(p.parts), p))
        # Multiple attempts or summaries may contain byte-identical copies of this capture.
        runs = sorted({"/".join(path.parts[:3]) for path in paths})
        parents = sorted({doc for run in runs for doc in references[run]})
        family = group(source)
        stamp = source.parts[2].split("Z", 1)[0].split("T")
        date, time = stamp[0], stamp[1][:6]
        partial = all(path.name == "capture.partial.mp4" for path in paths)
        if fingerprint in previous:
            key, pin = previous[fingerprint]
            assert Path(pin["source"]) in paths
            public = (DESKTOP / key).relative_to(PUBLIC).as_posix()
        elif fingerprint in existing:
            public = existing[fingerprint]
        else:
            label = f"{family}-{date}-{time}" + ("-partial" if partial else "")
            key = f"{archive_prefix}{family}/{label}-{fingerprint[:10]}.mp4"
            assert key not in pins
            pins[key] = dict(source=source.as_posix(), sha256=fingerprint)
            public = (DESKTOP / key).relative_to(PUBLIC).as_posix()
        scores = [row for run in runs for row in outcomes[run]]
        checks = []
        for folder in sorted({path.parent for path in paths}):
            score_path = project / folder / "score.json"
            if score_path.is_file():
                data = read(score_path)
                summary = {k: data[k] for k in ("verified", "passed") if isinstance(data.get(k), bool)}
                if summary:
                    checks.append(dict(source=score_path.relative_to(project).as_posix(),
                                       sha256=digest(score_path), **summary))
        pretty_time = datetime.strptime(date + time, "%Y%m%d%H%M%S").strftime("%Y-%m-%d %H:%M:%S")
        status = outcome_label(scores, checks)
        title = f"{LABELS.get(family, family)} · {pretty_time} UTC · {status.lower()}"
        if partial:
            title += " · partial recording"
        entries.append(dict(recording=public, sha256=fingerprint, group=family,
                            utc=pretty_time, title=title, outcome=status,
                            sources=sorted(path.as_posix() for path in paths),
                            measurements=parents, marked_partial=partial, outcomes=scores, score_checks=checks))
    assert not (set(previous) - sources.keys()), "A previously published trial lost its evidence reference"
    entries.sort(key=lambda entry: (entry["group"], entry["recording"]))
    report = dict(guide=GUIDE.as_posix(), guide_sha256=digest(project/GUIDE),
                  measurements=receipts, recordings=entries)
    write_or_check(HERE / "trials.json", report, check)
    write_or_check(manifest_path, pins, check)
    index = HERE / "RECORDINGS.md"
    table = recording_index(entries)
    if not index.exists() or index.read_text() != table:
        if check:
            raise ValueError(f"Out of date: {index}")
        index.write_text(table)
    print(f"{len(receipts)} guide measurements, {len(entries)} distinct fixture recordings")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    collect(args.project.resolve(), args.check)
