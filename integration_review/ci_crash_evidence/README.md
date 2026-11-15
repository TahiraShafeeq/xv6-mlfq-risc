# Crash investigation evidence

`original-results.json` records all six scheduled baseline orphan attempts. Per-attempt host and QEMU logs show the startup race. `verification-results.json` records the readiness-only CI commands and eight full crash attempts; `final-results.json` records the final readiness/cleanup matrix; `delayed-results.json` records deliberate startup delay checks. `cleanup-results.json` checks process descendants; `isolated-bigdir-result.json` records the targeted slow-test diagnosis. No failed attempt was replaced by a retry.

The baseline full crash command is `baseline-02.log`; `baseline-02-guest.log` is its f5 failure transcript. `baseline-01.log` is the unsupported system-QEMU environment failure. `probe-01.log` is an excluded overlapping image-lock probe; `observed-forphan-01.log` is an excluded observer setup error. Formatter installation includes the initial restricted-network failure and successful installation.

`ci/` contains clean-build and full-suite logs/manifest. `negative-ci/` contains deliberately invalid evidence fixtures and validator logs: their rejection is expected, not a kernel regression. Raw artifacts and images remain in the ignored `integration_review/local/crash-investigation/` directory.

Diagnostic drivers are preserved for inspection. They were run from the repository root with their sibling files under the local evidence directory. `original-harness.py` there is exactly `git show f17d584:test-xv6.py`; drivers use host-specific local QEMU paths, which must be adjusted before replay on another host. The verification driver was already running when its saved file gained stale-output cleanup; obsolete last-failure copies from passing attempts are excluded here. Exit statuses and named attempt logs are authoritative.
