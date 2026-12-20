# Appended to the existing offline worker setup by build_worker.py.
# The sampler runs in the guest, outside both organizer and participant.
set -euo pipefail
cat /proc/sys/kernel/random/boot_id > "$out/boot-id.txt"
uname -r > "$out/kernel.txt"
status=0
while read -r trial minutes storage; do
    [[ "$trial" =~ ^[a-zA-Z0-9-]+$ ]]
    [[ "$storage" == memory || "$storage" == disk ]]
    echo "Starting $trial"
    proof="/work/$trial"
    local_proof="$scratch$proof"
    record="$scratch/work/$trial-record"
    mkdir "$record"
    cmd=("$project/.venv/bin/python" /work/rehearse.py --game cavebots --minutes "$minutes")
    if [[ "$storage" == disk ]]; then cmd+=(--gateway-disk-temp); fi
    cmd+=("$book" "$project/official" "$project/.venv" /home/sdcp/.cache/ms-playwright "$proof")
    python3 -c 'import json,sys; print(json.dumps(sys.argv[1:]))' "${cmd[@]}" > "$record/argv.json"
    python3 "$input/guest_pressure.py" "$local_proof" "$record/pressure.jsonl" > "$record/sampler.log" 2>&1 &
    sampler=$!
    as_player "${cmd[@]}" > "$record/launcher.log" 2>&1 &
    player=$!
    while kill -0 "$player" 2>/dev/null; do
        if test -f "$local_proof/gateway/process.log"; then
            cp "$local_proof/gateway/process.log" "$out/$trial-live.partial"
            mv "$out/$trial-live.partial" "$out/$trial-live.log"
        fi
        sleep 3
    done
    rc=0
    wait "$player" || rc=$?
    echo "$rc" > "$record/launcher-exit.txt"
    if test "$rc" != 0; then status=1; fi
    kill -TERM "$sampler" 2>/dev/null || true
    wait "$sampler" || status=1
    gzip -n "$record/pressure.jsonl"
    if as_player "$project/.venv/bin/python" /work/retain.py "$proof" "$book" "$project/official" /work/rehearse.py "/work/$trial-stock" > "$record/retain.log" 2>&1; then
        mv "$scratch/work/$trial-stock" "$record/stock"
    else
        status=1
        for source in "$local_proof"/{gateway,participant,save-competition,save-dataset}/{process.log,result.json,gga_run_details.json,entry.json,submission.parquet}; do
            if test -f "$source"; then
                rel=${source#"$local_proof"/}
                install -D "$source" "$record/partial/$rel"
            fi
        done
    fi
    tar -cJf "$out/$trial.partial" -C "$record" .
    mv "$out/$trial.partial" "$out/$trial.tar.xz"
    echo "Recorded $trial (launcher $rc)"
done < "$input/schedule.tsv"
exit "$status"
