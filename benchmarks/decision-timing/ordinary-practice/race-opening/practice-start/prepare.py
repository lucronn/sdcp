"""Stage each host's ordinary practice runner and one change to its import order."""

import argparse
from hashlib import sha256
from pathlib import Path


ORIGINAL = {
    "mac": "6a6ad67e9527f103459a659e6636281afaebfc6772d621a0e03ef4f7316f6094",
    "linux": "d6d20379cc98c6aea6780bfce948e0077b9be139c6b03385e45c1b709be2da38",
}


def revised(source):
    scoring = "    import polars as pl\n    from submission_output import classify\n"
    early = "def practice(args, official):\n" + scoring + "\n"
    listener = "        try:\n            port, notebook_hash = wait_for_server(proc, server_dir)\n"
    assert source.count(early) == source.count(listener) == 1
    after_start = (
        "        try:\n"
        "            # Load the gateway while the independent notebook child starts.\n"
        "            from importlib import import_module\n"
        "            import polars as pl\n"
        "            from submission_output import classify\n"
        "\n"
        "            import_module('kaggle_evaluation.gga_gateway')\n"
        "            port, notebook_hash = wait_for_server(proc, server_dir)\n"
    )
    return source.replace(early, "def practice(args, official):\n").replace(listener, after_start)


def stage(project, work, host):
    original = (project / "practice_notebook.py").read_bytes()
    assert sha256(original).hexdigest() == ORIGINAL[host]
    for tag in ("control", "trial"):
        folder = work / tag
        folder.mkdir()
        for src in project.glob("*.py"):
            if src.name != "practice_notebook.py":
                (folder / src.name).symlink_to(src.resolve())
        (folder / "practice_assets").symlink_to((project / "practice_assets").resolve())
        content = original if tag == "control" else revised(original.decode()).encode()
        (folder / "practice_notebook.py").write_bytes(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("host", choices=ORIGINAL)
    args = parser.parse_args()
    stage(args.project.resolve(), args.work.resolve(), args.host)
