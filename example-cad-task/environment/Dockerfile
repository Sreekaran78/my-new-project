# syntax=docker/dockerfile:1

FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0

# For the agent run on your machine: run-agent.sh runs the agent in opencode, which searches files
# with ripgrep and can't download it offline. Harbor installs opencode at the start of the run,
# using curl, nodejs and npm. Installing them here saves the run several minutes of downloads,
# which can make it time out. curl also downloads FreeCAD below, which needs ca-certificates.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ripgrep curl ca-certificates nodejs npm \
    && rm -rf /var/lib/apt/lists/*

# FreeCAD 26.3: the official Linux build for this machine's architecture, checked against its
# SHA-256. It brings its own Python 3.13, OpenCascade 8.0 kernel and libraries, and runs with no
# screen. It comes as an AppImage, which can't run as one inside a container, so this unpacks it to
# /opt/freecad and lets every user read it, in one step so the image doesn't keep a second copy.
# The AppImage marker in bytes 8 to 10 stops it from running under emulation, such as an x86_64
# build on an ARM Mac, so the dd line zeroes them once the checksum has passed. Unpacking doesn't need them.
# The .pth file lets FreeCAD's Python import FreeCAD directly, and that Python becomes python3.
ARG TARGETARCH
RUN case "$TARGETARCH" in \
        amd64) arch=x86_64 sha=e2028091b1e4168ce75f62f49e9a6694932f7865911a712efed1368ee96c39b2 ;; \
        arm64) arch=aarch64 sha=6615a77b55c613bb5b9faeff87c37ef74cd6c67458b3c2af619fa1ebdfe8c181 ;; \
        *) echo "FreeCAD has no Linux build for $TARGETARCH" >&2; exit 1 ;; \
    esac \
    && curl -fsSL -o /tmp/FreeCAD.AppImage \
        "https://github.com/FreeCAD/FreeCAD/releases/download/26.3/FreeCAD_26.3-Linux-$arch.AppImage" \
    && echo "$sha  /tmp/FreeCAD.AppImage" | sha256sum -c - \
    && head -c 3 /dev/zero | dd of=/tmp/FreeCAD.AppImage bs=1 seek=8 conv=notrunc status=none \
    && chmod +x /tmp/FreeCAD.AppImage \
    && cd /opt && /tmp/FreeCAD.AppImage --appimage-extract > /dev/null \
    && mv /opt/squashfs-root /opt/freecad && rm /tmp/FreeCAD.AppImage \
    && chmod -R a+rX /opt/freecad \
    && echo /opt/freecad/usr/lib > "$(/opt/freecad/usr/bin/python -c 'import site; print(site.getsitepackages()[0])')/freecad-lib.pth" \
    && ln -s /opt/freecad/usr/bin/python /usr/local/bin/python3 \
    && ln -s /opt/freecad/usr/bin/python /usr/local/bin/python \
    && ln -s /opt/freecad/usr/bin/freecadcmd /usr/local/bin/freecadcmd

# FreeCAD's Python finds no CA certificates unless FreeCAD's launcher, which python3 skips, sets
# SSL_CERT_FILE. So it can't check an https download, such as the ones the fetch_datasets.py line
# below makes on the portal. This points it at Debian's, from ca-certificates above.
ENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt

RUN useradd --create-home agent \
    && mkdir -p /logs/artifacts /home/agent/data \
    && chown agent:agent /logs/artifacts

# The model saves its answer in /home/agent/output/. Leave this line as it is.
RUN ln -s /logs/artifacts /home/agent/output

# Every input file goes in environment/data/. This line runs fetch_datasets.py to put each one in
# /home/agent/data/. Only files the model may see go there, never held-out answers or tests. It
# needs Python 3.11 or later, able to check https certificates, as on the portal it downloads each
# file. Keep the line exactly as it is.
RUN --mount=type=bind,target=/context python3 /context/fetch_datasets.py /context /home/agent/data

WORKDIR /home/agent
