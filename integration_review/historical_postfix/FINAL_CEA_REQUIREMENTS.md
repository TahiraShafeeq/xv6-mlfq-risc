# Final CEA requirements

Official authority: supplied pages55–57.

| Requirement | Status | Evidence |
|---|---|---|
| xv6 environment | MET | QEMU8.2.2/GCC11.4.0 recorded; root path and space-free builds pass |
| Original RR baseline | MET | Pinned untouched MIT source compiled/boot-tested; code comparison preserved. Quantitative comparisons use instrumented RR policy, explicitly distinguished. |
| Three MLFQ levels | MET | kernel/procinfo.h:6 |
| Highest-priority initialization | MET | allocproc resets priority/all counters; slot reuse and child tests |
| Correct demotion | MET | 2/4 charge allotments and Q2 saturation independently tested; one-tick peer turns documented |
| I/O priority retention | MET | Actual sleep preserves priority; blocking tests and genuine file benchmark |
| getprocinfo syscall | MET | Output-buffer ABI int getprocinfo(int,struct procinfo*); PID/address/lifecycle/accounting tests |
| CPU-bound application | MET | Default10,000,000 input; all default trials return664579 |
| Genuine I/O-bound application | MET | 20 logged open/truncate/write64/close iterations then unlink; no sleep proxy |
| Simultaneous workloads | MET | Post-exec readiness barrier; shared release timestamp; checked child statuses |
| Quantitative comparison | MET | Three trials each, unrounded means/ranges/SD and independent recalculation |
| Kernel stability | MET | Quick suite passed1/3 CPUs, focused stress1/2/3; no universal race-freedom claim |
| Technical report | MET | submission/CEA_FINAL_REPORT.md complete manuscript, student fields intentionally unfilled |
| Complete submission ZIP | MET | Complete candidate ZIP passed CRC, source-hash checks, clean extraction, RR/MLFQ rebuilds and functional/barrier smoke tests; final archive identity is recorded in FINAL_SUBMISSION_READINESS.md |

Baseline instrumentation and buffer-argument qualification are disclosed, not hidden as literal untouched-source/one-argument equivalence. Numeric allotments and boosting are project design choices beyond the PDF's minimum three-level rules.


Final exact archive verification completed: submission/CEA_MLFQ_SUBMISSION.zip, CRC/source integrity, clean extraction, both policy rebuilds and checked smoke passed (package_final_validation.json). The assessed kernel/user/Makefile source remains byte-identical to the successful primary run.
