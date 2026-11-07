#!/usr/bin/env python3
"""Boot xv6 under QEMU, type shell commands, and print everything xv6 prints.

usage:  python3 tools/xv6run.py <kernel> <fs.img> <seconds-per-command> "cmd1" "cmd2" ...
env:    CPUS=<n>   number of virtual CPUs (default 1)

Example:  python3 tools/xv6run.py kernel/kernel fs.img 300 "proctest" "bench"
"""
import os, select, subprocess, sys, time

kernel, fsimg, per_cmd, cmds = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
cpus = os.environ.get("CPUS", "1")

q = subprocess.Popen(
    ["qemu-system-riscv64", "-machine", "virt", "-bios", "none", "-kernel", kernel,
     "-m", "128M", "-smp", cpus, "-nographic",
     "-global", "virtio-mmio.force-legacy=false",
     "-drive", "file=%s,if=none,format=raw,id=x0" % fsimg,
     "-device", "virtio-blk-device,drive=x0,bus=virtio-mmio-bus.0"],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

buf = b""

def read_until_prompt(timeout):
    """Echo xv6 output until the shell prompt '$ ' appears."""
    global buf
    end = time.time() + timeout
    while time.time() < end:
        ready, _, _ = select.select([q.stdout], [], [], 0.2)
        if ready:
            chunk = os.read(q.stdout.fileno(), 4096)
            if not chunk:
                return False
            buf += chunk
            sys.stdout.write(chunk.decode(errors="replace").replace("\r", ""))
            sys.stdout.flush()
            if buf.endswith(b"$ "):
                return True
    return False

if not read_until_prompt(60):
    print("\n*** xv6 did not reach the shell prompt")
for c in cmds:
    buf = b""
    q.stdin.write((c + "\n").encode())
    q.stdin.flush()
    if not read_until_prompt(per_cmd):
        print("\n*** TIMEOUT while running:", c)
        break
q.kill()
