FROM sdcp-stock-practice
RUN apt-get update -qq && apt-get install -y --no-install-recommends \
    libegl1 libegl-mesa0 libgl1-mesa-dri \
    && test -f /usr/share/glvnd/egl_vendor.d/50_mesa.json \
    && rm -rf /var/lib/apt/lists/*
