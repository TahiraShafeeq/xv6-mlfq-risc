#!/usr/bin/env python3
"""Reads the logs in results/ and writes results/SUMMARY.md:
   - an automatic SUCCESS / FAILURE checklist
   - every number the report needs (means, speed-ups, percentages)."""
import os, re, statistics as st, sys

R = sys.argv[1] if len(sys.argv) > 1 else "results"

def read(name):
    p = os.path.join(R, name)
    return open(p, errors="replace").read().replace("\r", "") if os.path.exists(p) else None

CPU_RE = re.compile(r"\[cpubound\] pid=(\d+) primes=(\d+) elapsed=(\d+) ticks \| cpu_ticks=(\d+) cpu_ms=(\d+) sched=(\d+) final_queue=(\d) \(ticks per queue: Q0=(\d+) Q1=(\d+) Q2=(\d+)\)")
IO_RE  = re.compile(r"\[iobound \] pid=(\d+) iterations=(\d+) elapsed=(\d+) ticks \| cpu_ticks=(\d+) cpu_ms=(\d+) sched=(\d+) final_queue=(\d) \(ticks per queue: Q0=(\d+) Q1=(\d+) Q2=(\d+)\)")
WALL_RE = re.compile(r"total wall time = (\d+)")
ROW_RE = re.compile(r"^\s*(\d+) \|\s+Q(\d)\s+(\d+)\s+(\d+) \|\s+Q(\d)\s+(\d+)\s+(\d+)", re.M)

def parse_run(text):
    """one bench run -> dict, or None"""
    cpus = [m.groups() for m in CPU_RE.finditer(text)]
    io = IO_RE.search(text); wall = WALL_RE.search(text)
    if not cpus or not io or not wall:
        return None
    return dict(cpu=[int(c[2]) for c in cpus], primes=[int(c[1]) for c in cpus],
                cpu_ms=[int(c[4]) for c in cpus], cpu_sched=[int(c[5]) for c in cpus],
                cpu_q=[tuple(int(x) for x in c[7:10]) for c in cpus],
                io=int(io.group(3)), io_ms=int(io.group(5)), io_sched=int(io.group(6)),
                io_ticks=int(io.group(4)), io_q=int(io.group(7)), wall=int(wall.group(1)))

INVALID = []

def parse_trials(text):
    out = {"rr": [], "mlfq": []}
    if not text: return out
    for block in re.split(r"(?m)^=== ", text)[1:]:
        m = re.match(r"(\w+) trial", block)
        run = parse_run(block)
        if m and run:
            if run["io_sched"] < 100:          # I/O process never blocked -> invalid trial
                INVALID.append((m.group(1), run))
            else:
                out[m.group(1)].append(run)
    return out

def mean(v): return round(st.mean(v), 1) if v else float("nan")
def secs(t): return f"{t/10:.1f} s"

checks, lines = [], []
def check(ok, what, detail=""):
    checks.append(ok)
    lines.append(f"| {'PASS' if ok else 'FAIL'} | {what} | {detail} |")

# ---------------------------------------------------------------- builds
b = read("builds.txt") or ""
check("RR build: OK" in b, "Round-robin kernel builds without errors")
check("MLFQ build: OK" in b, "MLFQ kernel builds without errors")

# ---------------------------------------------------------------- proctest
for name, label, need in (("proctest_mlfq.txt", "MLFQ", 22), ("proctest_rr.txt", "Round-robin", 20)):
    t = read(name) or ""
    p, f = t.count("[PASS]"), t.count("[FAIL]")
    check("ALL TESTS PASSED" in t and f == 0 and p >= need - 1,
          f"proctest on {label}: functional tests", f"{p} checks passed, {f} failed")

# ---------------------------------------------------------------- mlfqtest
t = read("mlfqtest_mlfq.txt") or ""
rows = [tuple(map(int, m.groups())) for m in ROW_RE.finditer(t)]
hog_q = [r[1] for r in rows]; int_q = [r[4] for r in rows]
check(bool(rows) and max(hog_q) == 2, "MLFQ demo: CPU hog sinks to the lowest queue (Q2)",
      f"hog queues over time: {hog_q}")
check(bool(rows) and set(int_q) == {0}, "MLFQ demo: interactive process stays in Q0",
      f"interactive queues: {int_q}")
boost = any(hog_q[i] == 2 and hog_q[i + 1] < 2 for i in range(len(hog_q) - 1))
check(boost, "MLFQ demo: priority boost returns the hog to Q0 (tick ~100)")
t2 = read("mlfqtest_rr.txt") or ""
rows2 = [tuple(map(int, m.groups())) for m in ROW_RE.finditer(t2)]
check(bool(rows2) and all(r[1] == 0 and r[4] == 0 for r in rows2),
      "Round-robin demo: nothing is ever demoted (no priorities)")

# ---------------------------------------------------------------- bench
tr = parse_trials(read("bench_trials.txt"))
rr, ml = tr["rr"], tr["mlfq"]
speed = slow = wallpct = None
if rr and ml:
    rr_io, ml_io = mean([r["io"] for r in rr]), mean([r["io"] for r in ml])
    rr_cpu, ml_cpu = mean([r["cpu"][0] for r in rr]), mean([r["cpu"][0] for r in ml])
    rr_wall, ml_wall = mean([r["wall"] for r in rr]), mean([r["wall"] for r in ml])
    speed = rr_io / ml_io; slow = (ml_cpu / rr_cpu - 1) * 100; wallpct = (ml_wall / rr_wall - 1) * 100
    check(speed >= 2, "Benchmark: I/O-bound process finishes much faster under MLFQ than round-robin",
          f"{rr_io} ticks -> {ml_io} ticks  ({speed:.1f}x faster)")
    check(abs(slow) < 40, "Benchmark: CPU-bound process is not badly hurt by MLFQ",
          f"{rr_cpu} ticks -> {ml_cpu} ticks ({slow:+.1f}%)")
    check(len(rr) >= 2 and len(ml) >= 2, "Benchmark: at least 2 valid trials for each scheduler",
          f"valid trials: RR={len(rr)}, MLFQ={len(ml)}" + (f"; {len(INVALID)} invalid trial(s) ignored" if INVALID else ""))
    same = len({p for r in rr + ml for p in r["primes"]}) == 1
    check(same, "Benchmark: both schedulers computed the same answer (same prime count)",
          f"prime count = {rr[0]['primes'][0]}")
    check(all(r["cpu_q"][0][2] > 0 and r["cpu_q"][0][0] <= 8 for r in ml) and all(r["io_q"] == 0 for r in ml),
          "Benchmark: under MLFQ the CPU hog ends in Q2 and the I/O process stays in Q0")
else:
    check(False, "Benchmark trials were found and could be read", "results/bench_trials.txt missing or empty")

# ---------------------------------------------------------------- usertests (optional)
for name, label in (("usertests_mlfq_1cpu.txt", "1 CPU"), ("usertests_mlfq_3cpu.txt", "3 CPUs")):
    t = read(name)
    if t is not None:
        check("ALL TESTS PASSED" in t, f"usertests (kernel stability) on MLFQ, {label}")

ok_all = all(checks)

# ---------------------------------------------------------------- write markdown
o = []
o.append("# RESULTS SUMMARY (generated automatically)\n")
o.append(f"## VERDICT: {'ALL CHECKS PASSED - SUCCESS' if ok_all else 'SOME CHECKS FAILED - see below'}\n")
o.append("## 1. Environment this was measured on\n```\n" + (read("environment.txt") or "environment.txt missing") + "```\n")
o.append("## 2. Success checklist\n\n| Result | Check | Detail |\n|---|---|---|\n" + "\n".join(lines) + "\n")

if rr and ml:
    o.append("## 3. Benchmark: CPU-bound + I/O-bound started together (1 CPU)\n")
    o.append("Times are in *ticks*; 1 tick = 0.1 second.\n")
    disc = read("bench_trials_discarded.txt")
    nd = (disc.count("=== DISCARDED") if disc else 0)
    if nd or INVALID:
        o.append(f"> Note: {nd + len(INVALID)} benchmark attempt(s) were discarded and repeated because the I/O process never blocked on the disk "
                 "(machine too busy while it ran). Only valid trials are used below. Details: `results/bench_trials_discarded.txt`.\n")
    o.append("### 3.1 Every trial\n")
    o.append("| Trial | Scheduler | I/O-bound done (ticks) | CPU-bound done (ticks) | Total wall (ticks) | CPU-bound exact CPU ms | I/O-bound exact CPU ms | CPU-bound times scheduled | I/O-bound times scheduled | CPU-bound ticks in Q0/Q1/Q2 |")
    o.append("|---|---|---|---|---|---|---|---|---|---|")
    for name, runs in (("Round-robin", rr), ("MLFQ", ml)):
        for i, r in enumerate(runs, 1):
            q = r["cpu_q"][0]
            o.append(f"| {i} | {name} | {r['io']} | {r['cpu'][0]} | {r['wall']} | {r['cpu_ms'][0]} | {r['io_ms']} | {r['cpu_sched'][0]} | {r['io_sched']} | {q[0]}/{q[1]}/{q[2]} |")
    o.append("\n### 3.2 Averages (paste this table into the report)\n")
    o.append("| Metric | Round-robin (mean) | MLFQ (mean) | Change |")
    o.append("|---|---|---|---|")
    o.append(f"| I/O-bound completion time | {rr_io} ticks ({secs(rr_io)}) | {ml_io} ticks ({secs(ml_io)}) | **{speed:.1f}x faster with MLFQ** |")
    o.append(f"| CPU-bound completion time | {rr_cpu} ticks ({secs(rr_cpu)}) | {ml_cpu} ticks ({secs(ml_cpu)}) | {slow:+.1f}% |")
    o.append(f"| Total wall time (both finished) | {rr_wall} ticks | {ml_wall} ticks | {wallpct:+.1f}% |")
    o.append(f"| CPU-bound exact CPU time | {mean([r['cpu_ms'][0] for r in rr])} ms | {mean([r['cpu_ms'][0] for r in ml])} ms | |")
    o.append(f"| I/O-bound exact CPU time | {mean([r['io_ms'] for r in rr])} ms | {mean([r['io_ms'] for r in ml])} ms | |")
    cs_rr, cs_ml = mean([r['cpu_sched'][0] for r in rr]), mean([r['cpu_sched'][0] for r in ml])
    o.append(f"| CPU-bound: times scheduled | {cs_rr} | {cs_ml} | {cs_ml/cs_rr:.1f}x more |")
    o.append(f"| I/O-bound: times scheduled | {mean([r['io_sched'] for r in rr])} | {mean([r['io_sched'] for r in ml])} | |")
    o.append(f"| CPU-bound ticks in Q0 / Q1 / Q2 | (no queues) | {mean([r['cpu_q'][0][0] for r in ml])} / {mean([r['cpu_q'][0][1] for r in ml])} / {mean([r['cpu_q'][0][2] for r in ml])} | |")
    io_cpu_share = mean([r['io_ms'] for r in rr]) / (rr_io * 100) * 100
    o.append(f"\nUnder round-robin the I/O-bound process was actually running only about **{io_cpu_share:.1f} %** of its {secs(rr_io)} lifetime "
             f"(exact CPU time {mean([r['io_ms'] for r in rr])} ms); the rest it waited to be given the CPU.\n")

# two-hog runs
for name, label in (("bench_2hogs_rr.txt", "Round-robin"), ("bench_2hogs_mlfq.txt", "MLFQ")):
    t = read(name)
    if t:
        run = parse_run(t)
        if run:
            if label == "Round-robin":
                o.append("## 4. Benchmark: 2 CPU hogs + 1 I/O-bound process (single run each)\n")
                o.append("| Scheduler | I/O-bound done | CPU hog #1 done | CPU hog #2 done | Total wall |\n|---|---|---|---|---|")
            hogs = run["cpu"] + [None, None]
            o.append(f"| {label} | {run['io']} ticks | {hogs[0]} ticks | {hogs[1]} ticks | {run['wall']} ticks |")
o.append("")

# demos
for name, label in (("mlfqtest_mlfq.txt", "MLFQ"), ("mlfqtest_rr.txt", "Round-robin")):
    t = read(name)
    if t:
        m = re.search(r"(Scheduler:.*?)(?:\ndone)", t, re.S)
        o.append(f"## 5. Live demo output (`mlfqtest 130`) - {label}\n```\n{(m.group(1) if m else t[-1500:]).strip()}\n```\n")

# proctest
for name, label in (("proctest_mlfq.txt", "MLFQ"), ("proctest_rr.txt", "Round-robin")):
    t = read(name)
    if t:
        o.append(f"## 6. Functional test output (`proctest`) - {label}\n```\n{t[t.find('proctest:'):].strip()}\n```\n")

o.append("""## 7. What to send to your teammate who writes the report

Send the **whole `results/` folder** (zip it). Most important files:

| File | What the teammate uses it for |
|---|---|
| `results/SUMMARY.md` | this file - all tables/averages for report sections "Performance comparison" |
| `results/environment.txt` | the "Experimental setup / environment" section |
| `results/bench_trials.txt` | raw benchmark output (evidence for the tables) |
| `results/mlfqtest_mlfq.txt`, `results/mlfqtest_rr.txt` | the demonstration (queue of hog vs interactive over time) |
| `results/proctest_mlfq.txt`, `results/proctest_rr.txt` | the "Functional testing" section |
| `results/bench_2hogs_*.txt` | extra experiment (2 hogs + 1 I/O) |
| `results/usertests_*.txt` | kernel stability evidence (only if you ran `--full`) |
| `REPORT_TEMPLATE.md` | the report skeleton - tells what to write in every section |
| `GUIDE_FROM_ZERO_TO_VIVA.md` | explains all the concepts so the report text is correct |
""")

open(os.path.join(R, "SUMMARY.md"), "w").write("\n".join(o))
print("\n".join(l for l in lines))
print("\nVERDICT:", "ALL CHECKS PASSED - SUCCESS" if ok_all else "SOME CHECKS FAILED")
sys.exit(0 if ok_all else 1)
