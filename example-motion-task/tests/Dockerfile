# syntax=docker/dockerfile:1

FROM python:3.12-slim@sha256:aa943ce411423c7582288f18707ff66eddcbaeb510502d747a72aeb34f30d159

# numpy alone: grade.py reads the clip as data, with its own BVH reader, forward kinematics and
# Euler rotations, so it shares no code with the solution's scipy.
RUN pip install --no-cache-dir numpy==2.5.5

# The user the grader runs the model's code as (sandbox.py), which test.sh needs. This grader
# reads the clip as data and runs nothing the model wrote. It owns nothing here.
RUN useradd --no-create-home --shell /usr/sbin/nologin runner

WORKDIR /app
COPY . /tests/
