# RESULTS SUMMARY (generated automatically)

## VERDICT: ALL CHECKS PASSED - SUCCESS

## 1. Environment this was measured on
```
date:      Sat Nov  7 06:53:50 PKT 2026
host:      WIN-2KGR72QSU70
kernel:    Linux 6.18.33.2-microsoft-standard-WSL2
cpu model: AMD Ryzen 5 7430U with Radeon Graphics
cpu cores: 12
qemu:      QEMU emulator version 10.2.1 (Debian 1:10.2.1+ds-1ubuntu3.3)
gcc:       riscv64-linux-gnu-gcc (Ubuntu 15.2.0-16ubuntu1) 15.2.0
xv6 timer: 1 tick = 100 ms (1,000,000 cycles at 10 MHz)
```

## 2. Success checklist

| Result | Check | Detail |
|---|---|---|
| PASS | Round-robin kernel builds without errors |  |
| PASS | MLFQ kernel builds without errors |  |
| PASS | proctest on MLFQ: functional tests | 22 checks passed, 0 failed |
| PASS | proctest on Round-robin: functional tests | 20 checks passed, 0 failed |
| PASS | MLFQ demo: CPU hog sinks to the lowest queue (Q2) | hog queues over time: [0, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2] |
| PASS | MLFQ demo: interactive process stays in Q0 | interactive queues: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0] |
| PASS | MLFQ demo: priority boost returns the hog to Q0 (tick ~100) |  |
| PASS | Round-robin demo: nothing is ever demoted (no priorities) |  |
| PASS | Benchmark: I/O-bound process finishes much faster under MLFQ than round-robin | 233.3 ticks -> 28.3 ticks  (8.2x faster) |
| PASS | Benchmark: CPU-bound process is not badly hurt by MLFQ | 199 ticks -> 198.3 ticks (-0.4%) |
| PASS | Benchmark: at least 2 valid trials for each scheduler | valid trials: RR=3, MLFQ=3 |
| PASS | Benchmark: both schedulers computed the same answer (same prime count) | prime count = 664579 |
| PASS | Benchmark: under MLFQ the CPU hog ends in Q2 and the I/O process stays in Q0 |  |

## 3. Benchmark: CPU-bound + I/O-bound started together (1 CPU)

Times are in *ticks*; 1 tick = 0.1 second.

### 3.1 Every trial

| Trial | Scheduler | I/O-bound done (ticks) | CPU-bound done (ticks) | Total wall (ticks) | CPU-bound exact CPU ms | I/O-bound exact CPU ms | CPU-bound times scheduled | I/O-bound times scheduled | CPU-bound ticks in Q0/Q1/Q2 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Round-robin | 292 | 200 | 295 | 19808 | 320 | 206 | 309 | 200/0/0 |
| 2 | Round-robin | 206 | 203 | 209 | 20103 | 314 | 209 | 309 | 203/0/0 |
| 3 | Round-robin | 202 | 194 | 204 | 19196 | 293 | 200 | 307 | 194/0/0 |
| 1 | MLFQ | 14 | 200 | 201 | 19509 | 296 | 501 | 311 | 6/8/182 |
| 2 | MLFQ | 46 | 199 | 200 | 19456 | 279 | 503 | 310 | 6/12/178 |
| 3 | MLFQ | 25 | 196 | 196 | 19161 | 264 | 499 | 309 | 4/8/182 |

### 3.2 Averages (paste this table into the report)

| Metric | Round-robin (mean) | MLFQ (mean) | Change |
|---|---|---|---|
| I/O-bound completion time | 233.3 ticks (23.3 s) | 28.3 ticks (2.8 s) | **8.2x faster with MLFQ** |
| CPU-bound completion time | 199 ticks (19.9 s) | 198.3 ticks (19.8 s) | -0.4% |
| Total wall time (both finished) | 236 ticks | 199 ticks | -15.7% |
| CPU-bound exact CPU time | 19702.3 ms | 19375.3 ms | |
| I/O-bound exact CPU time | 309 ms | 279.7 ms | |
| CPU-bound: times scheduled | 205 | 501 | 2.4x more |
| I/O-bound: times scheduled | 308.3 | 310 | |
| CPU-bound ticks in Q0 / Q1 / Q2 | (no queues) | 5.3 / 9.3 / 180.7 | |

Under round-robin the I/O-bound process was actually running only about **1.3 %** of its 23.3 s lifetime (exact CPU time 309 ms); the rest it waited to be given the CPU.

## 4. Benchmark: 2 CPU hogs + 1 I/O-bound process (single run each)

| Scheduler | I/O-bound done | CPU hog #1 done | CPU hog #2 done | Total wall |
|---|---|---|---|---|
| Round-robin | 388 ticks | 387 ticks | 384 ticks | 393 ticks |
| MLFQ | 11 ticks | 388 ticks | 387 ticks | 389 ticks |

## 5. Live demo output (`mlfqtest 130`) - MLFQ
```
Scheduler: MLFQ   (3 queues, priority boost every 100 ticks)
hog = pid 4, interactive = pid 5

 time |  HOG:  queue cpu_ticks  sched |  INTERACTIVE:  queue cpu_ticks  sched
------+-------------------------------+----------------------------------------
    0 |        Q0        0       0 |                Q0        0       0
   10 |        Q2       10      10 |                Q0        0      10
   20 |        Q2       20      20 |                Q0        0      20
   30 |        Q2       30      30 |                Q0        0      30
   40 |        Q2       40      40 |                Q0        0      40
   50 |        Q2       50      50 |                Q0        0      50
   60 |        Q2       60      60 |                Q0        0      60
   70 |        Q2       70      70 |                Q0        0      70
   80 |        Q2       80      80 |                Q0        0      80
   90 |        Q2       90      90 |                Q0        0      90
  100 |        Q1      100     100 |                Q0        0      99
  110 |        Q2      110     110 |                Q0        0     109
  120 |        Q2      120     120 |                Q0        0     119
  130 |        Q2      130     130 |                Q0        0     129
```

## 5. Live demo output (`mlfqtest 130`) - Round-robin
```
Scheduler: Round-Robin   (no priority queues, 'Q0' is always shown)
hog = pid 4, interactive = pid 5

 time |  HOG:  queue cpu_ticks  sched |  INTERACTIVE:  queue cpu_ticks  sched
------+-------------------------------+----------------------------------------
    0 |        Q0        0       0 |                Q0        0       0
   10 |        Q0       10      10 |                Q0        0      10
   20 |        Q0       20      20 |                Q0        0      20
   30 |        Q0       30      30 |                Q0        0      30
   40 |        Q0       40      40 |                Q0        0      40
   50 |        Q0       50      50 |                Q0        0      50
   60 |        Q0       60      60 |                Q0        0      60
   70 |        Q0       70      70 |                Q0        0      70
   80 |        Q0       80      80 |                Q0        0      80
   90 |        Q0       90      90 |                Q0        0      90
  100 |        Q0      100     100 |                Q0        0     100
  110 |        Q0      110     110 |                Q0        0     110
  120 |        Q0      120     120 |                Q0        0     120
  130 |        Q0      130     130 |                Q0        0     130
```

## 6. Functional test output (`proctest`) - MLFQ
```
proctest: kernel scheduler = MLFQ
Test 1: getprocinfo basics
  [PASS] getprocinfo(own pid) succeeds
  [PASS] returned pid matches getpid()
  [PASS] returned name is "proctest"
  [PASS] policy field matches build
  [PASS] unknown pid returns -1
  [PASS] pid 0 returns -1
  [PASS] negative pid returns -1
  [PASS] bad user pointer returns -1 (no kernel panic)
Test 2: counters are accurate and monotonic
  [PASS] cpu_ticks grows while computing
  [PASS] cpu_ticks grew by about the 3 ticks burned
  [PASS] cpu_time (exact CPU time) grows
  [PASS] sched_count never decreases
  [PASS] sched_count grows after sleeping and being rescheduled
  [PASS] sum of ticks_at_level[] equals cpu_ticks
Test 3: new process starts in the highest queue
  [PASS] forked child starts in queue 0
Test 4: CPU-bound process is demoted (uses whole slices)
  [PASS] hog reached the lowest queue (Q2)
Test 5: process that blocks before its slice ends keeps its priority
  [PASS] I/O-style process stayed in queue 0 for its whole life
Test 6: inspecting another process
  [PASS] parent can read the child's info by pid
  [PASS] child has accumulated CPU ticks
  [PASS] busy child has been demoted below Q0
  [PASS] info for a reaped process is gone (-1)
Test 7: periodic priority boost (waits up to 140 ticks)
  [PASS] demoted hog was boosted back to queue 0
proctest: ALL TESTS PASSED
$
```

## 6. Functional test output (`proctest`) - Round-robin
```
proctest: kernel scheduler = Round-Robin
Test 1: getprocinfo basics
  [PASS] getprocinfo(own pid) succeeds
  [PASS] returned pid matches getpid()
  [PASS] returned name is "proctest"
  [PASS] policy field matches build
  [PASS] unknown pid returns -1
  [PASS] pid 0 returns -1
  [PASS] negative pid returns -1
  [PASS] bad user pointer returns -1 (no kernel panic)
Test 2: counters are accurate and monotonic
  [PASS] cpu_ticks grows while computing
  [PASS] cpu_ticks grew by about the 3 ticks burned
  [PASS] cpu_time (exact CPU time) grows
  [PASS] sched_count never decreases
  [PASS] sched_count grows after sleeping and being rescheduled
  [PASS] sum of ticks_at_level[] equals cpu_ticks
Test 3: new process starts in the highest queue
  [PASS] forked child starts in queue 0
Test 4: CPU-bound process is demoted (uses whole slices)
  [PASS] round-robin never changes priority
Test 5: process that blocks before its slice ends keeps its priority
  [PASS] I/O-style process stayed in queue 0 for its whole life
Test 6: inspecting another process
  [PASS] parent can read the child's info by pid
  [PASS] child has accumulated CPU ticks
  [PASS] info for a reaped process is gone (-1)
proctest: ALL TESTS PASSED
$
```

## 7. What to send to your teammate who writes the report

Send the **whole `results/` folder** (zip it). Most important files:

| File | What the teammate uses it for |
|---|---|
| `results/SUMMARY.md` | this file - all tables/averages for report sections "Performance comparison" |
| `results/environment.txt` | the "Experimental setup / environment" section |
| `results/bench_trials.txt` | raw benchmark output (evidence for the tables) |
| `results/mlfqtest_mlfq.txt`, `results/mlfqtest_rr.txt` | the demonstration (queue of hog vs interactive over time) |
| `results/proctest_mlfq.txt`, `results/proctest_rr.txt` | the "Functional testing" section |
| `results/bench_2hogs_*.txt` | extra experiment (2 hogs + 1 I/O) |
| `results/usertests_*.txt` | kernel stability evidence (only if you ran `--full`) |
| `REPORT_TEMPLATE.md` | the report skeleton - tells what to write in every section |
| `GUIDE_FROM_ZERO_TO_VIVA.md` | explains all the concepts so the report text is correct |
