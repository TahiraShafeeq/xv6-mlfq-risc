# Integrated benchmark results

VERDICT: ALL REQUESTED CHECKS PASSED

Eligibility was fixed before execution: checked zero child statuses, correct inputs/answers, complete metrics and no execution failures. No dispatch-count cutoff, speed threshold or outcome-based retry.

| Trial | Policy | CPU elapsed ticks | I/O elapsed ticks | CPU charged ticks | I/O charged ticks | CPU ms | I/O ms | CPU dispatches | I/O dispatches | CPU final Q | I/O final Q | Release wall | Total wall |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | RR | 440 | 452 | 440 | 1 | 44399 | 220 | 446 | 308 | 0 | 0 | 452 | 452 |
| 2 | RR | 437 | 447 | 437 | 1 | 44371 | 224 | 443 | 308 | 0 | 0 | 447 | 448 |
| 3 | RR | 450 | 463 | 450 | 1 | 45527 | 227 | 456 | 308 | 0 | 0 | 464 | 464 |
| 1 | MLFQ | 442 | 29 | 438 | 4 | 44572 | 187 | 743 | 311 | 2 | 0 | 442 | 442 |
| 2 | MLFQ | 441 | 35 | 439 | 2 | 44524 | 190 | 743 | 308 | 2 | 0 | 442 | 442 |
| 3 | MLFQ | 440 | 24 | 439 | 0 | 44270 | 173 | 742 | 307 | 2 | 0 | 440 | 440 |

| Metric | RR mean (range; sample SD) | MLFQ mean (range; sample SD) |
|---|---|---|
| cpu | 442.333 (437–450; 6.807) | 441.000 (440–442; 1.000) |
| io | 454.000 (447–463; 8.185) | 29.333 (24–35; 5.508) |
| wall | 454.667 (448–464; 8.327) | 441.333 (440–442; 1.155) |
| release_wall | 454.333 (447–464; 8.737) | 441.333 (440–442; 1.155) |

Ratio of I/O means: 15.477x; CPU elapsed change: -0.301%. Calculated before rounding.

All final queues are reported as actually measured. Boosting can legitimately leave a CPU hog in Q0 or Q1 at exit. CPU ms means elapsed scheduled rdtime, including the active dispatch; it is not exact retired CPU cycles.

Per-app elapsed starts at the shared post-exec release timestamp and ends after computation/file cleanup, before reporting. Release wall ends after child output/draining and reap; total wall also includes setup. A nominal tick is 100ms. Runnable wait and disk sleep were not separately measured.

Stability: MLFQ usertests -q passed on 1 and 3 CPUs.
Slow regression tests: NOT RUN by this suite. Finite stress is not a mathematical proof of race freedom.
RR is the instrumented project baseline, not a verified untouched upstream checkout.

Historical reference (separate run, not pooled): RR CPU451 / I/O461.333 ticks; MLFQ CPU458 / I/O31.333 ticks. Fresh timings are not acceptance targets. All six planned default trials are reported without performance-based retries. Partial preflight runs were interrupted for compiler/whitespace changes and are preserved locally, not used as trials.

Conditions: QEMU8.2.2, RISC-V GCC11.4.0, Ubuntu22.04 WSL2, Intel i7-6600U, 4 host logical CPUs; default benchmark uses 1 guest CPU, 128MiB RAM, CPU bound10,000,000 (664579 primes), I/O20 real file iterations, synchronized post-exec barrier. n=3 per policy; host scheduling and emulation contribute variability, so no statistical significance or universal speedup is claimed. Raw trials and manifest: integrated_evidence/.
