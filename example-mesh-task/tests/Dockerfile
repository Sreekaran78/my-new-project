# syntax=docker/dockerfile:1

FROM python:3.12-slim@sha256:aa943ce411423c7582288f18707ff66eddcbaeb510502d747a72aeb34f30d159

# The grader reads the OBJ file and measures the mesh with numpy alone. It doesn't need the mesh
# libraries the model has: an OBJ file reads the same whatever wrote it.
RUN pip install --no-cache-dir numpy==2.5.5

# The user test.sh and sandbox.py stop and clean up after, as in every example. This grader
# reads the model's OBJ file as data and never runs anything the model wrote, so runner owns
# nothing here and runs nothing.
RUN useradd --no-create-home --shell /usr/sbin/nologin runner

WORKDIR /app
COPY . /tests/
