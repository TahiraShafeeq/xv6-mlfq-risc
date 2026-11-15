# GitHub Actions diagnosis

Actual prior run: [42351440749](https://github.com/TahiraShafeeq/xv6-mlfq-risc/actions/runs/42351440749), original commit 5dfe7b9aef9b8a3ae9b0643ba5534192296d47e2, 2026-11-07. Original API log archive is preserved locally without modification and excluded from Git because runner paths/credential setup metadata are unnecessary to publish.

Linux installed clang-format 21.1.6 successfully, then failed at `make fmt && git diff --exit-code`. Eleven tracked C/header files changed. Compile and regression steps were skipped; this run supplies no evidence of Linux runtime failure or success.

macOS installed riscv64-elf-gcc successfully, then failed compiling proctest.c at original lines 30,124,176: `variable 'x' set but not used [-Werror=unused-but-set-variable=]`. Compilation used -Wall -Werror. The integration adds explicit (void)x reads in those three paths and the two corresponding demo paths and both analogous focused-test accumulators, retains unsigned arithmetic, and keeps -Werror. No new macOS execution has occurred.

The workflow keeps its original destination checkout@v7 (successful in that run), pins formatter 22.1.5 to the locally validated formatting version, and uses an explicit Ubuntu24.04 environment and Python3.12. qemu-system-misc supplies RISC-V QEMU on that distribution; the runner rejects versions below7.2. Linux executes the complete checked integration suite, negative fixtures, and the original full usertests/crash commands. macOS installs QEMU as well as the cross compiler, builds both policies by switching, and checks proctest long guest statuses. Linux timeout60min and macOS30min are explicit. These are compatibility preparations, not claims of green CI.

The full Linux suite uses fcntl and lscpu; it is intentionally Linux-only. macOS uses the portable individual runner, not that Linux orchestrator. Further Homebrew/compiler/runner changes and real Actions timeouts remain subject to the next remote run. Full slow and crash commands remain enabled even though only quick local regressions are required for integration.

Formatting is applied to destination files with clang-format22.1.5. Independent dry-run and a second unchanged formatting pass are recorded in INTEGRATED_TEST_RESULTS.md. The former formatter failure is addressed by committed formatting and version pinning, not disabling the check.
