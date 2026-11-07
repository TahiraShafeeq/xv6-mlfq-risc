#!/usr/bin/env python3
"""Creates the ZIP to submit:   python3 tools/make_submission.py
Runs `make clean` first, then zips the whole project (source, tests, tools,
results, documents) into ../xv6-riscv-mlfq-SUBMISSION.zip.  No build leftovers,
no .git folder."""
import os, subprocess, zipfile

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = os.path.basename(root)
subprocess.call(["make", "clean"], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

skip_dirs = {".git", "build-rr", "build-mlfq", "__pycache__"}
skip_ext = (".o", ".d", ".asm", ".sym")
out = os.path.join(os.path.dirname(root), name + "-SUBMISSION.zip")
n = 0
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in skip_dirs]
        for f in files:
            is_build_leftover = (f == "fs.img" or f.endswith(skip_ext) or
                                 (f == "kernel" and os.path.basename(d) == "kernel"))
            if is_build_leftover:
                continue
            p = os.path.join(d, f)
            z.write(p, os.path.join(name, os.path.relpath(p, root)))
            n += 1
print(f"created {out}  ({n} files)")
has = os.path.exists(os.path.join(root, "results", "SUMMARY.md"))
print("results/SUMMARY.md included" if has else "WARNING: results/SUMMARY.md not found - run  bash tools/run_all.sh  first")
