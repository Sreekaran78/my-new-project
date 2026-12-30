# syntax=docker/dockerfile:1

FROM python:3.12-slim@sha256:aa943ce411423c7582288f18707ff66eddcbaeb510502d747a72aeb34f30d159

# For the agent run on your machine: run-agent.sh runs the agent in opencode, which searches files
# with ripgrep and can't download it offline. Harbor installs opencode at the start of the run,
# using curl, nodejs and npm. Installing them here saves the run several minutes of downloads,
# which can make it time out.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ripgrep curl ca-certificates nodejs npm \
    && rm -rf /var/lib/apt/lists/*

# The mesh tools the model may use, at fixed versions. Each has a wheel for both x86_64 and ARM
# Linux, so nothing is compiled here.
RUN pip install --no-cache-dir numpy==2.5.5 scipy==1.18.1 trimesh==5.2.5 networkx==3.7 manifold3d==4.0.0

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
