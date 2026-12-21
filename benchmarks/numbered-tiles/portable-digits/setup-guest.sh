set -eu
cloud_status=0
cloud-init status --wait || cloud_status=$?
if [ "$cloud_status" -ne 0 ] && [ "$cloud_status" -ne 2 ]; then exit "$cloud_status"; fi
cloud-init status --format json > cloud-status.json || true
python3 -c 'import json;from pathlib import Path; r=json.loads(Path("cloud-status.json").read_bytes());assert not r.get("errors")'
tar xzf guest-inputs.tar.gz
python3 -c 'import hashlib;f=open("generalist-gaming-agent.zip","rb");assert hashlib.file_digest(f,"sha256").hexdigest()=="4389ccac9f11cadcd38c4a4cfd1fd742e86c602c0cd0381c607087a9e32301bb"'
sudo apt-get -o DPkg::Lock::Timeout=180 update -qq
sudo env DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=180 install -y -qq gcc libc6-dev libjpeg-dev python3-venv python3-dev fonts-dejavu-core unzip
unzip -q generalist-gaming-agent.zip -d official
python3 -m venv .venv
.venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt matplotlib
sudo .venv/bin/python -m playwright install-deps chromium
.venv/bin/python -m playwright install chromium --only-shell
.venv/bin/python -u guest_study.py > qualification.log 2>&1
sha256sum digits-evidence.tar.gz > digits-evidence.sha256
