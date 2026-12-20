#!/bin/bash
set -euo pipefail
base=$(realpath "$1")
software=$(realpath "$base/1536/runtime.sqfs")
os_base=$(realpath "$2")
evidence=$(realpath "$3")
for mib in 1536 2560; do
    worker="$base/$mib"
    unit="sdcp-contest-cave-ram$mib-20261220-game"
    systemctl is-active --quiet sdcp-desktop-vm.service
    test ! -e "$worker/boot.qcow2"
    test ! -e "$worker/output/worker-exit.txt"
    runuser -u sdcp-host -- test -r "$worker/input/worker.sh"
    systemd-run --unit="$unit" --slice=user-997.slice --uid=sdcp-host --property="WorkingDirectory=$worker" /bin/bash "$worker/launch.sh" "$os_base" "$worker"
    python3 "$base/unit_memory.py" "$base" --label "$mib" --unit "$unit.service" > "$worker/output/memory-watch.log" 2>&1 &
    memory_pid=$!
    for ((i=0; i<90; i++)); do
        if test -S "$worker/observer.sock"; then break; fi
        if ! systemctl is-active --quiet "$unit"; then break; fi
        sleep 1
    done
    if ! test -S "$worker/observer.sock"; then
        kill "$memory_pid" 2>/dev/null || true
        wait "$memory_pid" || true
        exit 1
    fi
    trace_rc=0
    python3 "$base/observe.py" "$worker" "$software" "$unit" "$evidence" cached --memory-mib "$mib" > "$worker/output/device-watch.log" 2>&1 || trace_rc=$?
    while systemctl is-active --quiet "$unit"; do sleep 2; done
    memory_rc=0
    wait "$memory_pid" || memory_rc=$?
    journalctl -u "$unit" -o json --no-pager --output-fields=MESSAGE,MESSAGE_ID,INVOCATION_ID,UNIT > "$worker/output/unit-journal.jsonl"
    printf '%d %d\n' "$trace_rc" "$memory_rc" > "$worker/output/observer-exits.txt"
    systemctl is-active sdcp-desktop-vm.service > "$worker/output/desktop-status.txt"
done
