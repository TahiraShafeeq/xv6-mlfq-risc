# Integrated test results

Independent destination run; historical source passes are not reused as proof. Toolchain: QEMU8.2.2 and RISC-V GCC11.4.0 on Ubuntu22.04/WSL2. All commands below had expected outcomes.

| Kind | Policy | CPUs | Guest command | Exit | Raw log |
|---|---|---:|---|---:|---|
| build | RR | 1 | checked clean then build | 0 | integrated_evidence/build_RR_1cpu.log |
| functional | RR | 1 | proctest long | 0 | integrated_evidence/functional_RR_1cpu.log |
| demo | RR | 1 | mlfqtest 130 | 0 | integrated_evidence/demo_RR_1cpu.log |
| stress | RR | 1 | schedcheck | 0 | integrated_evidence/stress_RR_1cpu.log |
| build | MLFQ | 1 | checked clean then build | 0 | integrated_evidence/build_MLFQ_1cpu.log |
| functional | MLFQ | 1 | proctest long | 0 | integrated_evidence/functional_MLFQ_1cpu.log |
| demo | MLFQ | 1 | mlfqtest 130 | 0 | integrated_evidence/demo_MLFQ_1cpu.log |
| stress | MLFQ | 1 | schedcheck | 0 | integrated_evidence/stress_MLFQ_1cpu.log |
| stress | MLFQ | 2 | schedcheck | 0 | integrated_evidence/stress_MLFQ_2cpu.log |
| stress | MLFQ | 3 | schedcheck | 0 | integrated_evidence/stress_MLFQ_3cpu.log |
| benchmark | RR | 1 | bench | 0 | integrated_evidence/benchmark_RR_trial1.log |
| benchmark | MLFQ | 1 | bench | 0 | integrated_evidence/benchmark_MLFQ_trial1.log |
| benchmark | MLFQ | 1 | bench | 0 | integrated_evidence/benchmark_MLFQ_trial2.log |
| benchmark | RR | 1 | bench | 0 | integrated_evidence/benchmark_RR_trial2.log |
| benchmark | RR | 1 | bench | 0 | integrated_evidence/benchmark_RR_trial3.log |
| benchmark | MLFQ | 1 | bench | 0 | integrated_evidence/benchmark_MLFQ_trial3.log |
| two_hogs | RR | 1 | bench 10000000 20 2 | 0 | integrated_evidence/two_hogs_RR_1cpu.log |
| two_hogs | MLFQ | 1 | bench 10000000 20 2 | 0 | integrated_evidence/two_hogs_MLFQ_1cpu.log |
| stability | MLFQ | 1 | usertests -q | 0 | integrated_evidence/stability_MLFQ_1cpu.log |
| stability | MLFQ | 3 | usertests -q | 0 | integrated_evidence/stability_MLFQ_3cpu.log |

Post-suite checks:

| Check | Exit | Expected outcome met |
|---|---:|---|
| negative_automation | 0 | True |
| inline_panic_runner | 1 | True |
| standalone_cpu | 0 | True |
| standalone_io | 0 | True |
| negative_guest_0 | 1 | True |
| negative_guest_1 | 1 | True |
| negative_guest_2 | 1 | True |
| negative_guest_3 | 1 | True |
| negative_guest_4 | 1 | True |
| negative_guest_5 | 1 | True |
| negative_guest_6 | 1 | True |
| negative_guest_7 | 1 | True |
| four_hogs | 0 | True |
| mixed_3cpu | 0 | True |
| switch_RR_14 | 0 | True |
| switch_RR_14_boot | 0 | True |
| switch_MLFQ_16 | 0 | True |
| switch_MLFQ_16_boot | 0 | True |
| switch_RR_18 | 0 | True |
| switch_RR_18_boot | 0 | True |
| unchanged_incremental | 0 | True |
| invalid_policy | 2 | True |
| compiler_failure | 2 | True |
| format_dry_run | 0 | True |
| format_second | 0 | True |
| python_syntax | 0 | True |
| diff_check | 0 | True |
| package | 0 | True |
| package_refuse_overwrite | 2 | True |
| package_clean_RR | 0 | True |
| package_build_RR | 0 | True |
| package_smoke_RR | 0 | True |
| package_bench_RR | 0 | True |
| package_clean_MLFQ | 0 | True |
| package_build_MLFQ | 0 | True |
| package_smoke_MLFQ | 0 | True |
| package_bench_MLFQ | 0 | True |

Functional checks: RR20 and MLFQ22 named assertions. Focused tests cover exact allotments/saturation, repeated boosts, histogram/accounting, active and sleeping snapshots, invalid addresses/PIDs, lifecycle/reuse, fairness, and concurrent exec snapshots. Stress passed RR1CPU and MLFQ1/2/3CPUs. Quick usertests passed MLFQ1/3CPUs. Full slow and crash suites were NOT RUN locally; they remain enabled in Linux CI. macOS execution and new GitHub Actions execution are NOT VERIFIED.

Negative automation has 19 cases (two valid controls, nine invalid-evidence fixtures, eight invalid-runner cases); all passed and left no fake QEMU running. An additional inline-panic runner rejection/cleanup check also passed (20 automation outcomes total). Standalone CPU and genuine I/O applications passed. Eight real guest failures returned nonzero as expected; four-hog and3CPU mixed success controls passed. Policy switching RR->MLFQ->RR boot identities passed, unchanged incremental objects retained timestamps, invalid policy and forced compiler failure rejected.

Packaging: new archive refused overwrite, CRC and every declared input hash passed, clean extraction rebuilt both policies and passed proctest long plus synchronized small benchmarks. This is an integration packaging smoke artifact, not a redesigned university submission. Final manuscript remains the prior draft.

Formatting: clang-format22.1.5 dry-run Werror and unchanged second pass passed. Python compilation, workflow YAML parse/required-command checks and git diff --check passed. The real macOS warning is addressed with explicit accumulator reads and retained -Werror; actual macOS remains pending.

Interrupted preliminary runs are preserved locally, do not count as completed tests, and were interrupted solely to complete compiler/whitespace corrections before the final source freeze. Finite tests do not prove universal race freedom. Raw originals, process statuses and archive are retained under ignored local/; portable evidence exposes digests without host paths.
