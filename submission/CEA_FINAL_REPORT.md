# SE-303 Operating Systems: xv6 MLFQ Scheduler

Students: [[names and roll numbers]]
NED University of Engineering & Technology — Complex Engineering Activity, Lab13
Date:15 November2026. Format:Markdown manuscript; no final report PDF is claimed.

## 1. Introduction and problem statement
The official assignment asks students to modify xv6's scheduler and investigate how a kernel policy affects CPU-bound and I/O-bound applications. This project implements a three-level feedback policy, exposes per-process metrics, and compares identical applications under an instrumented Round Robin policy and MLFQ.

## 2. Objectives
Implement priority initialization, demotion and early-block retention; provide useful process statistics; develop distinct compute/file workloads; demonstrate correctness and stability; collect reproducible measurements; explain their limits and application-design consequences; deliver rebuildable source and data.

## 3. Development environment and original baseline
Current environment:Ubuntu22.04 under WSL2, Intel Core i7-6600U with4 logical CPUs visible, RISC-V GCC11.4.0 and custom QEMU8.2.2 at `$HOME/qemu-local/bin/qemu-system-riscv64`. Measurements use QEMU virt,128MiB RAM and1 guest CPU. Environment and source hashes are in verification_after_fixes/run_primary/manifest.json.

An untouched official MIT xv6-riscv archive was fetched at commit `fa2ddcb7ca87a77af579380a6eafd5aff163b44f`. Its source was not edited, its kernel/image compiled and booted, and targeted `usertests copyin` passed. Its original Makefile needed a debug-prefix-map command-line override in a path containing spaces; this changes debug paths, not scheduling logic. Source-integrity and comparison evidence are preserved. The project's RR build retains the process-table Round Robin selection loop and adds the same metrics/app instrumentation used by MLFQ. It is an instrumented policy baseline, not literally untouched source. No performance numbers from the untouched archive are fabricated.

## 4. MLFQ design and scheduling algorithm
Q0 is highest priority, then Q1, then Q2. New process slots reset all accounting and startQ0; fork creates fresh scheduling state, exec retains identity/priority. The scheduler scans priority levels in order and selects a RUNNABLE entry under p->lock. Each CPU owns its own per-level rotation cursors, eliminating the former shared cursor access. No global lock is held while a process executes.

Peers rotate every timer tick. Values2/4/8 are cumulative timer-charge allotments between actual sleeps, not uninterrupted execution quanta. A Q0 process demotes after2 charges, Q1 after4; Q2 stays lowest and resets its allotment after8. Early actual blocking preserves priority and resets consumed allotment. A voluntary yield retains consumed charges. This Option A design satisfies the simplified CEA rules without introducing an unsupported requirement for long uninterrupted turns.

At a scheduler visit after at least100 global ticks, each live entry is promotedQ0 and its allotment reset under its process lock. The traversal is not an atomic all-CPU transition. Boosting supports progress; finite experiments are not a universal starvation proof. User-mode device interrupts can preempt for a higher-priority wakeup; kernel-mode device paths wait for the next safe scheduling/timer boundary. Concurrent scans provide best-effort priority observation, not a globally atomic ordering.

## 5. Kernel integration and synchronization
Process selection, priority, counters and dispatch timestamps use p->lock. A hart alone owns its cursors and scheduler context. dispatch_start is set before swtch, elapsed time committed after return, and a running snapshot includes now-start without modifying the accumulated value. This prevents omission/double counting across migration. exec name updates take the same lock as process-info reads. Atomic relaxed tick loads provide approximate clock snapshots without acquiring tickslock under p->lock; writers remain serialized under tickslock. Existing wait/sleep/wakeup lock ordering is preserved.

## 6. getprocinfo system call
The implemented ABI is `int getprocinfo(int pid, struct procinfo *info)`:an output-buffer extension to the PDF's shorthand one-argument signature. Syscall23 is wired through the generated stub, dispatcher, handler and locked snapshot/copyout. It rejects nonpositive/absent PIDs and invalid destinations. Zombies remain queryable until reaped; a completed snapshot may naturally predate a later exit.

Fields include sampled CPU timer ticks, dispatch count, policy/priority, per-level histogram, creation tick, used allotment, applied boosts and64-bit cpu_time in0.1ms units. The time is elapsed scheduled rdtime including the active dispatch, interrupt/emulation overhead and startup up to snapshot. It is not an exact retired-CPU-cycle measurement. A nominal tick is100ms; global uptime and per-hart charged ticks differ on SMP. Histogram sum equals cpu_ticks modulo32-bit wrap.

## 7. Applications
cpubound deterministically counts primes below10,000,000 using trial division, with the overflow-safe bound d<=n/d. The expected664579 was independently validated by a sieve and matched every default trial. Its computation does not sleep. The safe division bound changes generated instruction work relative to historical code, so old absolute timings are not pooled with these results.

iobound performs20 iterations opening/creating/truncating a PID-named file, writing64 bytes and closing it, then unlinks. This is genuine logged filesystem/disk I/O; not every operation must block. The demo's separate interactive process uses short work plus pause and is explicitly a blocking simulation.

bench collects readiness after every child exec, then sends a common release timestamp. Child elapsed covers release-to-computation/file-cleanup completion, excluding reporting/exit. Release wall includes output/draining/reap; total wall also includes setup. CPU metrics cover lifetime-to-snapshot, including exec/setup, rather than exactly the release interval. All child statuses and setup failures are checked and reaped. Defaults are unchanged; supported hog count is bounded at4 by the descriptor budget.

## 8. Experimental methodology
Clean builds for each policy use identical sources/toolchain apart from the scheduler define. Each guest invocation starts from a fresh copy of its policy image. Trials alternate RR/MLFQ order. There are three planned default trials per policy, no result-based retries and no discarded trials. Eligibility is declared before execution: correct input/policy/answer, zero checked statuses, complete consistent metrics and no execution failure. Dispatch count is never used as a disk-block proxy and favorable speedup is not required for acceptance.

All raw logs, environment, source hashes and command statuses are in run_primary. The host driver requires exactly one nonce-tagged status from a guest wait wrapper, detects panic/EOF/timeout and cleans QEMU. The validator rejects missing named assertions, wrong answers/policies, corrupted histograms/final queues, missing trials and missing requested stability evidence. Semantic negative fixtures recompute log hashes to exercise actual validation.

## 9. Functional, fairness and stability results
RR passed20 functional assertions; MLFQ passed22, including direct boost polling. Focused tests on1/2/3 CPUs passed initialization/reuse, exact demotion allotments, Q2 saturation, early-block retention, counter consistency/monotonicity, active/sleeping/zombie/reaped snapshots, invalid addresses/PIDs, repeated boosting, CPU progress and concurrent exec/name inspection.

Three equal CPU jobs received74/74/74 charged ticks with1 CPU,146/147/148 with2,217/218/219 with3 over the bounded220-tick competition. Each MLFQ job observed at least2 boosts. These measurements support fair progress in this workload, not every possible interleaving.

`usertests -q` passed on1 and3 CPUs. This covers the quicktests table, not the separate slowtests table. The targeted slow test `usertests bigdir` also passed on3 CPUs (slow_bigdir_3cpu.log). The remaining slow-table cases were NOT RUN. All nine corrupted-evidence fixtures were rejected, the valid control accepted, and nine fake runner error modes rejected with cleanup. Real negative guest tests also detect invalid arguments and injected setup/exec failures.

## 10. Quantitative benchmark results

| Trial | Policy | CPU elapsed ticks | I/O elapsed ticks | CPU charged ticks | I/O charged ticks | CPU ms | I/O ms | CPU dispatches | I/O dispatches | CPU final Q | I/O final Q | Release wall | Total wall |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | RR | 463 | 474 | 463 | 1 | 46997 | 280 | 469 | 308 | 0 | 0 | 474 | 475 |
| 2 | RR | 438 | 453 | 438 | 1 | 44532 | 216 | 444 | 308 | 0 | 0 | 454 | 454 |
| 3 | RR | 452 | 457 | 452 | 2 | 45651 | 223 | 458 | 309 | 0 | 0 | 457 | 457 |
| 1 | MLFQ | 480 | 43 | 474 | 6 | 48844 | 286 | 773 | 313 | 2 | 0 | 480 | 481 |
| 2 | MLFQ | 451 | 30 | 447 | 3 | 45445 | 201 | 752 | 310 | 2 | 0 | 452 | 452 |
| 3 | MLFQ | 443 | 21 | 442 | 1 | 44499 | 185 | 742 | 308 | 2 | 0 | 443 | 443 |

| Metric | RR mean (range; sample SD) | MLFQ mean (range; sample SD) |
|---|---|---|
| cpu | 451.000 (438–463; 12.530) | 458.000 (443–480; 19.468) |
| io | 461.333 (453–474; 11.150) | 31.333 (21–43; 11.060) |
| wall | 462.000 (454–475; 11.358) | 458.667 (443–481; 19.858) |
| release_wall | 461.667 (454–474; 10.786) | 458.333 (443–480; 19.296) |

Ratio of I/O means: 14.723x; CPU elapsed change: +1.552%. Calculated before rounding.


## 11. Performance analysis
The ratio of unrounded I/O means is14.723x. RR I/O completion averaged461.333 ticks, range453–474; MLFQ averaged31.333, range21–43. Sample SDs are11.150 and11.060. CPU completion changed from451.000 to458.000 ticks (+1.552%). With only three trials and observed variation, do not interpret a small CPU difference as a statistically established effect.

File work uses short CPU bursts between disk/log waits. Retaining high priority lets it run ahead of demoted computation after wakeup; the user-trap device hook can shorten that delay further. Disk sleeps leave capacity for compute jobs. More wakeup-driven preemptions can raise compute dispatch counts while leaving total compute completion broadly comparable. Any final queue is reported as measured; a recent boost can legitimately leave a hogQ0/Q1.

Non-running lifetime includes both disk blocking and runnable waiting. These were not separately instrumented, so their individual contributions cannot be inferred from elapsed-minus-CPU time. The result is workload/emulator-specific latency evidence, not a universal application speedup. Two-hog single runs are supplementary evidence only; their raw logs remain separate from the three-trial means.

## 12. Limitations
Short-sleep gaming is intentionally retained under the simplified retention rule. Implicit scans are O(NQUEUE*NPROC), suitable for64 xv6 slots rather than a production kernel. Boosting and SMP selection are not globally atomic; no universal race/starvation proof is claimed. Tick sampling and millisecond display are coarse, rdtime includes emulation/interrupt effects, and host load/WSL/QEMU may vary. Image reset/order control reduce but do not eliminate variation. The full slow table, macOS runtime and actual GitHub Actions are not claimed passed. Manual concurrent different-policy builds in one directory are unsupported.

## 13. Conclusion
Changing scheduling policy changes when an application can make progress. The same post-fix file workload completed much sooner under MLFQ in these trials while CPU completion remained within the observed variation of a similar total duration. Applications that perform short bursts and block on real events can benefit from high wakeup priority; long computation should expect demotion and share lower-priority capacity. Correct performance claims require kernel accounting, synchronized starts, checked execution and quantitative evidence with clear limits.

## 14. Reproduction and submission
Use Linux/WSL with the declared compiler and QEMU>=7.2; set QEMU to the explicit executable. Run `bash tools/run_all.sh --full` for a new timestamped run; use `python3 tools/summarize.py RUN_DIRECTORY` and the negative test tool to inspect validity. SCHED accepts RR/MLFQ and switches automatically invalidate C objects. A final package contains source, scripts, verified raw logs/manifest, this manuscript and the official assignment pages; it excludes binaries, backup and duplicate trees. CRC/extraction/both-policy rebuild/smoke evidence is recorded in FINAL_SUBMISSION_READINESS.md after packaging. No report PDF or remote CI success is implied.

## 15. References
- NED University SE-303 Lab13 CEA, supplied printed pages55–57, included as OS-55-57.pdf.
- MIT PDOS xv6-riscv pinned source:https://github.com/mit-pdos/xv6-riscv/commit/fa2ddcb7ca87a77af579380a6eafd5aff163b44f; scheduler source:https://github.com/mit-pdos/xv6-riscv/blob/fa2ddcb7ca87a77af579380a6eafd5aff163b44f/kernel/proc.c.
- This project's kernel/proc.c, proc.h, procinfo.h, trap.c, exec.c and tools/evidence.py; fresh run_primary logs and source manifest.
