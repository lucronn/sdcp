"""Run a stock-length maze on the two headless gateway images, on one native host."""

from argparse import ArgumentParser
from pathlib import Path
import os
import platform
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
HOSTED = HERE.parents[1] / "submission-output/public-roster/hosted-linux"
sys.path.insert(0, str(HOSTED))
from hosted_runner import arguments, log_container, output, runtime, save, wait_for_participant

STOCK = "sdcp-stock-practice"
MESA = "sdcp-maze-mesa"
MOUNT = "/kaggle/input/competitions/generalist-gaming-agent"
ORDERS = {"x86_64": ("stock", "mesa"), "aarch64": ("mesa", "stock")}


def play(stage, folder, profile):
    folder.mkdir()
    # Each pair shares the staged read-only files; every writable mount is fresh.
    for name in ("kit", "sdcp-contest.ipynb"):
        (folder / name).symlink_to(stage / name)
    (folder / "hosts").write_text("127.0.0.1 localhost inference_server gateway\n")
    (folder / "shared").mkdir()
    participant = folder / "participant"
    gateway = folder / "gateway"
    participant.mkdir()
    gateway.mkdir()
    image = MESA if profile == "mesa" else STOCK
    machine = runtime(image)
    machine["egl_vendor_present"] = subprocess.run(
        ["docker", "run", "--rm", "--network", "none", image, "test", "-f",
         "/usr/share/glvnd/egl_vendor.d/50_mesa.json"]
    ).returncode == 0
    save(folder / "machine.json", machine)
    name = f"sdcp-maze-{profile}-{os.getpid()}"
    server = arguments(folder, STOCK, "participant", participant, MOUNT, "none")
    output(*server, "--detach", "--name", name, STOCK, "python", "/rehearse.py", "--cells")
    try:
        wait_for_participant(name)
        cmd = arguments(folder, image, "gateway", gateway, MOUNT, "container:" + name)
        settings = {"GGA_GAMES": "blarglike"}
        if profile == "mesa":
            settings["EGL_PLATFORM"] = "surfaceless"
        for var, value in settings.items():
            cmd.extend(["-e", f"{var}={value}"])
        launch = {"gateway_settings": settings, "participant_image": STOCK, "gateway_image": image}
        save(folder / "launch.json", launch)
        print(f"{platform.machine()} starting the {profile} ten-minute maze", flush=True)
        started = time.monotonic()
        with (gateway / "process.log").open("w", buffering=1) as log:
            with subprocess.Popen(
                [*cmd, "--rm", image, "python", "-m", "kaggle_evaluation.gga_gateway"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            ) as process:
                for line in process.stdout:
                    log.write(line)
                    if line.startswith("[GGA]") or "wall-clock cap" in line or "Mesa" in line:
                        print(line.rstrip(), flush=True)
                status = process.wait()
        launch.update(exit_code=status, gateway_wall_s=round(time.monotonic() - started, 3))
        save(folder / "launch.json", launch)
        if status:
            raise RuntimeError(f"{profile} gateway exited {status}")
    finally:
        try:
            log_container(name, participant / "process.log")
        finally:
            subprocess.run(["docker", "rm", "--force", name], check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    order = ORDERS[platform.machine()]
    save(args.out / "order.json", list(order))
    errors = {}
    for profile in order:
        try:
            play(args.stage.resolve(), args.out.resolve() / profile, profile)
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            errors[profile] = str(error)
            print(f"{profile} failed: {error}", file=sys.stderr, flush=True)
    if errors:
        save(args.out / "errors.json", errors)
        raise SystemExit(1)
