# syntax=docker/dockerfile:1

FROM python:3.12-slim@sha256:aa943ce411423c7582288f18707ff66eddcbaeb510502d747a72aeb34f30d159

# The grader reads STEP files and measures solids with OpenCascade's own Python bindings (OCP),
# without the VTK viewer libraries. It doesn't need FreeCAD, which the model uses: a STEP file reads
# the same whatever wrote it. libgl1, libx11-6 and libexpat1 are system libraries the kernel loads,
# even with no screen.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libx11-6 libexpat1 \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir cadquery-ocp-novtk==7.9.3.1.1

# The user test.sh and sandbox.py stop and clean up after, as in every example. This grader
# reads the model's STEP files as data and never runs anything the model wrote, so runner owns
# nothing here and runs nothing.
RUN useradd --no-create-home --shell /usr/sbin/nologin runner

WORKDIR /app
COPY . /tests/
