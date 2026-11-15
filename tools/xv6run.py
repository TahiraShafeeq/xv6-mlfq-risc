#!/usr/bin/env python3
"""Run simple xv6 commands with a guest wait-status sentinel and bounded QEMU.
Usage: xv6run.py kernel fs.img seconds-per-command "command args" ...
QEMU must be an executable path or resolvable name (env QEMU); CPUS defaults 1.
The image must include user/runstatus. Shell pipelines/redirections are rejected.
"""
import os
import re
import secrets
import select
import shlex
import shutil
import subprocess
import sys
import time


class RunFailure(RuntimeError):
    pass


def run(kernel, fsimg, timeout, commands):
    executable = shutil.which(os.environ.get("QEMU", "qemu-system-riscv64"))
    if not executable:
        raise RunFailure("QEMU executable not found")
    cpus = int(os.environ.get("CPUS", "1"))
    if cpus < 1 or cpus > 8 or timeout <= 0:
        raise RunFailure("invalid CPU count or timeout")
    q = subprocess.Popen(
        [executable, "-machine", "virt", "-bios", "none", "-kernel", kernel,
         "-m", "128M", "-smp", str(cpus), "-nographic",
         "-global", "virtio-mmio.force-legacy=false",
         "-drive", f"file={fsimg},if=none,format=raw,id=x0",
         "-device", "virtio-blk-device,drive=x0,bus=virtio-mmio-bus.0"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def read_prompt(seconds):
        data = b""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            ready, _, _ = select.select([q.stdout], [], [], min(.2, max(0, deadline-time.monotonic())))
            if ready:
                chunk = os.read(q.stdout.fileno(), 4096)
                if not chunk:
                    raise RunFailure("unexpected EOF from QEMU")
                data += chunk
                sys.stdout.write(chunk.decode(errors="replace").replace("\r", ""))
                sys.stdout.flush()
                text = data.decode(errors="replace").replace("\r", "")
                if re.search(r"\bpanic:|(?m:^\s*kernel panic\b)", text, re.I):
                    raise RunFailure("kernel panic")
                if data.endswith(b"$ "):
                    return text
        raise RunFailure(f"TIMEOUT after {seconds}s")

    try:
        read_prompt(float(os.environ.get("BOOT_TIMEOUT", "60")))
        for command in commands:
            args = shlex.split(command)
            if not args or any(re.search(r"[\s|;&<>]", a) for a in args):
                raise RunFailure("only simple executable/argument commands are supported")
            token = secrets.token_hex(8)
            wire = "runstatus " + token + " " + " ".join(args)
            if len(wire) >= 99:
                raise RunFailure("command exceeds xv6 shell input buffer")
            print(f"\nHOST COMMAND: {command}", flush=True)
            q.stdin.write((wire + "\n").encode())
            q.stdin.flush()
            text = read_prompt(timeout)
            statuses = re.findall(rf"(?m)^__XV6_STATUS_{token}__=(-?\d+)\s*$", text)
            if len(statuses) != 1:
                raise RunFailure("missing or duplicate guest execution status")
            status = int(statuses[0])
            if status != 0:
                raise RunFailure(f"guest command failed, status={status}: {command}")
            print(f"HOST VERIFIED: command={command} status=0", flush=True)
    finally:
        if q.poll() is None:
            q.terminate()
            try:
                q.wait(timeout=3)
            except subprocess.TimeoutExpired:
                q.kill()
                q.wait()
        else:
            q.wait()
        q.stdin.close()
        q.stdout.close()


def main():
    try:
        if len(sys.argv) < 5:
            raise RunFailure(__doc__)
        run(sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4:])
        return 0
    except (RunFailure, OSError, ValueError) as error:
        print(f"\nHOST FAILURE: {error}", flush=True)
        return 1
    except KeyboardInterrupt:
        print("\nHOST FAILURE: interrupted", flush=True)
        return 130


if __name__ == "__main__":
    sys.exit(main())
