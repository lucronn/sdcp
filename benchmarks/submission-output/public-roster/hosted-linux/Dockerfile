FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979
ENV DEBIAN_FRONTEND=noninteractive PLAYWRIGHT_BROWSERS_PATH=/opt/browsers
RUN apt-get update -qq && apt-get install -y --no-install-recommends ca-certificates gcc g++ libc6-dev libjpeg-dev python3-dev python3-venv fonts-dejavu-core fonts-dejavu-mono && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/stock-requirements.txt
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r /tmp/stock-requirements.txt && /opt/venv/bin/python -m playwright install --with-deps --only-shell chromium && chmod -R a+rX /opt/browsers && rm -rf /var/lib/apt/lists/*
ENV PATH=/opt/venv/bin:/usr/bin:/bin HOME=/tmp LANG=C.UTF-8 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /kaggle/working
