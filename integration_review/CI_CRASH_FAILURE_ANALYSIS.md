# Linux crash-recovery CI failure analysis

Branch: `feature/cea-final-integration`. Baseline: `f17d584` (PR #1).

## Root cause and test contract

The reproduced `FAIL: match failed ('wait',)` is a host test-harness startup race. `QEMU.__init__()` starts **make**, sleeps one second, then allows commands to be sent without checking whether QEMU, the guest UART, or the shell is ready. Startup time depends on build checks and host scheduling. The Linux push/PR jobs execute identical commands; their different results do not select different kernel configurations. The macOS job runs only the checked `proctest long` smoke tests on both policies; it never runs this legacy crash harness. `run_suite.py` sets CPU counts only in its child environments, so it does not change later workflow steps: the Linux legacy tests use the Makefile default of three CPUs and default MLFQ.

`forphan` creates `file0`, keeps its descriptor open, unlinks it, checks that reopening fails, and prints `wait for kill and reclaim <inode>`. `dorphan` creates and enters `dd`, unlinks `../dd`, and prints `wait for kill and reclaim`. Both then sleep indefinitely. The harness must see a line starting with `wait`, kill QEMU, reboot the **same image**, and see a line starting with `ireclaim`. Boot runs `initlog()` followed by `ireclaim()`: the latter finds allocated inodes with zero links and releases them in logged transactions.

The baseline transcripts demonstrate two bad startup outcomes:

- Guest reaches `init: starting sh` and `$ `, but no `forphan` echo or completion marker appears. This is consistent with input arriving before UART initialization (which explicitly clears its receive FIFO).
- Guest echoes `forphan` **before** `init: starting sh`; the shell subsequently prints its prompt, then the child prints `$ wait for kill and reclaim 32`. The operation completed, but `re.match('wait', line)` rejects the prompt-prefixed line. This directly explains the reported matcher failure without a filesystem or scheduler failure.

`balloc: write bitmap block at sector 46` in the supplied Actions excerpt is printed by **host mkfs**, not guest recovery. The excerpt alone cannot distinguish these two startup outcomes. We have reproduced both locally; the original Actions guest transcript is unavailable here. Thus the shared startup race is established locally, but the precise outcome on that runner is not proven.

## Smallest fix

Replace the fixed startup sleep in `test-xv6.py` with `self.monitor(r'^\$ ', timeout=30)`. Input is sent only after a shell prompt has actually arrived. Boot has an explicit, bounded 30-second readiness check. This replaces an unconditional one-second assumption; it does not increase any existing assertion timeout. Orphan `wait` and `ireclaim` checks remain 30 seconds, full usertests remains 600 seconds, and the log test retains its original two-second crash interval and maximum 20 attempts. No existing matching expressions, guest tests, recovery code, scheduler policy, or workflow are weakened or skipped.

The readiness-only matrix also exposed a second harness defect: RR attempt 03 failed to boot recovery because QEMU could not acquire the fs.img write lock. The runs were serial. The old `crash()` guessed that make’s first direct child was QEMU; `stop()` terminated only make and never waited for QEMU/output shutdown. The final fix starts make in a new session, SIGKILLs its entire process group for an abrupt crash, and uses process-group termination plus `communicate()` to reap make and drain inherited output to EOF before reusing the image. A three-second cleanup grace period falls back to group SIGKILL; this is process cleanup, not extra guest execution time. The abrupt crash remains SIGKILL. A synthetic make/grandchild regression checks both stop and crash cleanup; the final real-QEMU matrix rechecks image reuse. The ordinary test deadlines are unchanged.

All kernel, user, Makefile, and existing tools sources are checked against baseline SHA-256 values. C1–C17 implementations and documented policy decisions therefore remain unchanged. Runtime regression coverage is recorded below; finite testing does not prove absence of all races.

## Reproduction environment and evidence

All work was in this clone. The original fixed source project was not modified. Local evidence directory: `integration_review/local/crash-investigation/` (ignored build/raw-evidence directory). Selected portable text evidence is committed under `integration_review/ci_crash_evidence/`.

CI uses Ubuntu 24.04 and Python 3.12 with distribution QEMU; this host differs (exact versions in `environment.json`). Its system QEMU 6.2 is below the Makefile minimum 7.2. Initial `python3 test-xv6.py crash` using that binary failed with a broken pipe, so this is recorded as an environment failure, not a reproduction. Subsequent commands put the existing local QEMU 8.2.2 first in PATH; `make qemu` still supplies exactly the CI machine/device options: `virt`, no BIOS, 128 MiB, three CPUs, nographic, modern virtio-mmio, raw fs.img on virtio-blk. Scheduler defaults to MLFQ; the comparison explicitly exports `SCHED=RR`. Compiler optimization and all Makefile flags remain unchanged.

The unchanged full crash command also failed in log recovery on `f5`: the captured directory listing contained only f0/f2/f3. Fixed full crash repeats also exposed missing `f5`, under both MLFQ and RR, while listing other stress files. This is a separate unresolved failure: the harness crashes two seconds after sending `logstress`, without a handshake proving all six files exist durably. Incomplete workload startup or an interrupted uncommitted create is plausible; the current transcripts do not establish whether f5 was created and committed before the crash. Therefore they do not prove a filesystem recovery defect or a timing-only cause. No speculative log-test, filesystem, or scheduler change is made. This is separately recorded, not counted as the requested orphan failure. A probe accidentally overlapped this initial run and received an image-lock error; that probe is excluded. All subsequent image-based runs are serial. One initial transcript observer failed before launching QEMU because of a diagnostic module-registration mistake; it is also excluded.

For the repeat matrix, an unchanged saved copy of the original harness executes its original test functions. A diagnostic observer adds per-QEMU transcript snapshots only; it does not alter sleeps, input, matching, CPU settings, or decisions. Each attempted result and raw transcript is retained. The fixed verification invokes the CI commands directly, followed by additional scheduled crash repeats, retaining every failure rather than replacing it with a retry.

## Verification results

| Check | Recorded result |
|---|---|
| Original scheduled orphan matrix, three CPUs | MLFQ 0/3 passed; RR 0/3 passed. Four prompt-prefixed markers, two missing command/completion echoes. |
| Pinned formatting, clean RR/MLFQ builds | Passed; final formatter dry-run also passed. |
| `run_all.sh --full` | Passed all functional/demo/stress checks, three benchmarks per policy, two-hog workloads, and quick usertests on one/three CPUs. |
| Negative automation | All 19 controls passed, including expected invalid-evidence and runner-failure rejections. |
| Original full `python3 test-xv6.py usertests` | **Failed** its unchanged 600-second cumulative deadline during `bigdir`, after all quick tests. |
| Isolated `python3 test-xv6.py bigdir` | Passed with its existing 600-second limit. Supports cumulative runtime exhaustion; does not complete the remaining full-suite slow cases. |
| Readiness-only full crash matrix | MLFQ 3/5 passed, RR 1/3 passed. Three failures were missing f5; one was recovery-image write-lock acquisition. All orphan recovery cases reached passed. |
| Final readiness + cleanup full crash matrix | MLFQ 2/3 passed; RR 3/3 passed. The one failure was missing f5, before orphan tests. **5/6 full passes**, not a completely green matrix. No prompt or image-lock failures. |
| Synthetic cleanup regression | Normal stop and abrupt crash reaped make and left no live synthetic grandchild. |
| Final two-second delayed QEMU launch | Both file-orphan and directory-orphan recovery passed; 12/12 final orphan recovery cases passed including the full crash matrix. |
| Final syntax, whitespace, source integrity | Python compilation and whitespace checks passed; all 90 protected sources unchanged. |

The final matrix reaches ten orphan recovery cases (file + directory in each of five complete runs), all passing. Failed log runs abort before the orphan section and are not counted as orphan passes. The separate delayed-launch checks exercise file and directory orphan recovery directly. Every scheduled attempt is retained; no failed full test is relabeled as a pass because a later attempt succeeds.

Full usertests and the broad suite were run after startup synchronization. The subsequent cleanup change affects process shutdown, so it was verified with synthetic descendant checks, six further full crash commands, and repeated delayed-launch orphan checks. Kernel/user/build/orchestrator sources remained byte-identical throughout; the broad suite was not needlessly rerun for this host shutdown-only change.

## Readiness and recommended next action

**Ready for a controlled diagnostic GitHub Actions rerun after approval to push; not verified green and not ready to merge.** The supplied orphan failure is reproduced and the two evidenced harness defects are fixed locally. The full local usertests command still has a recorded timeout, and final full crash testing still has a missing-f5 failure. The root cause of missing f5 is uncertain, so no speculative fix is committed for it.

After approval to push, rerun the existing Linux workflow with unchanged assertions, budgets, QEMU settings, and policy. Preserve `test-xv6.out` immediately on failure (download/upload it as diagnostic evidence before another legacy test overwrites it), alongside the complete step logs and tool versions. If f5 fails remotely, collect pre-crash worker/file-creation evidence to distinguish incomplete startup/uncommitted creation from loss of a committed create. Do not treat a later green rerun as proof that this intermittent failure is resolved. A normal rerun on the old remote commit will not exercise this local fix; approval to push the new commit is needed first. No push or merge was performed.

## Commands

The local PATH override selects a supported QEMU without changing `make qemu` arguments:

```sh
export PATH=/home/i7__6thgen/qemu-local/bin:$PATH
make fmt CLANG_FORMAT=.ci-venv/bin/clang-format
git diff --exit-code -- kernel user mkfs
QEMU=qemu-system-riscv64 bash tools/run_all.sh --full --output integration_review/local/crash-investigation/ci
python3 tools/test_automation.py integration_review/local/crash-investigation/ci --output integration_review/local/crash-investigation/negative-ci
python3 test-xv6.py usertests
python3 test-xv6.py crash
SCHED=RR python3 test-xv6.py crash
```

`run_all.sh --full` performs separate clean builds for RR and MLFQ; functional, demo, focused scheduler checks; three benchmark trials per policy; two-hog workloads; MLFQ scheduler checks on two/three CPUs; and quick usertests on one/three CPUs. Negative automation verifies evidence rejection and runner failure/cleanup behavior (C5–C8). The additional crash commands use the Makefile's default three CPUs, including when changing scheduler policy. Delayed-launch checks wrap only QEMU execution with a two-second sleep; version/help queries are passed through immediately.
