"""Apply the local-only scheduling option to the host's ordinary practice launcher."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(
            "Expected one matching point in the installed practice launcher"
        )
    return source.replace(old, new)


def stage(project, directory):
    project = project.resolve()
    original = project / "practice_notebook.py"
    code = original.read_text()
    command = "    command = [sys.executable, str(Path(__file__).resolve()), serve_mode, str(notebook)]"
    code = replace_once(
        code,
        command,
        command.replace(
            "[sys.executable", "[*getattr(args, 'notebook_prefix', ()), sys.executable"
        ),
    )
    cli = "        options = parser.parse_args()"
    code = replace_once(
        code,
        cli,
        """        parser.add_argument('--separate-notebook-cpu', action='store_true',
                            help='Run the local notebook on one CPU and the organizer and browser on the others (Linux).')
"""
        + cli,
    )
    normal = "        with official_dataset(options.official.resolve()) as data:\n            practice(options, data)"
    code = replace_once(
        code,
        normal,
        """        from practice_cpu import notebook_cpu
        with notebook_cpu(options.separate_notebook_cpu) as options.notebook_prefix:
            with official_dataset(options.official.resolve()) as data:
                practice(options, data)""",
    )
    directory.mkdir()
    for module in project.glob("*.py"):
        if module.name not in {original.name, "practice_cpu.py"}:
            (directory / module.name).symlink_to(module)
    launcher = directory / original.name
    launcher.write_text(code)
    shutil.copyfile(HERE / "practice_cpu.py", directory / "practice_cpu.py")
    return dict(
        original=digest(original),
        launcher=digest(launcher),
        helper=digest(directory / "practice_cpu.py"),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(stage(args.project, args.directory), indent=2))
