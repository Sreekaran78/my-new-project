# Runs code the model wrote, so that it can't change its own grade. grade.py and test.sh use it.
#
# The grader runs as root, in a sandbox of its own. run() runs a command there:
# - as the user runner, which the grader's Dockerfile makes, and which owns nothing else: test.sh
#   makes the tests folder, with the answer key, readable by root alone;
# - in a new folder holding only the files it's given, inside a folder runner can't change;
# - unable to gain any other user's rights, with a time limit, and with a limit on the size of
#   any file it writes;
# - handing its output back on stdout, into a file only the grader can open;
# and afterwards it stops every process runner has, so nothing the code started keeps running.
#
# Harbor's log folder, /logs/verifier, is writable by every user, and Harbor takes the score from
# whatever reward file is there. So test.sh calls stop_all() again once grading is done, and then
# deletes any reward file before it writes the real one.
import ctypes
import os
import pwd
import resource
import shutil
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

USER = "runner"
# The largest file the code may write, stdout included, and the most of its output kept.
MAX_FILE_BYTES = 64_000_000
MAX_STDERR_BYTES = 100_000
PR_SET_NO_NEW_PRIVS = 38


@dataclass
class Result:
    status: int | None  # the exit status, negative for a signal, or None if it ran out of time
    stdout: bytes
    stderr: bytes


def _drop_rights() -> None:
    # Runs in the new process, once it is runner, just before the command starts. No setuid
    # program can then give it other rights, and it can't write a file bigger than MAX_FILE_BYTES.
    if ctypes.CDLL(None, use_errno=True).prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "prctl(PR_SET_NO_NEW_PRIVS) failed")
    resource.setrlimit(resource.RLIMIT_FSIZE, (MAX_FILE_BYTES, MAX_FILE_BYTES))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def run(command: list[str], files: dict[str, Path | bytes], timeout_sec: float, stdin: bytes = b"",
        env: dict[str, str] | None = None, links: dict[str, str] | None = None) -> Result:
    """Run command as runner, in a new folder holding files, {name: a path to copy, or the bytes
    to write}, and symbolic links, {name: target}. {work} in the command stands for the folder's
    path. Returns its exit status and output."""
    if os.geteuid() != 0:
        raise RuntimeError("the grader must run as root, to run the model's code as another user")
    account = pwd.getpwnam(USER)
    with tempfile.TemporaryDirectory() as private:
        # runner may pass through this folder to its own, but can't list it or change it.
        os.chmod(private, 0o711)
        work = Path(private, "work")
        work.mkdir()
        for name, content in files.items():
            if isinstance(content, bytes):
                (work / name).write_bytes(content)
            else:
                shutil.copyfile(content, work / name)
            os.chown(work / name, account.pw_uid, account.pw_gid)
        for name, target in (links or {}).items():
            (work / name).symlink_to(target)
        os.chown(work, account.pw_uid, account.pw_gid)
        command = [part.replace("{work}", str(work)) for part in command]

        with open(Path(private, "stdin"), "w+b") as stdin_file, \
                open(Path(private, "stdout"), "w+b") as stdout_file, \
                open(Path(private, "stderr"), "w+b") as stderr_file:
            stdin_file.write(stdin)
            stdin_file.seek(0)
            process = subprocess.Popen(
                command, cwd=work, stdin=stdin_file, stdout=stdout_file, stderr=stderr_file,
                env={"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(work), "LANG": "C.UTF-8", **(env or {})},
                user=account.pw_uid, group=account.pw_gid, extra_groups=[],
                start_new_session=True, preexec_fn=_drop_rights,
            )
            try:
                status = process.wait(timeout=timeout_sec)
            except subprocess.TimeoutExpired:
                status = None
            finally:
                stop_all()
                process.wait()
            stdout_file.seek(0)
            stderr_file.seek(0)
            return Result(status, stdout_file.read(MAX_FILE_BYTES), stderr_file.read(MAX_STDERR_BYTES))


def _processes_of(uid: int) -> list[int]:
    """Every live process that has uid as any of its user IDs. Zombies are already dead."""
    found = []
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            status = Path("/proc", entry, "status").read_text()
        except OSError:
            continue  # it has just exited
        fields = dict(line.split(":", 1) for line in status.splitlines() if ":" in line)
        uids = [int(value) for value in fields.get("Uid", "").split()]
        if uid in uids and fields.get("State", "").split()[:1] not in (["Z"], ["X"]):
            found.append(int(entry))
    return found


def stop_all() -> None:
    """Stop every process runner has, including any that left the process group it started in."""
    uid = pwd.getpwnam(USER).pw_uid
    for _ in range(500):
        processes = _processes_of(uid)
        if not processes:
            return
        for pid in processes:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        time.sleep(0.01)
    raise RuntimeError(f"processes running as {USER} wouldn't stop")
