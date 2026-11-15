// mlfqtest.c -- live demonstration of how the scheduler treats two kinds of
// processes differently.
//
//   hog         : pure computation, never blocks
//   interactive : a short burst of computation, then sleeps one tick, repeat
//
// The parent samples both children with getprocinfo() every SAMPLE ticks and
// prints one table row per sample.  Under MLFQ the hog sinks from Q0 to Q2
// while the interactive process stays in Q0 (and every BOOST_TICKS ticks the
// hog is boosted back to Q0).  Under round-robin both stay in "Q0".
//
// usage: mlfqtest [duration_in_ticks]       (default 130)

#include "kernel/types.h"
#include "kernel/stat.h"
#include "kernel/procinfo.h"
#include "user/user.h"
#include "user/workload.h"

#define SAMPLE 10

// xv6's printf() has no field widths, so right-align numbers by hand.
static void
num(int v, int width)
{
  int digits = 1;
  for (int t = v; t >= 10; t /= 10)
    digits++;
  for (int i = digits; i < width; i++)
    printf(" ");
  printf("%d", v);
}

static void
hog(int duration)
{
  volatile uint x = 0;
  uint start = uptime();
  while (uptime() - start < duration)
    for (int i = 0; i < 200000; i++)
      x += i;
  (void)x;
  exit(0);
}

static void
interactive(int duration)
{
  volatile uint x = 0;
  uint start = uptime();
  while (uptime() - start < duration) {
    for (int i = 0; i < 20000; i++) // short burst of work ...
      x += i;
    if (pause(1) < 0)
      exit(1); // ... then block (like waiting for input/disk)
  }
  (void)x;
  exit(0);
}

int
main(int argc, char *argv[])
{
  int duration = 130;
  if (argc > 2 || (argc == 2 && bounded_arg(argv[1], 10, 3000, &duration) < 0))
    exit(1);
  struct procinfo a, b;

  int pid_hog = fork();
  if (pid_hog < 0)
    exit(1);
  if (pid_hog == 0)
    hog(duration);
  int pid_int = fork();
  if (pid_int < 0) {
    kill(pid_hog);
    wait(0);
    exit(1);
  }
  if (pid_int == 0)
    interactive(duration);

  if (getprocinfo(getpid(), &a) < 0)
    exit(1);
  if (a.policy == POLICY_MLFQ)
    printf("Scheduler: MLFQ   (%d queues, priority boost every %d ticks)\n",
           NQUEUE, BOOST_TICKS);
  else
    printf(
      "Scheduler: Round-Robin   (no priority queues, 'Q0' is always shown)\n");
  printf("hog = pid %d, interactive = pid %d\n\n", pid_hog, pid_int);
  printf(
    " time |  HOG:  queue cpu_ticks  sched |  INTERACTIVE:  queue cpu_ticks  sched\n");
  printf(
    "------+-------------------------------+----------------------------------------\n");

  uint start = uptime();
  while (uptime() - start <= duration) {
    if (getprocinfo(pid_hog, &a) == 0 && getprocinfo(pid_int, &b) == 0) {
      num(uptime() - start, 5);
      printf(" |        Q%d   ", a.priority);
      num(a.cpu_ticks, 6);
      printf("  ");
      num(a.sched_count, 6);
      printf(" |                Q%d   ", b.priority);
      num(b.cpu_ticks, 6);
      printf("  ");
      num(b.sched_count, 6);
      printf("\n");
    }
    pause(SAMPLE);
  }
  int status, failed = 0;
  for (int i = 0; i < 2; i++) {
    if (wait(&status) < 0 || status != 0)
      failed = 1;
  }
  if (failed)
    exit(1);
  printf("done\n");
  exit(0);
}
