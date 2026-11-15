// iobound.c -- I/O-bound benchmark workload.
//
// Repeatedly creates a small file, writes a little data to it and closes it.
// Every create/write/close goes through the xv6 log and the virtio disk, so the
// process exercises real logged disk I/O and uses
// only tiny bursts of CPU.  It therefore never burns a full time slice and
// often stays in the top MLFQ queue; this is measured, not assumed.
//
// usage: iobound [iterations]       (default iterations = 20)

#include "kernel/types.h"
#include "kernel/stat.h"
#include "kernel/fcntl.h"
#include "kernel/procinfo.h"
#include "user/user.h"
#include "user/workload.h"

#define DEFAULT_ITERS 20
#define CHUNK         64 // bytes written per iteration

static void
itoa_name(char *buf, int pid)
{
  // builds "io<pid>"
  char tmp[12];
  int n = 0, i = 0;
  buf[i++] = 'i';
  buf[i++] = 'o';
  if (pid == 0)
    tmp[n++] = '0';
  while (pid > 0) {
    tmp[n++] = '0' + pid % 10;
    pid /= 10;
  }
  while (n > 0)
    buf[i++] = tmp[--n];
  buf[i] = 0;
}

int
main(int argc, char *argv[])
{
  int iters = DEFAULT_ITERS;
  char name[16];
  char data[CHUNK];
  struct procinfo pi;

  if (argc > 4 || argc == 3 ||
      (argc > 1 && bounded_arg(argv[1], 1, 10000, &iters) < 0)) {
    fprintf(2, "iobound: invalid workload argument\n");
    exit(1);
  }
  uint start = uptime();
  if (workload_gate(argc, argv, &start) < 0) {
    fprintf(2, "iobound: release barrier failed\n");
    exit(1);
  }

  itoa_name(name, getpid());
  memset(data, 'x', sizeof(data));

  for (int i = 0; i < iters; i++) {
    int fd = open(name, O_CREATE | O_WRONLY | O_TRUNC); // create + truncate
    if (fd < 0) {
      fprintf(2, "iobound: cannot create %s\n", name);
      exit(1);
    }
    if (write(fd, data, sizeof(data)) != sizeof(data)) { // small write
      fprintf(2, "iobound: write failed\n");
      close(fd);
      unlink(name);
      exit(1);
    }
    if (close(fd) < 0) {
      unlink(name);
      exit(1);
    }
  }
  if (unlink(name) < 0)
    exit(1);
  uint elapsed = uptime() - start;

  if (getprocinfo(getpid(), &pi) < 0) {
    fprintf(2, "iobound: getprocinfo failed\n");
    exit(1);
  }
  printf(
    "[iobound ] pid=%d iterations=%d elapsed=%d ticks | cpu_ticks=%d cpu_ms=%lu sched=%d final_queue=%d (ticks per queue: Q0=%d Q1=%d Q2=%d)\n",
    pi.pid, iters, elapsed, pi.cpu_ticks, pi.cpu_time / 10, pi.sched_count,
    pi.priority, pi.ticks_at_level[0], pi.ticks_at_level[1],
    pi.ticks_at_level[2]);
  exit(0);
}
