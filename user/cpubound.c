// cpubound.c -- CPU-bound benchmark workload.
//
// Counts the prime numbers below <limit> using trial division.  The program
// never sleeps and never touches the file system, so it keeps the CPU busy for
// its whole lifetime and always burns complete time slices.  Under MLFQ it is
// therefore demoted step by step to the lowest queue.
//
// usage: cpubound [limit]            (default limit = 10000000)

#include "kernel/types.h"
#include "kernel/stat.h"
#include "kernel/procinfo.h"
#include "user/user.h"
#include "user/workload.h"

#define DEFAULT_LIMIT 10000000

// Returns 1 if n is prime (trial division up to sqrt(n)).
static int
is_prime(int n)
{
  if (n < 2)
    return 0;
  for (int d = 2; d <= n / d; d++)
    if (n % d == 0)
      return 0;
  return 1;
}

int
main(int argc, char *argv[])
{
  int limit = DEFAULT_LIMIT;
  int primes = 0;
  struct procinfo pi;

  if (argc > 4 || argc == 3 ||
      (argc > 1 && bounded_arg(argv[1], 2, 100000000, &limit) < 0)) {
    fprintf(2, "cpubound: invalid workload argument\n");
    exit(1);
  }
  uint start = uptime();
  if (workload_gate(argc, argv, &start) < 0) {
    fprintf(2, "cpubound: release barrier failed\n");
    exit(1);
  }

  for (int n = 2; n < limit; n++)
    primes += is_prime(n);
  uint elapsed = uptime() - start;

  if (getprocinfo(getpid(), &pi) < 0) {
    fprintf(2, "cpubound: getprocinfo failed\n");
    exit(1);
  }
  printf(
    "[cpubound] pid=%d primes=%d elapsed=%d ticks | cpu_ticks=%d cpu_ms=%lu sched=%d final_queue=%d (ticks per queue: Q0=%d Q1=%d Q2=%d)\n",
    pi.pid, primes, elapsed, pi.cpu_ticks, pi.cpu_time / 10, pi.sched_count,
    pi.priority, pi.ticks_at_level[0], pi.ticks_at_level[1],
    pi.ticks_at_level[2]);
  exit(0);
}
