# Post-fix project guide

This project compares an instrumented Round Robin policy with an MLFQ policy in xv6 RISC-V. Read `submission/CEA_FINAL_REPORT.md` for measured post-fix results. Original `results/*.txt`, `results/*.log` and `results/SUMMARY.md` are historical, pre-fix evidence and are preserved unchanged. Their stronger correctness and timing claims have been superseded by the verification reports.

## Build and run

Use Linux/WSL with GNU make, a RISC-V GCC/binutils toolchain, host C compiler, Perl and Python3. QEMU must be >=7.2. The verified local environment uses Ubuntu22.04, GCC11.4.0 and custom QEMU8.2.2:

```bash
export QEMU="$HOME/qemu-local/bin/qemu-system-riscv64"
make SCHED=RR kernel/kernel fs.img
python3 tools/xv6run.py kernel/kernel fs.img 180 "proctest long"
make SCHED=MLFQ kernel/kernel fs.img
python3 tools/xv6run.py kernel/kernel fs.img 180 "proctest long"
bash tools/run_all.sh --full
```

`SCHED` accepts only RR or MLFQ. A content stamp invalidates C objects when the policy changes; clean is no longer required for switching. Concurrent makes with different policies in the same directory are unsupported; use separate copies. The full script uses checked clean builds, independent policy images and an exclusive run lock. It preserves timestamped evidence under `results/runs/`; an explicit `--output` must name a new directory inside the project. It never deletes old results or retries based on performance. `--full` includes `usertests -q` on1/3 CPUs; the slow table is NOT included. The script runs focused stress on1/2/3 CPUs and three default trials per policy.

## Scheduler and measurements

Three priorities: Q0 highest, then Q1, then Q2. Each CPU owns its cursors; process state and accounting use p->lock. Peers rotate every timer tick. The 2/4/8 values are timer-charge allotments between actual sleeps, not uninterrupted execution turns. Q0 demotes after2 charges, Q1 after4, Q2 remains lowest and resets its allotment after8. Early actual blocking keeps priority and resets the allotment. Voluntary yield preserves consumed charges. This simple policy can be gamed with short sleeps; that limitation is retained to honor the CEA's simplified retention rule.

Every >=100 global ticks, a scheduler visit applies promotion to each live process under its lock. This is not one atomic all-CPU event. Per-CPU cursors remove the old shared-cursor race; finite tests do not prove universal race freedom or starvation freedom. New high-priority wakeups are considered at scheduling boundaries; user-mode device traps can preempt immediately, kernel-mode disk interrupts wait for the next safe timer yield.

`getprocinfo(int pid, struct procinfo *info)` returns CPU tick samples, dispatch count, queue histogram, current priority, policy, creation ticks, used allotment and boost count. Its output-buffer argument is a documented extension to the PDF's shorthand one-argument signature. `cpu_time` is a64-bit elapsed scheduled-time counter in0.1ms units from rdtime, including the active dispatch at snapshot time. It includes interrupt/emulation overhead and is not an exact retired-cycle measurement. Histograms sum to cpu_ticks modulo32-bit wrap. On SMP global uptime and per-CPU tick events are different clocks/counts.

CPU execution, ready waiting, disk-blocked time and wall time are distinct. Non-running time includes both waiting and blocking; this project does not split them into separate measured counters.

## Workloads and barrier

Default CPU workload: deterministic trial division below10,000,000, expected664579 primes. Division bound avoids multiplication overflow. Default I/O workload:20 open/create/truncate/write64-byte/close iterations on a PID-named file, then unlink. It performs real logged file I/O; not every filesystem step must sleep. Arguments are bounded and invalid inputs fail.

`bench` forks and execs all workloads, collects readiness from each application, then releases all with one common timestamp. Per-application completion includes delay after release and computation/file cleanup, but excludes result printing/exit. Release wall includes output/draining/reaping; total wall includes setup as well. Measured CPU consumption includes exec/setup before the release; it is a lifetime-to-snapshot metric. Default workload sizes are unchanged. The supported maximum is now4 CPU hogs, explicitly constrained by xv6's descriptor budget for barrier and output pipes. Fault flags `--fail-exec` and `--fail-fork` exercise error cleanup; they are never used as benchmark trials.

## Trustworthy testing

The xv6 shell does not expose a conventional exit status. `runstatus` waits for the requested child and prints a nonce-tagged status. The Python runner requires exactly one matching zero status, checks panic/EOF/timeouts and waits for QEMU cleanup. A prompt alone is insufficient. Simple commands only; shell pipelines/redirections are rejected.

`tools/summarize.py RUN_DIRECTORY` validates declared records and hashes, exact functional assertion names, policy/workload identity, known prime answers, histogram consistency, final-queue range, checked child completion and requested stability logs. It reports actual final queues: a boost can legitimately leave a CPU hog inQ0 orQ1. Favorable speedup is not an eligibility condition. `tools/test_automation.py` deliberately corrupts copies to test rejection.

## Provenance and packaging

An official MIT source archive was fetched at a pinned commit, built and boot-tested without editing its source. Provenance and comparison are in `verification_after_fixes/upstream_*`. Its original Makefile required a debug-prefix flag override in this path containing spaces; this did not change its scheduler. RR performance measurements use the instrumented project baseline, not that untouched source tree.

This integration clone retains its Git history. No integration push or new Actions run was performed. Local formatting uses clang-format22.1.5 and `.clang-format`; CI definitions include a pinned formatter, both policy builds and regression jobs. macOS execution remains unverified locally.

Create a package only after results and the final manuscript exist:

```bash
python3 tools/make_submission.py --results results/runs/YOUR_COMPLETED_RUN --output submission/CEA_PROJECT.zip
```

The command refuses an existing archive, checks verified runtime-source hashes and excludes compiled artifacts, nested duplicate source, backups and temporary test copies. It does not run make clean or mutate source. A package is ready only after CRC, clean extraction, both policy builds and smoke testing are recorded in FINAL_SUBMISSION_READINESS.md. `results_for_report.zip` is the old results-only handoff, not a project submission.

## Integration evidence

Current independent results: `integration_review/INTEGRATED_TEST_RESULTS.md` and `INTEGRATED_BENCHMARKS.md`. Source post-fix reports/trials are in `integration_review/historical_postfix/`. References to `verification_after_fixes/` describe the original verification workspace; its host metadata and large artifacts are deliberately excluded from this clone. The copied manuscript remains a historical draft pending CI verification, with its personal executable path anonymized.
