# CEA report structure

The completed manuscript is `submission/CEA_FINAL_REPORT.md`; this file remains a reusable outline.

1. Introduction, problem statement and objectives.
2. Actual environment and pinned upstream baseline provenance.
3. Instrumented RR versus MLFQ design: three levels, one-tick peer turns,2/4/8 demotion allotments, retention and100-tick boosts.
4. Kernel integration: per-CPU cursor ownership, process locks, atomic clock snapshots and exec-name locking.
5. getprocinfo buffer ABI, sampled CPU ticks, dispatch count and64-bit elapsed scheduled-time snapshot semantics.
6. Deterministic CPU workload and genuine file workload; common post-exec release barrier; default sizes unchanged.
7. Methods and eligibility fixed before running: all attempts retained, no favorable-outcome retries, identical emulator/configuration, alternating trial order and reset images.
8. Functional, negative, fairness, lifecycle and quick regression results with exact paths; slow tests explicitly marked NOT RUN unless executed.
9. Every raw benchmark trial, unrounded means, ranges and sample variation. Report measured final queues rather than assumingQ2 at exit.
10. Analysis distinguishing running, ready-waiting, blocked and elapsed time. Do not attribute all non-running time to scheduler wait or call rdtime exact CPU cycles.
11. Limitations: finite tests, implicit queue scans, coarse timer sampling, simple sleep gaming, best-effort SMP priority decisions and emulator/host effects.
12. Conclusion on application behavior and scheduler design; real source references; reproduction and full-ZIP extraction/build evidence.

Student names/roll numbers may remain placeholders. Never paste old historical numbers into a post-fix results section or claim that `usertests -q` includes the slow table.
