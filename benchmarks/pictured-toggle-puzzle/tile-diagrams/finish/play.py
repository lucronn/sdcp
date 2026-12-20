"""Play registered Flip comparisons in separate windows using the published SDCP controller."""

import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from IPython.core.interactiveshell import InteractiveShell

from desktop.form_runtime import form_runtime_client
from desktop.game_runtime import NativeSampler
from desktop.input_client import InputClient
from game_window import close_game, open_game
from play_series import locate


def prepare(root, role, identity):
    raw = (root / (role + ".ipynb")).read_bytes()
    assert sha256(raw).hexdigest() == identity[role]["notebook_sha256"]
    runtime = root / (role + "-runtime")
    if not runtime.exists():
        runtime.mkdir()
        original = Path.cwd()
        try:
            os.chdir(runtime)
            cells = [c for c in json.loads(raw)["cells"] if c["cell_type"] == "code"]
            assert cells[-1]["id"] == "server"
            for cell in cells[:-1]:
                InteractiveShell.instance().run_cell("".join(cell["source"])).raise_error()
        finally:
            os.chdir(original)
    assert sha256((runtime / "tile_toggle.py").read_bytes()).hexdigest() == identity[role]["module_sha256"]
    assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == identity["agent_sha256"]
    return runtime


async def play(root, official):
    spec = json.loads((root / "protocol.json").read_bytes())
    roles = spec["roles"]
    registered_roles = dict.fromkeys(role for _, _, role in spec["games"])
    if not registered_roles:
        return
    runtimes = {role: prepare(root, role, roles) for role in registered_roles}
    layout_reader = runtimes.get("guarded") or next(iter(runtimes.values()))
    sys.path.insert(0, str(layout_reader))
    from tile_toggle import _read_layout

    output = root / "external"
    output.mkdir(exist_ok=True)
    async with form_runtime_client() as bridge:
        view = NativeSampler(bridge)
        for name, board, role in spec["games"]:
            folder = output / name
            if (folder / "job.json").is_file():
                continue
            if folder.exists():
                raise RuntimeError(f"Unfinished attempt at {folder}")
            client = await InputClient().connect()
            try:
                if (await client.status())["leased"]:
                    raise RuntimeError("The desktop input is already in use")
            finally:
                await client.close()
            previous = str((await view.capture([402, 287, 248, 248])).surface)
            job = dict(board=board, role=role, notebook=roles[role]["notebook_sha256"],
                       previous_surface=previous, start_ns=time.monotonic_ns())
            open_game(folder, board)
            try:
                surface, viewport = await locate(view, previous, folder, _read_layout)
                job["surface"] = surface
                command = [sys.executable, root / "play_guest.py", "--runtime", runtimes[role],
                           "--official", official, "--protocol", root / "protocol.json",
                           "--out", folder / "take1", "--board", *map(str, viewport["board"]),
                           "--status", *map(str, viewport["status"]), "--surface", surface,
                           "--click-limit", "50"]
                with (folder / "controller.log").open("x") as log:
                    job["exit"] = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                                                 check=False).returncode
            except (RuntimeError, ValueError, TimeoutError) as error:
                job.update(exit=1, error=str(error))
            finally:
                close_game(folder)
                job["end_ns"] = time.monotonic_ns()
                (folder / "job.json").write_text(json.dumps(job, indent=2) + "\n")
            print(name, job["exit"], flush=True)
            await asyncio.sleep(0.8)


if __name__ == "__main__":
    asyncio.run(play(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()))
