# REPORT TEMPLATE — Lab 13: MLFQ Scheduler in xv6-RISC-V

> **For the teammate writing the report.**
> * Everything in `[[double square brackets]]` must be replaced with a number or value from **`results/SUMMARY.md`** (and `results/environment.txt`) — numbers from the laptop that ran the project, never invented ones.
> * The paragraphs that are already written (Sections 3 and 4) describe the *code*, so they are true as they stand. Rewrite them in your own words.
> * Read `GUIDE_FROM_ZERO_TO_VIVA.md` first; it explains every concept used below.
> * Delete all the grey instruction lines (starting with ">") before submitting.

**Course:** SE-303 Operating Systems | **CLO 3 (C3-PLO3)** | **Lab Session 13 — Complex Engineering Activity**
**Student(s):** [[names + roll numbers]] **Date:** [[date]]

---

## 1. Introduction and objective
> 4–6 lines. Say: the lab asks us to act as OS performance engineers; replace xv6's round-robin scheduler with MLFQ; add a system call that reports per-process statistics; write a CPU-bound and an I/O-bound program; benchmark both under both schedulers; explain the difference.

## 2. Experimental setup
> Copy from `results/environment.txt`:
* Host / CPU: [[cpu model, cores]]
* Operating system: [[kernel line, WSL]]
* QEMU: [[qemu version]]
* Compiler: [[gcc version]]
* xv6 source: xv6-riscv (MIT), 1 virtual CPU (`CPUS=1`) for all benchmarks, 128 MB RAM
* Time unit: 1 timer tick = 100 ms (1,000,000 cycles of the 10 MHz clock)
> Say why 1 CPU: with one CPU the two programs must share it, so the scheduling policy is the only thing deciding who runs.

## 3. Baseline — the original xv6 scheduler (Round-Robin)
> The original `scheduler()` loops over the process table and runs every RUNNABLE process once per pass. A timer interrupt every tick forces the running process to `yield()`. There are no priorities, so a process that has just finished waiting for the disk queues behind everybody else.
> The original algorithm is kept in our code and is built with `make SCHED=RR`; the new one is the default (`SCHED=MLFQ`). The baseline measurements are the "Round-robin" columns in Section 7.

## 4. Design and implementation
### 4.1 MLFQ rules (what we implemented)
| # | Rule |
|---|---|
| 1 | 3 queues: Q0 (highest priority) … Q2 (lowest). The scheduler always runs a RUNNABLE process from the highest non-empty queue. |
| 2 | Processes inside the same queue take turns (round-robin). |
| 3 | A new process starts in Q0 (highest). |
| 4 | If a process uses its whole time slice it is demoted one queue. Slices: Q0 = 2 ticks, Q1 = 4 ticks, Q2 = 8 ticks. |
| 5 | If a process gives up the CPU before its slice ends (it blocks for I/O, sleeps) it stays in its queue. |
| 6 | Every 100 ticks all processes are moved back to Q0 ("priority boost") so no process starves. |
| 7 | If a device interrupt (e.g. disk finished) makes a higher-priority process runnable, the running process is preempted immediately. |

### 4.2 The new system call
`int getprocinfo(int pid, struct procinfo *info)` — returns 0 on success, −1 if the pid does not exist or the pointer is invalid. A system call cannot return a structure by value, so the result is copied into the user buffer. It returns: pid, state, queue (priority), scheduler policy, total CPU ticks, number of times scheduled, exact CPU time, creation time, ticks spent at each queue level, name.

### 4.3 Files changed
`kernel/proc.c` (scheduler, demotion, boost, system call body), `kernel/proc.h` + `kernel/procinfo.h` (new fields/structure), `kernel/trap.c` (timer and device interrupt hooks), `kernel/syscall.h/.c`, `kernel/sysproc.c`, `kernel/defs.h`, `user/usys.pl`, `user/user.h`, `Makefile`.

### 4.4 Safety
> Two sentences: new code is guarded by locks (`p->lock`, a separate `boost_lock`); `tickslock` is never taken while holding a `p->lock` (avoids a deadlock); the full xv6 test-suite `usertests` [[passed / was not run]] on the MLFQ kernel [[with 1 and 3 CPUs]].

## 5. Test applications
| Program | What it does | Why it is CPU- or I/O-bound |
|---|---|---|
| `cpubound` | counts primes below 10,000,000 | pure computation, never sleeps, never touches the disk |
| `iobound` | 20 times: create a file, write 64 bytes, close | every step waits for the disk, uses almost no CPU |
| `bench` | starts both at the same time and reports their completion times | gives the head-to-head comparison |
| `mlfqtest` | CPU hog vs interactive process, sampled every 10 ticks | live demonstration of queues |
| `proctest` | PASS/FAIL tests of the scheduler and `getprocinfo` | functional testing |

## 6. Functional testing
> From `results/proctest_mlfq.txt` and `results/proctest_rr.txt`.
* On MLFQ: [[22]] of [[22]] checks passed. On Round-Robin: [[20]] of [[20]].
* List what is checked: own pid/name correct; unknown pid, pid 0, negative pid and a bad pointer return −1 without crashing; CPU ticks grow while computing; times-scheduled grows after sleeping; new process starts in Q0; a CPU hog is demoted to Q2; a process that blocks keeps Q0; one process can read another's info; the boost returns a demoted process to Q0.

## 7. Performance results
> Paste from `results/SUMMARY.md` section 3.2 (averages) and 3.1 (each trial). Ticks → seconds: divide by 10.

### 7.1 Live demonstration
> Paste the table from `results/mlfqtest_mlfq.txt` (and say what it shows: the hog goes Q0→Q1→Q2 within about 6 ticks, is boosted back at tick ~100 and falls again; the interactive process never leaves Q0). Then note that under Round-Robin (`results/mlfqtest_rr.txt`) both are treated identically.

### 7.2 Benchmark: one CPU-bound + one I/O-bound process together (3 trials)
| Metric | Round-robin | MLFQ | Change |
|---|---|---|---|
| I/O-bound completion time | [[ticks (s)]] | [[ticks (s)]] | [[x]] times faster |
| CPU-bound completion time | [[ticks (s)]] | [[ticks (s)]] | [[+/- %]] |
| Total wall time | [[ ]] | [[ ]] | [[ ]] |
| CPU-bound: exact CPU time | [[ms]] | [[ms]] | |
| I/O-bound: exact CPU time | [[ms]] | [[ms]] | |
| CPU-bound: times scheduled | [[ ]] | [[ ]] | [[x]] more |
| I/O-bound: times scheduled | [[ ]] | [[ ]] | |
| CPU-bound ticks in Q0/Q1/Q2 | – | [[ / / ]] | |

> **Be honest about variation:** quote the mean and the range (min–max of the trials). The Round-Robin I/O time is stable; the MLFQ I/O time depends on how fast QEMU emulates the disk, so the speed-up factor differs between machines. If `SUMMARY.md` mentions discarded attempts, say so in one sentence ("attempts in which the I/O process never blocked were repeated").

### 7.3 Extra experiment: two CPU hogs + one I/O-bound process
> Paste the small table from `SUMMARY.md` section 4.

## 8. Analysis (the part the lab explicitly asks for)
### 8.1 Why MLFQ affects the I/O-bound program the way it does
> Write in your own words, using these points and your numbers:
> * The I/O program uses only [[ms]] of CPU but, under Round-Robin, took [[s]] — it was running only about [[%]] of its life (SUMMARY.md says this number). The rest it was **ready but waiting** behind the CPU hog.
> * Under MLFQ it blocks for the disk long before its slice ends, so rule 5 keeps it in Q0 = the highest priority. It is picked ahead of the hog every time, and rule 7 lets it interrupt the hog the instant its disk operation is done.
> * Result: [[x]] times faster.
### 8.2 Why MLFQ affects the CPU-bound program differently
> * It uses full slices, so rule 4 demotes it Q0→Q1→Q2 in about 6 ticks (your Q0/Q1/Q2 numbers prove it). In Q2 it only runs when nothing more important wants the CPU.
> * It pays a small price: [[+/- %]] elapsed time, and it was scheduled [[x]] times more often (it is interrupted every time the I/O program needs the CPU; every interruption costs a context switch).
> * Total throughput did not drop noticeably (see 2-hog experiment): MLFQ changes **who gets the CPU when**, not how much CPU exists.
### 8.3 Observation about measuring
> The I/O program is charged almost no "ticks" ([[0–6]]) although its exact CPU time is [[ms]]: a timer tick lands on whoever is running at that instant, and the I/O process runs only in tiny bursts. This is why the demotion rule needs several consecutive ticks (slices 2/4/8) and why we also added an exact CPU-time counter.
### 8.4 Limitations
> * A program can cheat by sleeping just before its slice ends and so stay in Q0 forever (textbook weakness of simple MLFQ).
> * Queues are implicit (scan of the 64-entry process table) — fine for xv6, not for a big kernel.
> * Slice lengths and boost interval are fixed constants chosen for a 100 ms tick.

## 9. Conclusion — how this OS design choice influences application design and performance
> The lab asks for a "clear analysis". Make these points, in your own words:
1. The scheduler decides **latency**, not only fairness: the same I/O program ran [[x]] times faster just because the kernel policy changed.
2. Programs are classified by **behaviour**: short bursts then blocking → rewarded with high priority; busy-waiting/polling → punished with low priority. So an application written for such a kernel should block on events instead of spinning.
3. Long computations should expect low priority and get only spare capacity; they lose little ([[%]]) in exchange for a huge gain for interactive/I/O work.
4. Policies can be gamed, so scheduler design and application behaviour must be thought about together.
5. Without the new system call none of this could have been measured — queues and counters live inside the kernel.

## 10. How to reproduce
```
bash tools/run_all.sh            # builds both kernels, runs all tests and benchmarks, writes results/
cat results/SUMMARY.md           # verdict + all numbers
```
