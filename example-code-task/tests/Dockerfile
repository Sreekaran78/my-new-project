# syntax=docker/dockerfile:1

FROM python:3.12-slim@sha256:aa943ce411423c7582288f18707ff66eddcbaeb510502d747a72aeb34f30d159

# Node.js runs the scenes and the model's code, and Python checks the results. curl downloads
# three.js below.
RUN apt-get update \
    && apt-get install -y --no-install-recommends nodejs curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# three.js 0.187.0, installed exactly as in the model's sandbox (environment/Dockerfile).
RUN curl -fsSL -o /tmp/three.tgz https://registry.npmjs.org/three/-/three-0.187.0.tgz \
    && echo "ff540832ded0cfe919764d24a3d88f3e2a05f23303f876423e4f893841e90728  /tmp/three.tgz" | sha256sum -c - \
    && mkdir -p /opt/js/node_modules/three \
    && tar -xzf /tmp/three.tgz -C /opt/js/node_modules/three --strip-components=1 --no-same-owner \
    && rm /tmp/three.tgz \
    && ln -s /opt/js/node_modules /node_modules
RUN pip install --no-cache-dir numpy==2.5.5

# The user the grader runs the model's code as (sandbox.py). It owns nothing here.
RUN useradd --no-create-home --shell /usr/sbin/nologin runner

WORKDIR /app
COPY . /tests/
