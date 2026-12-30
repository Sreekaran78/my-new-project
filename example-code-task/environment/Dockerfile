# syntax=docker/dockerfile:1

FROM python:3.12-slim@sha256:aa943ce411423c7582288f18707ff66eddcbaeb510502d747a72aeb34f30d159

# For the agent run on your machine: run-agent.sh runs the agent in opencode, which searches files
# with ripgrep and can't download it offline. Harbor installs opencode at the start of the run,
# using curl, nodejs and npm. Installing them here saves the run several minutes of downloads,
# which can make it time out. Node.js also runs the task's code, and curl downloads three.js below.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ripgrep curl ca-certificates nodejs npm \
    && rm -rf /var/lib/apt/lists/*

# three.js 0.187.0, from the npm registry, checked against its SHA-256. It has no dependencies,
# so it's unpacked into /opt/js/node_modules, and /node_modules links there, so that
# `import ... from 'three'` works in a script in any folder, as Node looks up through the parent
# folders for it.
RUN curl -fsSL -o /tmp/three.tgz https://registry.npmjs.org/three/-/three-0.187.0.tgz \
    && echo "ff540832ded0cfe919764d24a3d88f3e2a05f23303f876423e4f893841e90728  /tmp/three.tgz" | sha256sum -c - \
    && mkdir -p /opt/js/node_modules/three \
    && tar -xzf /tmp/three.tgz -C /opt/js/node_modules/three --strip-components=1 --no-same-owner \
    && rm /tmp/three.tgz \
    && ln -s /opt/js/node_modules /node_modules

RUN useradd --create-home agent \
    && mkdir -p /logs/artifacts /home/agent/data \
    && chown agent:agent /logs/artifacts

# The model saves its answer in /home/agent/output/. Leave this line as it is.
RUN ln -s /logs/artifacts /home/agent/output

# Every input file goes in environment/data/. This line runs fetch_datasets.py to put each one in
# /home/agent/data/. Only files the model may see go there, never held-out answers or tests. It
# needs Python 3.11 or later. Keep the line exactly as it is.
RUN --mount=type=bind,target=/context python3 /context/fetch_datasets.py /context /home/agent/data

WORKDIR /home/agent
