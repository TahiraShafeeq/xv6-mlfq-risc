# Final integration report

**READY TO PUSH FOR GITHUB ACTIONS TESTING.** The original repository is integrated and independently verified locally. No push or merge has occurred. This verdict does not claim a new GitHub Actions or macOS pass.

## Workspaces and history

SOURCE is the read-only verified workspace; DESTINATION is this original GitHub clone (project-relative root: `.`). Exact workstation paths are recorded in ignored `local/workspace_paths.json` and `local/FINAL_INTEGRATION_REPORT_WITH_PATHS.md`, rather than publishing personal paths in commits.

Branch: `feature/cea-final-integration`. Remote: https://github.com/TahiraShafeeq/xv6-mlfq-risc.git. Original commit `5dfe7b9aef9b8a3ae9b0643ba5534192296d47e2` remains an ancestor. The working tree was clean before integration.

All 2,290 Source files were hash-checked unchanged. All 18 checked destination historical/specific files retain original contents, including pre-fix results, previously tracked binaries/archive, README, LICENSE and editor settings. SOURCE_AND_HISTORY_INTEGRITY.json records preservation and intentional differences; PROJECT_COMPARISON.md classifies the complete file comparison.

## Integrated changes

Targeted kernel/process/timer/syscall/accounting changes, validated scheduler switching, robust CPU/file applications, synchronized benchmarks, focused multicore/lifecycle tests, checked guest-status automation and evidence validation, safe packaging, corrected documentation and workflow updates are integrated. Kernel inputs remain byte-identical to Source. Destination-only changes cover explicit accumulator reads for the real macOS warning, whitespace fixes, portable evidence packaging, Git-aware docs, path anonymization and CI negative tests. INTEGRATION_CHANGELOG.md details them.

| Audit ID | Preserved disposition |
|---|---|
| C1 | FIXED: per-hart cursor ownership and fixed-start scans |
| C2 | DESIGN RETAINED: one-tick peer rotation; 2/4/8 demotion allotments, accurately documented |
| C3 | FIXED: protected active-dispatch accounting and 64-bit elapsed-time proxy |
| C4 | FIXED: quoted debug-prefix option |
| C5 | FIXED: checked nonce statuses, panic/EOF/timeout handling and cleanup |
| C6 | FIXED: checked immutable orchestration, explicit emulator and fresh images |
| C7 | FIXED: strict semantic, assertion, policy, metric and hash validation |
| C8 | FIXED: all scheduled trials retained; no performance eligibility or retry |
| C9 | FIXED: post-exec readiness/release barrier and checked child cleanup |
| C10 | FIXED: corrected scheduler/accounting claims; preserved draft and historical evidence labels |
| C11 | DOCUMENTED LIMITATION: early actual sleep resets allotment; sleep gaming intentionally retained |
| C12 | FIXED: accepted-policy validation and automatic object invalidation |
| C13 | FIXED: bounded arguments, safe arithmetic and error handling |
| C14 | FIXED: atomic tick snapshots without lock inversion |
| C15 | FIXED: verified prerequisites, new in-project ZIP, exclusions and overwrite refusal |
| C16 | FIXED: exec-name snapshots share process locking |
| C17 | FIXED: unsigned observable load arithmetic; destination adds explicit compiler-portable reads |

## Independent local verification

All required checks passed in the destination, with QEMU8.2.2 / RISC-V GCC11.4.0 / Ubuntu22.04 WSL2. The full run's runtime AND host-tool source hashes still match after commits.

- Clean RR and MLFQ builds; RR20/20 and MLFQ22/22 functional assertions.
- Focused stress: RR1CPU, MLFQ1/2/3CPUs, repeated boosts, fairness, accounting, lifecycle/reuse and concurrent exec snapshots.
- Quick usertests passed on1 and3CPUs.
- Standalone CPU and genuine file-I/O applications; six synchronized default trials; both two-hog runs; four-hog and3CPU mixed controls.
- 19 negative-automation fixture/control outcomes plus one inline-panic rejection/cleanup outcome: all20 passed. Eight real guest failure cases failed as expected.
- RR->MLFQ->RR switching, correct boot identities, unchanged incremental object timestamps, invalid policy and forced compiler failure checks passed.
- clang-format22.1.5 dry-run Werror and unchanged second formatting pass; Python syntax, YAML parsing, retained workflow commands, whitespace and privacy/binary/deletion checks passed.
- New package passed CRC and every input hash; overwrite was refused unchanged; clean extracted RR/MLFQ builds, functional and small synchronized benchmark smoke passed.
- No QEMU process remained after verification.

37 post-suite commands met their expected outcomes. INTEGRATED_TEST_RESULTS.md lists commands/statuses; integrated_evidence/ contains validated portable logs/manifests and package digest. Raw originals remain unchanged under ignored local/. Build logs and manifest have clearly identified portable derivatives; guest logs are byte-identical. PROVENANCE.json records original/export digests.

Preliminary runs interrupted for compiler/whitespace corrections are retained locally, excluded from completed trials, and not discarded because of timings. The final complete run alone supplies the reported results.

## Fresh benchmark results

| Metric | RR trials | MLFQ trials | RR mean | MLFQ mean |
|---|---|---|---:|---:|
| CPU elapsed ticks | 440,437,450 | 442,441,440 | 442.3333333333333 | 441 |
| I/O elapsed ticks | 452,447,463 | 29,35,24 | 454 | 29.333333333333332 |

Ratio of I/O means:15.477272727272728x. CPU elapsed change:-0.30143180105500766%. Historical means (RR CPU451/I/O461.333, MLFQ CPU458/I/O31.333) remain a separate reference, not acceptance targets or pooled observations. All prime results were664579. INTEGRATED_BENCHMARKS.md includes all measurements, ranges and sample SD. With n=3 and host/emulator variability, no statistical significance or universal speed guarantee is claimed.

## GitHub Actions and exclusions

Actual previous run42351440749 is diagnosed in GITHUB_ACTIONS_DIAGNOSIS.md: Linux failed because formatting changed tracked files; macOS failed with set-but-unused accumulator warnings under -Werror. Formatting is committed and pinned; explicit reads address the compiler warning without disabling warnings. Both policy builds and checked smoke are configured on macOS. The Linux workflow retains the original full slow usertests/crash checks and adds the independent suite and negative fixtures.

Local Linux verification passed. New GitHub Actions, actual macOS execution, the full slow suite and crash suite are NOT VERIFIED locally. Those remote jobs must run after an authorized push. Their uncertainty is not represented as a local test failure, nor as a remote pass.

Excluded from new commits: nested duplicate, backups, original fixture trees, upstream build tree/archive, formatter installation, generated kernels/objects/images, raw host metadata/log archive, partial runs and package ZIP/extraction directories. Existing tracked historical artifacts are preserved rather than deleted. The original assignment PDF is intentional documentation. The university manuscript is copied with path/trailing-space cleanup only; redesign remains deferred.

Code whitespace/formatter checks remain enabled. Narrow evidence attributes preserve original CRLF/terminal blank lines and raw console prompt spaces without changing immutable evidence.

## Local commits and remaining work

The tested implementation/CI commits are:

- `676d1b4729daed07e4bd17ffb623f1da23feecc4`: Pin formatting and test both scheduler policies in CI
- `e8538846d8a543f99ef868529034b883c479c91b`: Validate guest statuses and preserve reproducible test evidence
- `9c6812e85217d9d4cc520e0a9052beb1f07e9f4a`: Harden workloads and add focused scheduler tests
- `04ccae249498393866d5f3535bb0de57871d7f00`: Fix scheduler ownership and process accounting

The documentation/evidence commit containing this report follows those four commits; retrieve its own hash with `git log -1 --format=%H -- integration_review/FINAL_INTEGRATION_REPORT.md`. The private final report also records the completed commit list.

Remaining local blockers: none. Ready for an explicitly authorized push to trigger Actions; no push or merge has been performed. Actual CI verification and later university report redesign remain separate subsequent work.
