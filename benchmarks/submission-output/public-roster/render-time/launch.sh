#!/bin/bash
# Run on the KVM host as the existing QEMU service user.
set -euo pipefail
base=$(realpath "$1")
work=$(realpath "$2")
cd "$work"
test -r runtime.sqfs && test -r input/worker.sh
test ! -e boot.qcow2
qemu-img create -q -f qcow2 -F qcow2 -b "$base" boot.qcow2
truncate -s 1G work.img
mkfs.ext4 -q -F -m 0 -L contest-work work.img
cp /usr/share/OVMF/OVMF_VARS_4M.fd firmware-vars.fd
printf 'instance-id: sdcp-contest-worker\nlocal-hostname: contest-worker\n' > meta-data
cloud-localds seed.img input/worker.sh meta-data
exec qemu-system-x86_64 -name sdcp-contest-worker -machine q35 -accel kvm -cpu host -smp 4 -m 1536 \
    -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
    -drive if=pflash,format=raw,file=firmware-vars.fd \
    -drive if=virtio,format=qcow2,file=boot.qcow2 \
    -drive if=virtio,format=raw,readonly=on,file=seed.img \
    -drive if=none,id=software,format=raw,readonly=on,cache=none,file=runtime.sqfs \
    -device virtio-blk-pci,drive=software,serial=contest-software \
    -drive if=virtio,format=raw,file=work.img \
    -virtfs local,path=input,mount_tag=contest_in,security_model=none,readonly=on \
    -virtfs local,path=output,mount_tag=contest_out,security_model=none \
    -nic none -device virtio-rng-pci -vga none -device virtio-vga -display none \
    -monitor none -serial file:serial.log -no-reboot
