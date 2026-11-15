# Final estimated rubric assessment
Provisional engineering estimate, not the university's assigned mark. Every score uses source plus fresh runtime evidence; addressing an issue alone is insufficient.

| Rubric | Maximum | Estimated | Evidence |
|---|---:|---:|---|
| Scheduler Logic & Correctness |2|2|Three levels, exact allotment demotion, retention, repeated boosts and near-equal CPU progress on1/2/3 CPUs; documented one-tick turns|
| Kernel Integration & Stability |2|2|Per-CPU cursor ownership and protected interval/name data; quick suite1/3 CPUs and focused lifecycle/migration/exec stress|
| Test Application Design |2|2|Deterministic validated prime answer, genuine file I/O, common post-exec release and checked failures|
| Functional Demonstration |2|2|Fresh RR/MLFQ demos, six default trials, two-hog cases and20 positive/negative automation outcomes|
| Code Quality & Readability |2|1|Formatted/commented C and explicit errors; dense host-side orchestration/regex validation would benefit from further decomposition and independent maintainability review|
| TOTAL |10|**9**|Conservative estimate; package readiness is assessed separately|

The1/2 readability estimate reflects remaining host-tool complexity, not a known scheduler defect. Slow-table coverage and remote CI/macOS are explicitly not overstated; absence of a mathematical race-freedom proof is not itself a rubric failure. Complete candidate ZIP passed CRC/extraction/build/smoke; final archive identity and readiness are recorded separately.
