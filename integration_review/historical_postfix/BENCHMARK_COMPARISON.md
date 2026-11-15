# Verified post-fix results

VERDICT: ALL REQUESTED CHECKS PASSED

Eligibility was fixed before execution: checked zero child statuses, correct inputs/answers, complete metrics and no execution failures. No dispatch-count cutoff, speed threshold or outcome-based retry.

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

All final queues are reported as actually measured. Boosting can legitimately leave a CPU hog in Q0 or Q1 at exit. CPU ms means elapsed scheduled rdtime, including the active dispatch; it is not exact retired CPU cycles.

Per-app elapsed starts at the shared post-exec release timestamp and ends after computation/file cleanup, before reporting. Release wall ends after child output/draining and reap; total wall also includes setup. A nominal tick is 100ms. Runnable wait and disk sleep were not separately measured.

Stability: MLFQ usertests -q passed on 1 and 3 CPUs.
Slow regression tests: NOT RUN by this suite. Finite stress is not a mathematical proof of race freedom.
RR is the instrumented project baseline, not a verified untouched upstream checkout.


Independent recalculation: independent_benchmark_statistics.json agrees with unrounded production means. No trials were discarded or retried. Two-hog runs are single examples, not additional default trials. The division-based overflow-safe prime bound adds integer division versus the historical implementation; input and mathematical work are unchanged, but old absolute CPU timings must not be treated as scheduler-only before/after comparisons. All post-fix policies use identical application source.
