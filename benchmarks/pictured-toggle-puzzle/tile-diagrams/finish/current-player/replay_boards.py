"""Replay the unmodified notebook on original JPEGs through the organizer's Action type."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from build_trial import HERE, PARENT

ARCHIVES = ("guarded-finish", "random-repeat", "fixed-guarded", "random-guarded")


def materialize(book, runtime):
    for cell in json.loads(book.read_bytes())["cells"]:
        source = "".join(cell["source"])
        if source.startswith("%%writefile "):
            header, body = source.split("\n", 1)
            name = header[len("%%writefile ") :]
            assert name == Path(name).name
            (runtime / name).write_text(body)


def run_board(book, sdk, folder, opening_only):
    ids = json.loads((HERE / "identity.json").read_bytes())
    role = "parent" if opening_only else "candidate"
    assert sha256(book.read_bytes()).hexdigest() == ids[role]
    with TemporaryDirectory() as tmp, tarfile.open(folder / "take1.tar.gz") as tape:
        runtime = Path(tmp)
        materialize(book, runtime)
        assert (
            sha256((runtime / "agent.py").read_bytes()).hexdigest()
            == ids[role + "_agent"]
        )
        if role == "candidate":
            assert (
                sha256((runtime / "tile_toggle.py").read_bytes()).hexdigest()
                == ids["module"]
            )
        sys.path[:0] = [tmp, str(sdk.resolve())]
        from agent import Agent
        from gga.protocol import Action

        player = Agent()
        meta = json.load(tape.extractfile("take1/meta.json"))
        rows = [json.loads(line) for line in tape.extractfile("take1/turns.jsonl")]
        assert rows
        cut = next(
            (i + 1 for i, row in enumerate(rows) if row["tool"] == "click"), len(rows)
        )
        actions = []
        for row in rows[:cut] if opening_only else rows:
            key = row["image"]
            jpeg = tape.extractfile("take1/pictures/" + key + ".jpg").read()
            assert sha256(jpeg).hexdigest() == key
            observation = SimpleNamespace(
                info=meta["info"],
                image=jpeg,
                frame=row["frame"],
                elapsed_s=row["elapsed_s"],
                last_action=row["last_action"],
                held={},
                program=[],
                frames=[],
            )
            move = player.step(observation, [])
            assert isinstance(move, Action)
            result = [row["frame"], key, move.tool, move.params]
            actions.append(result)
            if not opening_only:
                assert result[2:] == [row["tool"], row["params"]], (
                    folder.name,
                    row["frame"],
                )
        return dict(
            notebook=ids[role],
            turns=len(actions),
            clicks=sum(a[2] == "click" for a in actions),
            first=actions[0],
            last=actions[-1],
            digest=sha256(
                json.dumps(actions, separators=(",", ":"), sort_keys=True).encode()
            ).hexdigest(),
        )


def series(candidate, sdk, fresh=True):
    def run(book, folder, role):
        return json.loads(
            subprocess.check_output(
                [sys.executable, __file__, "one", book, sdk, folder, role]
            )
        )

    result = {
        name: run(candidate, HERE.parent / name, "candidate") for name in ARCHIVES
    }
    if fresh and (HERE / "fresh-random/take1.tar.gz").exists():
        result["fresh-current"] = run(PARENT, HERE / "fresh-random", "parent")
        result["fresh-trial"] = run(candidate, HERE / "fresh-random", "candidate")
    return result


if __name__ == "__main__":
    if sys.argv[1] == "one":
        report = run_board(*map(Path, sys.argv[2:5]), sys.argv[5] == "parent")
    else:
        report = series(*map(Path, sys.argv[2:4]), fresh=sys.argv[1] == "all")
    print(json.dumps(report, indent=2))
