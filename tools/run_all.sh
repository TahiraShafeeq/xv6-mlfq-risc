#!/bin/bash
# ============================================================================
#  run_all.sh  --  builds BOTH kernels, runs every test and benchmark, and
#  writes everything (logs + SUMMARY.md) into the  results/  folder.
#
#  Run it from the project folder with:
#        bash tools/run_all.sh            (about 10-15 minutes)
#        bash tools/run_all.sh --full     (also runs the big usertests suite, +15-20 min)
#
#  Result: results/SUMMARY.md  <- open this; it says SUCCESS or FAILURE and
#                                  contains every number your report needs.
# ============================================================================
cd "$(dirname "$0")/.." || exit 1
TRIALS=${TRIALS:-3}
FULL=0; [ "$1" = "--full" ] && FULL=1
R=results
X="python3 tools/xv6run.py"
mkdir -p $R build-rr build-mlfq
rm -f $R/*.txt $R/*.log $R/SUMMARY.md

step() { echo; echo "[$(date +%H:%M:%S)] $*"; }

# ---- 0. environment (so the report can state what it was measured on) ------
{
  echo "date:      $(date)"
  echo "host:      $(hostname)"
  echo "kernel:    $(uname -sr)"
  echo "cpu model: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | sed 's/^ //')"
  echo "cpu cores: $(nproc)"
  echo "qemu:      $(qemu-system-riscv64 --version | head -1)"
  echo "gcc:       $(riscv64-linux-gnu-gcc --version | head -1)"
  echo "xv6 timer: 1 tick = 100 ms (1,000,000 cycles at 10 MHz)"
} > $R/environment.txt
cat $R/environment.txt

# ---- 1. build both kernels --------------------------------------------------
: > $R/builds.txt
for S in RR MLFQ; do
  D=build-$(echo $S | tr 'A-Z' 'a-z')
  step "building $S kernel ..."
  make clean > /dev/null 2>&1
  if make SCHED=$S kernel/kernel fs.img > $R/build_$S.log 2>&1; then
    cp kernel/kernel fs.img $D/
    echo "$S build: OK" | tee -a $R/builds.txt
  else
    echo "$S build: FAILED (see $R/build_$S.log)" | tee -a $R/builds.txt
    tail -20 $R/build_$S.log
    echo "Build failed - fix the error above and run again."; exit 1
  fi
done
make clean > /dev/null 2>&1

K() { echo "build-$1/kernel build-$1/fs.img"; }
export CPUS=1

# ---- 2. functional tests ----------------------------------------------------
step "functional tests on MLFQ (proctest long, ~40 s) ..."
$X $(K mlfq) 600 "proctest long" > $R/proctest_mlfq.txt 2>&1;   tail -3 $R/proctest_mlfq.txt
step "functional tests on Round-Robin (proctest) ..."
$X $(K rr)   600 "proctest"      > $R/proctest_rr.txt 2>&1;     tail -3 $R/proctest_rr.txt

# ---- 3. live demonstration --------------------------------------------------
step "demo on MLFQ (mlfqtest 130, ~15 s) ..."
$X $(K mlfq) 600 "mlfqtest 130" > $R/mlfqtest_mlfq.txt 2>&1
step "demo on Round-Robin ..."
$X $(K rr)   600 "mlfqtest 130" > $R/mlfqtest_rr.txt 2>&1

# ---- 4. benchmark: cpubound + iobound together, several trials --------------
# A trial is only VALID if the I/O process really blocked on the disk (it is
# normally scheduled ~290 times).  On a very busy machine QEMU can occasionally
# finish a disk request before the guest sleeps; then the "I/O-bound" program
# never waits and the trial is meaningless.  Such a trial is discarded
# (kept in bench_trials_discarded.txt) and repeated automatically.
run_bench() {      # $1 = rr|mlfq   $2 = label   $3... = bench arguments  -> prints a valid run
  local which=$1 label=$2; shift 2
  local out sched
  for attempt in 1 2 3 4 5; do
    out=$($X $(K $which) 3000 "bench $*" 2>&1 | grep -E "bench:|\[cpubound\]|\[iobound ")
    sched=$(echo "$out" | sed -n 's/.*\[iobound \].*sched=\([0-9]*\) final.*/\1/p')
    if [ -n "$sched" ] && [ "$sched" -ge 100 ]; then echo "$out"; return 0; fi
    { echo "=== DISCARDED: $label (attempt $attempt): I/O process blocked only ${sched:-?} times ==="; echo "$out"; } >> $R/bench_trials_discarded.txt
    echo "  (invalid run: the I/O process never blocked - machine too busy? retrying)" >&2
  done
  echo "$out"
}

for i in $(seq 1 $TRIALS); do
  for S in rr mlfq; do
    step "benchmark trial $i/$TRIALS on $S ..."
    echo "=== $S trial $i ===" >> $R/bench_trials.txt
    run_bench $S "$S trial $i" | tee -a $R/bench_trials.txt
  done
done

# ---- 5. benchmark with two CPU hogs ----------------------------------------
step "benchmark with 2 CPU hogs + 1 I/O process ..."
run_bench rr   "2hogs rr"   10000000 20 2 > $R/bench_2hogs_rr.txt
run_bench mlfq "2hogs mlfq" 10000000 20 2 > $R/bench_2hogs_mlfq.txt
cat $R/bench_2hogs_rr.txt $R/bench_2hogs_mlfq.txt

# ---- 6. optional: kernel stability (the big xv6 regression suite) ----------
if [ $FULL = 1 ]; then
  step "usertests on MLFQ, 1 CPU (long) ..."
  CPUS=1 $X $(K mlfq) 6000 "usertests -q" > $R/usertests_mlfq_1cpu.txt 2>&1; tail -2 $R/usertests_mlfq_1cpu.txt
  step "usertests on MLFQ, 3 CPUs (long) ..."
  CPUS=3 $X $(K mlfq) 6000 "usertests -q" > $R/usertests_mlfq_3cpu.txt 2>&1; tail -2 $R/usertests_mlfq_3cpu.txt
fi

# ---- 7. summary -------------------------------------------------------------
step "writing summary ..."
python3 tools/summarize.py $R
echo
echo "=============================================================="
echo " DONE.  Open  results/SUMMARY.md  (or: cat results/SUMMARY.md)"
echo "=============================================================="
