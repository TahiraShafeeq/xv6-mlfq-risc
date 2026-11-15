// proctest.c -- functional tests for the MLFQ scheduler and getprocinfo().
//
// usage: proctest          run the quick tests (about 20 seconds)
//        proctest long     additionally test the periodic priority boost
//                          (takes about BOOST_TICKS/10 more seconds)
//
// Every check prints [PASS] or [FAIL]; the exit status is 0 only if all pass.

#include "kernel/types.h"
#include "kernel/stat.h"
#include "kernel/procinfo.h"
#include "user/user.h"

static int failures;
static void
snapshot(int pid, struct procinfo *pi)
{
  if (getprocinfo(pid, pi) < 0) {
    fprintf(2, "proctest: snapshot failed\n");
    exit(1);
  }
}
static int
checked_fork(void)
{
  int pid = fork();
  if (pid < 0) {
    fprintf(2, "proctest: fork failed\n");
    exit(1);
  }
  return pid;
}
static int mlfq; // 1 if the kernel was built with SCHED=MLFQ

static void
check(int ok, const char *what)
{
  printf("  [%s] %s\n", ok ? "PASS" : "FAIL", what);
  if (!ok)
    failures++;
}

// Burn CPU for about n timer ticks; return the highest queue seen (largest number).
static int
burn(int n)
{
  struct procinfo pi;
  volatile uint x = 0;
  int maxq = 0;
  uint start = uptime();
  while (uptime() - start < n) {
    for (int i = 0; i < 100000; i++)
      x += i;
    snapshot(getpid(), &pi);
    if (pi.priority > maxq)
      maxq = pi.priority;
  }
  (void)x;
  return maxq;
}

static void
test_basic(void)
{
  struct procinfo pi;
  printf("Test 1: getprocinfo basics\n");
  check(getprocinfo(getpid(), &pi) == 0, "getprocinfo(own pid) succeeds");
  check(pi.pid == getpid(), "returned pid matches getpid()");
  check(strcmp(pi.name, "proctest") == 0, "returned name is \"proctest\"");
  check(pi.policy == (mlfq ? POLICY_MLFQ : POLICY_RR),
        "policy field matches build");
  check(getprocinfo(99999, &pi) == -1, "unknown pid returns -1");
  check(getprocinfo(0, &pi) == -1, "pid 0 returns -1");
  check(getprocinfo(-5, &pi) == -1, "negative pid returns -1");
  check(getprocinfo(getpid(), (struct procinfo *)0xFFFFFFFFFFFFULL) == -1,
        "bad user pointer returns -1 (no kernel panic)");
}

static void
test_counters(void)
{
  struct procinfo p1, p2;
  printf("Test 2: counters are accurate and monotonic\n");
  snapshot(getpid(), &p1);
  burn(3);
  snapshot(getpid(), &p2);
  check(p2.cpu_ticks > p1.cpu_ticks, "cpu_ticks grows while computing");
  check(p2.cpu_ticks - p1.cpu_ticks <= 5,
        "cpu_ticks grew by about the 3 ticks burned");
  check(p2.cpu_time > p1.cpu_time, "cpu_time (elapsed scheduled time) grows");
  check(p2.sched_count >= p1.sched_count, "sched_count never decreases");
  pause(2);
  snapshot(getpid(), &p1);
  check(p1.sched_count > p2.sched_count,
        "sched_count grows after sleeping and being rescheduled");
  uint sum = 0;
  for (int i = 0; i < NQUEUE; i++)
    sum += p1.ticks_at_level[i];
  check(sum == p1.cpu_ticks, "sum of ticks_at_level[] equals cpu_ticks");
}

static void
test_new_process_priority(void)
{
  printf("Test 3: new process starts in the highest queue\n");
  int pid = checked_fork();
  if (pid == 0) {
    struct procinfo pi;
    snapshot(getpid(), &pi);
    exit(pi.priority);
  }
  int st = -1;
  if (wait(&st) != pid)
    exit(1);
  check(st == 0, "forked child starts in queue 0");
}

static void
test_demotion(void)
{
  printf("Test 4: CPU-bound process is demoted (uses whole slices)\n");
  int pid = checked_fork();
  if (pid == 0) {
    struct procinfo pi;
    uint start = uptime();
    snapshot(getpid(), &pi);
    while (pi.priority < NQUEUE - 1 && uptime() - start < 40) {
      burn(1);
      snapshot(getpid(), &pi);
    }
    exit(pi.priority);
  }
  int st = -1;
  if (wait(&st) != pid)
    exit(1);
  if (mlfq)
    check(st == NQUEUE - 1, "hog reached the lowest queue (Q2)");
  else
    check(st == 0, "round-robin never changes priority");
}

static void
test_io_keeps_priority(void)
{
  printf(
    "Test 5: process that blocks before its slice ends keeps its priority\n");
  int pid = checked_fork();
  if (pid == 0) {
    volatile uint x = 0;
    int maxq = 0;
    struct procinfo pi;
    for (int r = 0; r < 25; r++) {
      for (int i = 0; i < 20000; i++)
        x += i;
      pause(1);
      snapshot(getpid(), &pi);
      if (pi.priority > maxq)
        maxq = pi.priority;
    }
    (void)x;
    exit(maxq);
  }
  int st = -1;
  if (wait(&st) != pid)
    exit(1);
  check(st == 0, "I/O-style process stayed in queue 0 for its whole life");
}

static void
test_other_process(void)
{
  printf("Test 6: inspecting another process\n");
  struct procinfo pi;
  int pid = checked_fork();
  if (pid == 0) {
    burn(1000); // keeps running until the parent kills it
    exit(0);
  }
  pause(3);
  int r = getprocinfo(pid, &pi);
  check(r == 0 && pi.pid == pid, "parent can read the child's info by pid");
  check(pi.cpu_ticks > 0, "child has accumulated CPU ticks");
  if (mlfq) {
    // poll: a periodic priority boost may briefly put the child back in Q0
    for (int i = 0; i < 20 && pi.priority < 1; i++) {
      pause(1);
      snapshot(pid, &pi);
    }
    check(pi.priority >= 1, "busy child has been demoted below Q0");
  }
  if (kill(pid) < 0 || wait(0) != pid)
    exit(1);
  check(getprocinfo(pid, &pi) == -1, "info for a reaped process is gone (-1)");
}

static void
test_boost(void)
{
  printf("Test 7: periodic priority boost (waits up to %d ticks)\n",
         BOOST_TICKS + 40);
  int pid = checked_fork();
  if (pid == 0) {
    struct procinfo pi;
    volatile uint x = 0;
    int reached_bottom = 0, boosted = 0;
    uint start = uptime();
    while (uptime() - start < BOOST_TICKS + 40 && !boosted) {
      for (int i = 0; i < 100000; i++)
        x += i;
      snapshot(getpid(), &pi);
      if (pi.priority == NQUEUE - 1)
        reached_bottom = 1;
      if (reached_bottom && pi.priority == 0)
        boosted = 1;
    }
    (void)x;
    exit(boosted);
  }
  int st = -1;
  if (wait(&st) != pid)
    exit(1);
  check(st == 1, "demoted hog was boosted back to queue 0");
}

int
main(int argc, char *argv[])
{
  if (argc > 2 || (argc == 2 && strcmp(argv[1], "long") != 0))
    exit(1);
  struct procinfo pi;
  snapshot(getpid(), &pi);
#ifdef SCHED_MLFQ
  mlfq = 1;
#else
  mlfq = 0;
#endif
  if (pi.policy != (mlfq ? POLICY_MLFQ : POLICY_RR))
    exit(1);
  printf("proctest: kernel scheduler = %s\n", mlfq ? "MLFQ" : "Round-Robin");

  test_basic();
  test_counters();
  test_new_process_priority();
  test_demotion();
  test_io_keeps_priority();
  test_other_process();
  if (mlfq && argc > 1 && strcmp(argv[1], "long") == 0)
    test_boost();

  if (failures == 0)
    printf("proctest: ALL TESTS PASSED\n");
  else
    printf("proctest: %d CHECK(S) FAILED\n", failures);
  exit(failures != 0);
}
