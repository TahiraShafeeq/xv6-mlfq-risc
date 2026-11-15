// bench: simultaneous post-exec release, full output, checked child statuses.
#include "kernel/types.h"
#include "kernel/procinfo.h"
#include "user/user.h"
#include "user/workload.h"

#define MAX_HOGS 4 // FD budget: stdio + gate + readiness + five output pipes
static void
fdarg(char *buf, int n)
{
  if (n >= 10) {
    buf[0] = '1';
    buf[1] = '0' + n - 10;
    buf[2] = 0;
  } else {
    buf[0] = '0' + n;
    buf[1] = 0;
  }
}

int
main(int argc, char **argv)
{
  char *cpu_arg = argc > 1 ? argv[1] : "10000000";
  char *io_arg = argc > 2 ? argv[2] : "20";
  int ncpu = 1, value, inject_exec = 0, inject_fork = 0;
  if (argc > 5 || bounded_arg(cpu_arg, 2, 100000000, &value) < 0 ||
      bounded_arg(io_arg, 1, 10000, &value) < 0 ||
      (argc > 3 && bounded_arg(argv[3], 1, MAX_HOGS, &ncpu) < 0)) {
    fprintf(2, "bench: invalid arguments (1..4 CPU hogs)\n");
    exit(1);
  }
  // Explicit deterministic cleanup-path fault injection; never used in trials.
  if (argc == 5) {
    inject_exec = strcmp(argv[4], "--fail-exec") == 0;
    inject_fork = strcmp(argv[4], "--fail-fork") == 0;
    if (!inject_exec && !inject_fork)
      exit(1);
  }
  int gate[2] = {-1, -1}, ready[2] = {-1, -1};
  int pid[MAX_HOGS + 1], output[MAX_HOGS + 1], count = 0, failed = 0;
  for (int i = 0; i <= MAX_HOGS; i++)
    output[i] = -1;
  struct procinfo me;
  if (getprocinfo(getpid(), &me) < 0)
    exit(1);
  printf(
    "bench: scheduler = %s, %d cpubound(%s) + 1 iobound(%s) barrier release\n",
    me.policy == POLICY_MLFQ ? "MLFQ" : "Round-Robin", ncpu, cpu_arg, io_arg);
  uint start = uptime();
  if (pipe(gate) < 0 || pipe(ready) < 0) {
    failed = 1;
    goto cleanup;
  }
  for (int i = 0; i < ncpu + 1; i++) {
    int p[2];
    if (pipe(p) < 0) {
      failed = 1;
      goto cleanup;
    }
    int child = (inject_fork && i == 1) ? -1 : fork();
    if (child < 0) {
      close(p[0]);
      close(p[1]);
      failed = 1;
      goto cleanup;
    }
    if (child == 0) {
      close(p[0]);
      close(gate[1]);
      close(ready[0]);
      for (int j = 0; j < count; j++)
        close(output[j]);
      close(1);
      if (dup(p[1]) != 1)
        exit(1);
      close(p[1]);
      char g[3], r[3];
      fdarg(g, gate[0]);
      fdarg(r, ready[1]);
      char *prog = i < ncpu ? "cpubound" : "iobound";
      if (inject_exec && i == ncpu)
        prog = "missing_workload";
      char *args[] = {prog, i < ncpu ? cpu_arg : io_arg, g, r, 0};
      exec(prog, args);
      fprintf(2, "bench: exec %s failed\n", prog);
      exit(1);
    }
    close(p[1]);
    output[count] = p[0];
    pid[count++] = child;
  }
  close(gate[0]);
  gate[0] = -1;
  close(ready[1]);
  ready[1] = -1;
  for (int i = 0; i < count; i++) {
    char token;
    if (read(ready[0], &token, 1) != 1 || token != 'R') {
      fprintf(2, "bench: readiness failed\n");
      failed = 1;
      goto cleanup;
    }
  }
  close(ready[0]);
  ready[0] = -1;
  uint release = uptime(), tokens[MAX_HOGS + 1];
  for (int i = 0; i < count; i++)
    tokens[i] = release;
  if (write(gate[1], tokens, count * sizeof(uint)) != count * sizeof(uint)) {
    failed = 1;
    goto cleanup;
  }
  close(gate[1]);
  gate[1] = -1;
  for (int i = 0; i < count; i++) {
    char buf[256];
    int n;
    while ((n = read(output[i], buf, sizeof(buf))) > 0) {
      if (write(1, buf, n) != n) {
        failed = 1;
        break;
      }
    }
    if (n < 0)
      failed = 1;
    close(output[i]);
    output[i] = -1;
  }
  for (int i = 0; i < count; i++) {
    int status;
    if (wait(&status) < 0 || status != 0)
      failed = 1;
  }
  if (failed) {
    fprintf(2, "bench: child/read/write failure\n");
    exit(1);
  }
  printf("bench: release wall time = %d ticks\n", uptime() - release);
  printf("bench: total wall time = %d ticks\n", uptime() - start);
  printf("bench: COMPLETE children=%d statuses=0\n", count);
  exit(0);
cleanup:
  for (int i = 0; i < 2; i++) {
    if (gate[i] >= 0)
      close(gate[i]);
    if (ready[i] >= 0)
      close(ready[i]);
  }
  for (int i = 0; i < count; i++) {
    kill(pid[i]);
    if (output[i] >= 0)
      close(output[i]);
  }
  for (int i = 0; i < count; i++)
    wait(0);
  fprintf(2, "bench: setup failed; children reaped=%d\n", count);
  exit(1);
}
