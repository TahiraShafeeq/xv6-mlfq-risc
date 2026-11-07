# START HERE — xv6 MLFQ Scheduler (Lab 13, SE-303 Operating Systems)

This project is the finished lab. You only have to **run it**, **look at the result**, and **hand the numbers to your report writer**.
New to all of this? Read `GUIDE_FROM_ZERO_TO_VIVA.md` after you finish the steps below.

---

## STEP 0 — Open WSL in the project folder

```bash
cd /mnt/c/Users/tahir/xv6-riscv-mlfq        # <-- change to wherever you unzipped it
ls                                           # you should see: Makefile  kernel  user  tools  results ...
```

(If `ls` doesn't show `Makefile`, you are in the wrong folder.)

## STEP 1 — One-time installs (skip if `make qemu` already worked for you before)

```bash
sudo apt update
sudo apt install -y qemu-system-misc gcc-riscv64-linux-gnu make perl python3 zip
```

## STEP 2 — Run everything with ONE command

```bash
bash tools/run_all.sh
```

* **Don't use the laptop for other heavy things while it runs** (video, downloads) — timing results depend on it.
* It takes roughly **10–15 minutes** on a laptop. It prints progress lines with the time.
* It builds the **Round-Robin** (original) kernel and the **MLFQ** (new) kernel, runs the functional tests, the demo, and the benchmark 3 times on each kernel, and writes everything to the `results/` folder.
* Want the extra kernel-stability proof (xv6's big `usertests` suite on 1 and 3 CPUs)? Add `--full` (adds ~15–20 min):

```bash
bash tools/run_all.sh --full
```

## STEP 3 — Check that it SUCCEEDED

```bash
cat results/SUMMARY.md | head -40
```

At the very top you must see:

```
## VERDICT: ALL CHECKS PASSED - SUCCESS
```

and a checklist where every row says **PASS**. That is your confirmation that the scheduler, the system call, the test programs and the benchmark all work on **your** laptop.

If a row says FAIL, send me that row plus the matching file from `results/` and I will fix it.

## STEP 4 — See the difference MLFQ makes (the thing your teacher wants to see)

Look at section 3.2 of `results/SUMMARY.md` ("Averages"). The key line looks like this:

| Metric | Round-robin | MLFQ | Change |
|---|---|---|---|
| I/O-bound completion time | *(large, e.g. 200+ ticks)* | *(small, e.g. 14 ticks)* | **many times faster with MLFQ** |
| CPU-bound completion time | about the same | about the same (slightly more) | a few % |

That is the whole point of the assignment: *the same two programs, only the scheduler changed — the I/O program finishes many times faster.*

You can also look at the live demo output:

```bash
cat results/mlfqtest_mlfq.txt      # MLFQ: the hog falls to Q2, the interactive process stays in Q0
cat results/mlfqtest_rr.txt        # Round-robin: both stay in "Q0" (no priorities)
```

## STEP 5 — Show it LIVE to your teacher (manual demo)

Start the **MLFQ** kernel:

```bash
make clean
make qemu CPUS=1
```

Now you are inside xv6 (prompt `$`). Type these one at a time:

```
$ proctest long        # functional tests, ends with:  proctest: ALL TESTS PASSED
$ mlfqtest 130         # table: HOG goes Q0 -> Q2, INTERACTIVE stays Q0, boost at tick ~100
$ bench                # CPU-bound + I/O-bound together; read the elapsed= numbers
```

Leave QEMU with **Ctrl-A, then X**. Then start the **original Round-Robin** kernel and repeat `bench`:

```bash
make clean
make qemu CPUS=1 SCHED=RR
```
```
$ bench                # now the I/O-bound process takes MUCH longer
```

> **Always run `make clean` when you switch between `SCHED=RR` and the default (MLFQ).**

Extra live tricks:

* `cpubound` or `iobound` alone, e.g. `iobound 10`.
* While `cpubound` is running, press **Ctrl-P** — the kernel prints every process with its queue (`q0`, `q1`, `q2`).

## STEP 6 — Give the numbers to your teammate (report writer)

1. Zip the `results/` folder:
   ```bash
   zip -r results_for_report.zip results
   ```
2. Send your teammate: **`results_for_report.zip`**, **`REPORT_TEMPLATE.md`**, and **`GUIDE_FROM_ZERO_TO_VIVA.md`**.
   * `results/SUMMARY.md` already contains the tables ready to paste.
   * `results/environment.txt` tells which laptop/QEMU/GCC the numbers came from (this goes in the report).
3. The report must use **only** numbers from your own `results/` folder — then it matches the project that ran on your laptop.

## STEP 7 — Make the final ZIP to submit

After `run_all.sh` has finished (so `results/` contains your own data) and the report is ready (copy it into this folder, e.g. `REPORT.docx`):

```bash
python3 tools/make_submission.py
```

It creates `../xv6-riscv-mlfq-SUBMISSION.zip` (clean: source + tests + tools + your results + documents). That is the file you submit — the lab asks for "complete working project as a ZIP containing all the files, code, data".

---

## What is in this folder?

| Path | What it is |
|---|---|
| `kernel/proc.c` | **the MLFQ scheduler** (`scheduler`, `timer_yield`, `priority_boost`, `kgetprocinfo`) |
| `kernel/procinfo.h` | the structure returned by the new system call, plus `NQUEUE` and `BOOST_TICKS` |
| `kernel/trap.c`, `syscall.*`, `sysproc.c`, `proc.h`, `defs.h` | hooks for the scheduler and the new system call `getprocinfo` |
| `user/cpubound.c` | the CPU-bound test program (computes primes) |
| `user/iobound.c` | the I/O-bound test program (creates/writes small files) |
| `user/bench.c` | runs both together and prints their completion times |
| `user/mlfqtest.c` | live demo table of queues |
| `user/proctest.c` | functional tests (PASS/FAIL) |
| `Makefile` | contains the switch `SCHED=RR` / `SCHED=MLFQ` and the new programs |
| `tools/run_all.sh`, `summarize.py`, `xv6run.py`, `make_submission.py` | automation (run, check, summarise, package) |
| `results/` | filled by `run_all.sh` — **your** logs and `SUMMARY.md` |
| `REPORT_TEMPLATE.md` | skeleton for the report writer |
| `GUIDE_FROM_ZERO_TO_VIVA.md` | the full explanation from zero to viva |

## Troubleshooting

| Problem | Fix |
|---|---|
| `bash: tools/run_all.sh: Permission denied` | run it as `bash tools/run_all.sh` (with `bash` in front) |
| `$'\r': command not found` | Windows line endings: `sudo apt install dos2unix && dos2unix tools/*.sh tools/*.py` |
| `qemu-system-riscv64: command not found` | Step 1 install line |
| `riscv64-linux-gnu-gcc: command not found` | Step 1 install line |
| Build errors after you edited files | do not edit the kernel files; re-unzip a fresh copy |
| Everything is slow | normal on `/mnt/c`; copy the folder into WSL's home (`cp -r /mnt/c/.../xv6-riscv-mlfq ~/`) and run from there — much faster |
| QEMU window seems stuck | `Ctrl-A` then `X` quits QEMU |
