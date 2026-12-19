"""Stream the benchmark's Debian runtime as a tar. Compress it on the worker host."""

import argparse
from pathlib import Path
import subprocess


def bundle(project, notebook, browsers):
    systems = [
        "bin", "sbin", "lib", "lib64", "usr/bin", "usr/sbin", "usr/include",
        "usr/lib", "usr/lib64", "usr/libexec", "usr/share", "etc/fonts",
        "etc/alternatives", "etc/ld.so.cache", "etc/ld.so.conf",
        "etc/ld.so.conf.d", "etc/nsswitch.conf",
    ]
    parts = [project / ".venv", project / "official", notebook]
    for name in ("chromium_headless_shell-1223", "chromium-1223", "ffmpeg-1011"):
        parts.append(browsers / name)
    for pattern in ("*.py", "*.c"):
        parts.extend(sorted(project.glob(pattern)))
    names = [p for p in systems if (Path("/") / p).exists()]
    names.extend(str(p.relative_to("/")) for p in parts)
    exclude = ["usr/lib/modules", "usr/lib/firmware", "usr/lib/debug",
               "usr/share/doc", "usr/share/man", "__pycache__"]
    subprocess.run(
        ["tar", "-C", "/", *("--exclude=" + name for name in exclude), "-cf", "-", *names],
        check=True,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "notebook", "browsers"):
        cli.add_argument(name, type=lambda p: Path(p).resolve(strict=True))
    bundle(**vars(cli.parse_args()))
