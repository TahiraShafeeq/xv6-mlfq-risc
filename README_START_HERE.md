# Start here

Read [GUIDE_FROM_ZERO_TO_VIVA.md](GUIDE_FROM_ZERO_TO_VIVA.md) for setup, actual scheduling/accounting semantics, safe test commands and packaging. The completed technical manuscript is [submission/CEA_FINAL_REPORT.md](submission/CEA_FINAL_REPORT.md).

Historical `results/SUMMARY.md` is unchanged pre-fix evidence. Integration results are in `integration_review/`; historical post-fix evidence is separately labeled there. Run `bash tools/run_all.sh --full` with QEMU>=7.2 to create a new run without deleting previous evidence. Policy switching is automatic; invalid values are rejected. Do not run concurrent builds in one source directory.

Use the explicit QEMU path, for example `export QEMU="$HOME/qemu-local/bin/qemu-system-riscv64"`. To run interactively: `make qemu SCHED=MLFQ CPUS=1 QEMU="$QEMU"`; Ctrl-A then X exits. No assumption is made that the distribution's default emulator is recent enough.

This clone preserves the original Git history. Read `integration_review/FINAL_INTEGRATION_REPORT.md` for local validation and CI readiness. Actual Actions results for this branch require a later push; nothing has been pushed.
