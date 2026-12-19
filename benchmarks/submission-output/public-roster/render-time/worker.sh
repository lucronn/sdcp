#!/bin/bash
# Cloud-init runs this once in the disposable offline KVM guest.
set -euo pipefail
mkdir -p /mnt/contest-input /mnt/contest-output /mnt/contest-runtime /mnt/contest-work
mount -t 9p -o trans=virtio,version=9p2000.L,ro contest_in /mnt/contest-input
mount -t 9p -o trans=virtio,version=9p2000.L contest_out /mnt/contest-output
input=/mnt/contest-input
out=/mnt/contest-output
runtime=/mnt/contest-runtime
scratch=/mnt/contest-work
exec > >(tee -a "$out/worker.log" /dev/ttyS0) 2>&1
trap 'rc=$?; printf "%s\n" "$rc" > "$out/worker-exit.txt"; sync; poweroff' EXIT
mount -t squashfs -o ro /dev/disk/by-id/virtio-contest-software "$runtime"
mount -L contest-work "$scratch"
mkdir -p "$scratch/work" "$scratch/home/.cache/ms-playwright" "$scratch/home/Projects/generalist-gaming-agent" /work /home/sdcp /etc/fonts
cp "$input/"{measure.py,capture.sh,rehearse.py,retain.py} "$scratch/work/"
chown -R 1000:1000 "$scratch/work" "$scratch/home"
project=/home/sdcp/Projects/generalist-gaming-agent
book="$project/runs/verified-notebooks/by-sha256/$(cat "$input/notebook.sha256").ipynb"
as_player() {
    # Mount the packaged software in the job's own mount namespace. The stock
    # rehearsal then builds its normal participant and gateway sandboxes.
    unshare --mount --propagation private /bin/sh -ec '
        runtime=$1 scratch=$2
        shift 2
        for path in /usr /etc/fonts /etc/alternatives /etc/ld.so.cache /etc/ld.so.conf /etc/ld.so.conf.d /etc/nsswitch.conf; do
            mount --bind "$runtime$path" "$path"
        done
        mount --bind "$scratch/home" /home/sdcp
        mount --bind "$scratch/work" /work
        for path in /home/sdcp/Projects/generalist-gaming-agent /home/sdcp/.cache/ms-playwright; do
            mount --bind "$runtime$path" "$path"
        done
        exec setpriv --reuid=1000 --regid=1000 --clear-groups env -i HOME=/home/sdcp USER=sdcp LANG=C.UTF-8 PATH=/usr/bin:/bin "$@"
    ' contest-job "$runtime" "$scratch" "$@"
}
as_player /usr/bin/python3 -c 'import os,platform; print(platform.release(), sorted(os.sched_getaffinity(0)))'
as_player /usr/bin/sha256sum "$book"
for name in worker-1 worker-2; do
    as_player /bin/sh /work/capture.sh "$project" "$book" "/work/$name" || { cp "$scratch/work/$name.log" "$out/"; exit 1; }
    cp "$scratch/work/$name.tar.xz" "$out/$name.partial"
    mv "$out/$name.partial" "$out/$name.tar.xz"
done
printf 'Short mazes finished. Waiting for qualification.\n'
for ((i=0; i<1800; i++)); do
    if test -f "$input/stop"; then exit 0; fi
    if test -f "$input/run-stock"; then break; fi
    sleep 1
done
test -f "$input/run-stock"
as_player "$project/.venv/bin/python" /work/rehearse.py --public-roster "$book" "$project/official" "$project/.venv" /home/sdcp/.cache/ms-playwright /work/proof > "$out/stock-launcher.log" 2>&1 &
stock_pid=$!
# Mirror stdout to the host as each game ends; the public proof uses the original.
while kill -0 "$stock_pid" 2>/dev/null; do
    if test -f "$scratch/work/proof/gateway/process.log"; then
        cp "$scratch/work/proof/gateway/process.log" "$out/stock-live.partial"
        mv "$out/stock-live.partial" "$out/stock-live.log"
    fi
    sleep 5
done
wait "$stock_pid"
as_player "$project/.venv/bin/python" /work/retain.py /work/proof "$book" "$project/official" /work/rehearse.py /work/stock
tar -czf "$out/stock.partial" -C "$scratch/work" stock
mv "$out/stock.partial" "$out/stock.tar.gz"
