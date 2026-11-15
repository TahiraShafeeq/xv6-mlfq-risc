// Focused scheduler/accounting/lifecycle checks. Finite stress, not a race proof.
#include "kernel/types.h"
#include "kernel/procinfo.h"
#include "user/user.h"
#include "user/workload.h"
static int failures;
static void
check(int ok, char *label)
{
  printf("CHECK %s: %s\n", ok ? "PASS" : "FAIL", label);
  if (!ok)
    failures++;
}
static void
snapshot(int pid, struct procinfo *p)
{
  if (getprocinfo(pid, p) < 0)
    exit(1);
}
static void
burn(uint ticks)
{
  uint start = uptime();
  volatile uint x = 0;
  while (uptime() - start < ticks)
    for (int i = 0; i < 10000; i++)
      x += i;
  (void)x;
}
static int
child(void)
{
  int p = fork();
  if (p < 0)
    exit(1);
  return p;
}
static int
reap(int pid)
{
  int status = -1;
  if (wait(&status) != pid)
    exit(1);
  return status;
}
int
main(int argc, char **argv)
{
  if (argc == 3 && strcmp(argv[1], "--exec-child") == 0) {
    int left;
    if (bounded_arg(argv[2], 0, 40, &left) < 0)
      exit(1);
    if (!left)
      exit(0);
    char n[3];
    left--;
    n[0] = '0' + left / 10;
    n[1] = '0' + left % 10;
    n[2] = 0;
    char *next = strcmp(argv[0], "schedcheck") == 0 ? "execflip" : "schedcheck";
    char *args[] = {next, "--exec-child", n, 0};
    exec(next, args);
    exit(1);
  }
  if (argc != 1)
    exit(1);
  struct procinfo a, b;
  snapshot(getpid(), &a);
  printf("schedcheck: policy=%s\n", a.policy == POLICY_MLFQ ? "MLFQ" : "RR");
  check(getprocinfo(-1, &b) == -1 && getprocinfo(99999, &b) == -1,
        "invalid PIDs rejected");
  check(getprocinfo(getpid(), (struct procinfo *)main) == -1 &&
          getprocinfo(getpid(), (struct procinfo *)~0UL) == -1,
        "invalid destinations rejected");
  for (int i = 0; i < 5; i++) {
    snapshot(getpid(), &a);
    volatile uint x = 0;
    for (int k = 0; k < 200000; k++)
      x += k;
    (void)x;
    snapshot(getpid(), &b);
    check(b.cpu_time > a.cpu_time && b.cpu_ticks >= a.cpu_ticks &&
            b.sched_count >= a.sched_count,
          "active snapshot grows monotonically");
    check(b.ticks_at_level[0] + b.ticks_at_level[1] + b.ticks_at_level[2] ==
            b.cpu_ticks,
          "histogram equals CPU ticks");
  }
  int gate[2];
  if (pipe(gate) < 0)
    exit(1);
  int pid = child();
  if (!pid) {
    close(gate[1]);
    char c;
    read(gate[0], &c, 1);
    exit(7);
  }
  close(gate[0]);
  pause(2);
  snapshot(pid, &a);
  pause(2);
  snapshot(pid, &b);
  check(a.state == 2 && b.state == 2 && a.cpu_time == b.cpu_time,
        "sleeping snapshots exclude sleep time");
  write(gate[1], "G", 1);
  close(gate[1]);
  pause(2);
  snapshot(pid, &b);
  check(b.state == 5, "zombie snapshot valid");
  check(reap(pid) == 7 && getprocinfo(pid, &b) == -1, "wait/reaped lookup");
  for (int i = 0; i < 24; i++) {
    pid = child();
    if (!pid) {
      snapshot(getpid(), &a);
      exit(a.priority);
    }
    check(reap(pid) == 0, "reused slot starts Q0");
  }
  int result = 2;
  for (int attempt = 0; attempt < 4 && result == 2; attempt++) {
    pid = child();
    if (!pid) {
      snapshot(getpid(), &a);
      uint boost = a.boosts, start = uptime();
      if (a.policy == POLICY_RR) {
        burn(8);
        snapshot(getpid(), &a);
        exit(a.priority != 0);
      }
      while (a.priority < 1 && uptime() - start < 40)
        snapshot(getpid(), &a);
      if (a.boosts != boost)
        exit(2);
      if (a.priority != 1 || a.cpu_ticks != 2 || a.ticks_at_level[0] != 2)
        exit(1);
      while (a.priority < 2 && uptime() - start < 40)
        snapshot(getpid(), &a);
      if (a.boosts != boost)
        exit(2);
      if (a.priority != 2 || a.cpu_ticks != 6 || a.ticks_at_level[1] != 4)
        exit(1);
      burn(10);
      snapshot(getpid(), &a);
      exit(a.boosts == boost && a.priority != 2);
    }
    result = reap(pid);
  }
  check(result == 0,
        "demotion allotments 2 then 4; Q2 saturates (RR stays Q0)");
  for (int i = 0; i < 3; i++) {
    pid = child();
    if (!pid) {
      for (int j = 0; j < 20; j++)
        pause(1);
      snapshot(getpid(), &a);
      exit(a.priority);
    }
  }
  for (int i = 0; i < 3; i++) {
    int status;
    check(wait(&status) > 0 && status == 0,
          "multiple interactive jobs retain priority");
  }
  int done[2];
  if (pipe(done) < 0)
    exit(1);
  for (int i = 0; i < 3; i++) {
    pid = child();
    if (!pid) {
      close(done[0]);
      burn(220);
      snapshot(getpid(), &a);
      if (write(done[1], &a, sizeof(a)) != sizeof(a))
        exit(1);
      exit(0);
    }
  }
  close(done[1]);
  uint min = ~0U, max = 0;
  for (int i = 0; i < 3; i++) {
    if (read(done[0], &a, sizeof(a)) != sizeof(a))
      exit(1);
    printf("FAIR pid=%d cpu=%d sched=%d q=%d boosts=%d\n", a.pid, a.cpu_ticks,
           a.sched_count, a.priority, a.boosts);
    if (a.cpu_ticks < min)
      min = a.cpu_ticks;
    if (a.cpu_ticks > max)
      max = a.cpu_ticks;
    check(a.cpu_ticks > 0 && (a.policy == POLICY_RR || a.boosts >= 2),
          "CPU job progresses across repeated boosts");
  }
  close(done[0]);
  for (int i = 0; i < 3; i++) {
    int status;
    check(wait(&status) > 0 && status == 0, "CPU child reaped");
  }
  check(max <= min * 3 + 6, "bounded equal-job CPU fairness");
  pid = child();
  if (!pid) {
    char *args[] = {"schedcheck", "--exec-child", "20", 0};
    exec(args[0], args);
    exit(1);
  }
  uint start = uptime();
  int valid = 1, reads = 0;
  while (uptime() - start < 100) {
    if (getprocinfo(pid, &a) < 0) {
      valid = 0;
      break;
    }
    reads++;
    if (strcmp(a.name, "schedcheck") && strcmp(a.name, "execflip"))
      valid = 0;
    if (a.state == 5)
      break;
  }
  if (a.state != 5) {
    kill(pid);
    valid = 0;
  }
  check(reap(pid) == 0 && valid && reads > 0,
        "concurrent exec/name snapshots remain whole");
  printf("schedcheck: COMPLETE failures=%d\n", failures);
  exit(failures != 0);
}
