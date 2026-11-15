# Fixes implemented

Backup and preservation: BASELINE_STATE.md and backups/. The outer source tree is authoritative. The old nested duplicate and verification_audit/ remain preserved; neither is included as active source in the ZIP.

| Issue | Disposition | Source | Change and verification |
|---|---|---|---|
| C1 | FIXED | kernel/proc.h:28 | Each hart exclusively owns its per-CPU cursors; scans use a fixed start. p->lock still protects selection/state; no new lock crosses swtch. Focused tests passed on1/2/3 CPUs. |
| C2 | DOCUMENTED / DESIGN RETAINED | kernel/proc.c:38 | Option A: one-tick peer rotation,2/4/8 charge allotments between sleeps. Boundary/saturation/retention/boost/fairness tests pass. The PDF does not mandate uninterrupted2/4/8 turns. |
| C3 | FIXED | kernel/proc.c:907 | Protected dispatch_start and completed elapsed intervals; active RUNNING interval included once.64-bit cpu_time avoids old32-bit truncation. Self/sleeping/monotonic/multicore snapshots tested. Label is elapsed scheduled rdtime, not exact cycles. |
| C4 | FIXED | Makefile:65 | Quoted debug-prefix option. Clean builds passed in the actual path containing spaces and in the approved /tmp space-free copy, with no workaround on the fixed tree. |
| C5 | FIXED | tools/xv6run.py:18 | Nonce-tagged runstatus wait result required; boot/EOF/panic/timeout/nonzero guest/duplicate/missing status fail. QEMU terminate/kill/wait in finally. Fake and real failure tests pass. |
| C6 | FIXED | tools/run_all.sh:2 | Checked Python orchestration, explicit QEMU/version, exclusive lock, fresh images, new run directories, manifest/status/hash records and process-group timeout cleanup. Historical data unchanged. Final shell-wrapper CRLF corrected to LF. |
| C7 | FIXED | tools/evidence.py:83 | Exact named assertions, policy/input/prime identity, completion/status/metrics/hash/failure checks; actual final queues reported. Nine corrupted fixtures rejected; valid control accepted. Quick/slow scope explicit. |
| C8 | FIXED | tools/run_suite.py:92 | No dispatch-count eligibility proxy, speed threshold or outcome-based retry. Three scheduled trials per policy retained; order alternates. Failed attempts abort as failed evidence, not silently replaced. |
| C9 | FIXED | user/bench.c:40 | Post-exec readiness and shared release timestamp; checked pipe/exec/fork/read/write/wait/status cleanup. Defaults unchanged. Max4 hogs is explicit FD-budget bound. Injected exec/fork cleanup failures detected;4-hog and3-CPU smoke passed. |
| C10 | FIXED | GUIDE_FROM_ZERO_TO_VIVA.md; REPORT_TEMPLATE.md; README_START_HERE.md | Replaced unsupported claims and completed a fresh manuscript. Historical SUMMARY remains byte-identical and is explicitly superseded. Running/ready/blocked/wall/tick/dispatch semantics distinguished. |
| C11 | DOCUMENTED LIMITATION | kernel/proc.c:739 | Short actual sleeps can reset allotments and avoid demotion. Retained simplified early-block priority rule required by CEA; no anti-gaming change that would silently alter it. |
| C12 | FIXED | Makefile:86 | Only RR/MLFQ accepted. Content stamp invalidates C objects on policy changes. RR->MLFQ->RR boot identities and object/binary changes tested; unchanged incremental build did not recompile. Concurrent different-policy makes in one directory unsupported. |
| C13 | FIXED | user/workload.h:5 | Bounded decimal parsing before multiplication; safe d<=n/d; checked fork/wait/getprocinfo and benchmark failures. Defaults preserved; invalid and very large arguments fail with guest nonzero status. |
| C14 | FIXED | kernel/trap.c:15 | Atomic relaxed loads and atomic writes under tickslock. Approximate timestamp contract documented; no tickslock acquisition under p->lock. Uptime/boost/ctime exercised on multiple CPUs. |
| C15 | FIXED | tools/make_submission.py:13 | Prerequisite/evidence/runtime-source checks, explicit in-project destination, exclusive new ZIP, allowlist of source/report/results, duplicate/build exclusions. Does not run make clean or ignore cleaning failures. CRC/extraction/rebuild outcome is in FINAL_SUBMISSION_READINESS.md. |
| C16 | FIXED | kernel/exec.c:131 | exec name writes and procinfo reads use p->lock. Repeated alternate-path exec and concurrent snapshots passed on1/2/3 CPUs. |
| C17 | FIXED | user/proctest.c:48 | Synthetic arithmetic uses volatile unsigned accumulators; wrapping is defined and work remains observable. Functional/demo and independent focused tests passed. |

C1 ownership reasoning: only scheduler() on a hart reads/writes that hart's rr_next. scheduler contexts never migrate; interrupts are disabled during selection. Processes may migrate, but their state/counters/start time are serialized by p->lock. Therefore the old cross-hart cursor race has no shared cursor object remaining. This reasoning addresses that race; finite tests do not establish absence of every possible kernel race.

C3 interval reasoning: set dispatch_start under p->lock immediately before swtch; add elapsed and clear start under the same lock after return. A RUNNING snapshot adds now-start without changing the accumulated total. State transitions retain p->lock until the scheduler completes accounting, so no observer double-counts an unfinished interval as completed. All harts use the common QEMU virt timer.
